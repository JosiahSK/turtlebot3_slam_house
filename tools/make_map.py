#!/usr/bin/env python3
"""Generate occupancy grid map/house.pgm and map/house.yaml from turtlebot3_house model.sdf."""

import argparse
import collections
import math
import os
import xml.etree.ElementTree as ET

import collada
import numpy as np
import trimesh


def parse_pose(pose_text):
    """Parse an SDF pose string 'x y z r p y' into a 4x4 homogeneous transform."""
    if not pose_text or not pose_text.strip():
        return np.eye(4)
    x, y, z, r, p, yaw = [float(v) for v in pose_text.split()]
    return trimesh.transformations.compose_matrix(
        translate=[x, y, z],
        angles=[r, p, yaw],
    )


def find_default_sdf():
    """Locate turtlebot3_house/model.sdf from ROS_DISTRO or standard paths."""
    candidates = []
    distro = os.environ.get("ROS_DISTRO")
    if distro:
        candidates.append(
            f"/opt/ros/{distro}/share/turtlebot3_gazebo/models/turtlebot3_house/model.sdf"
        )
    for d in ("humble", "jazzy"):
        candidates.append(
            f"/opt/ros/{d}/share/turtlebot3_gazebo/models/turtlebot3_house/model.sdf"
        )
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise FileNotFoundError(
        "Could not locate turtlebot3_house/model.sdf; pass --sdf explicitly."
    )


def resolve_model_uri(uri, model_dirs):
    """Resolve a Gazebo model:// URI against search directories."""
    if not uri.startswith("model://"):
        return uri
    rel = uri[len("model://"):]
    for base in model_dirs:
        candidate = os.path.join(base, rel)
        if os.path.exists(candidate):
            return candidate
    raise FileNotFoundError(f"Could not resolve URI {uri} in {model_dirs}")


def _mesh_plane_2d(mesh, z_cut):
    """Slice a trimesh object at plane z = z_cut and return Nx2x2 2D line segments."""
    lines = trimesh.intersections.mesh_plane(mesh, [0.0, 0.0, 1.0], [0.0, 0.0, z_cut])
    if len(lines) == 0:
        return []
    return [lines[:, :, :2]]


def _collada_sections(dae_path, scale, T_world, z_cut):
    """Load a COLLADA mesh with pycollada <unit meter=...> and trimesh, then cut at z_cut."""
    col = collada.Collada(dae_path)
    unit_meter = getattr(col.assetInfo, "unitmeter", None) or 1.0
    up_axis = getattr(col.assetInfo, "upaxis", "Z_UP")

    scene = trimesh.load(dae_path, force="scene")
    segs = []
    for node_name in scene.graph.nodes_geometry:
        T_node, geom_name = scene.graph[node_name]
        gm = scene.geometry[geom_name].copy()
        gm.apply_transform(T_node)
        if up_axis == "Y_UP":
            rot_x = trimesh.transformations.rotation_matrix(math.pi / 2.0, [1.0, 0.0, 0.0])
            gm.apply_transform(rot_x)
        gm.vertices *= unit_meter * scale
        gm.apply_transform(T_world)
        segs.extend(_mesh_plane_2d(gm, z_cut))
    return segs


def collect_collision_segments(model_el, parent_T, model_dirs, z_cut):
    """Recursively collect 2D z=z_cut cross-section segments from all collision shapes."""
    T_model = parent_T @ parse_pose(model_el.findtext("pose"))
    segs = []

    for nested_model in model_el.findall("model"):
        segs.extend(collect_collision_segments(nested_model, T_model, model_dirs, z_cut))

    for link in model_el.findall("link"):
        T_link = T_model @ parse_pose(link.findtext("pose"))
        for col in link.findall("collision"):
            T_col = T_link @ parse_pose(col.findtext("pose"))
            geom = col.find("geometry")
            if geom is None:
                continue

            box_el = geom.find("box")
            cyl_el = geom.find("cylinder")
            mesh_el = geom.find("mesh")

            if box_el is not None:
                extents = [float(v) for v in box_el.findtext("size").split()]
                mesh = trimesh.creation.box(extents=extents)
                mesh.apply_transform(T_col)
                segs.extend(_mesh_plane_2d(mesh, z_cut))
            elif cyl_el is not None:
                radius = float(cyl_el.findtext("radius"))
                length = float(cyl_el.findtext("length"))
                mesh = trimesh.creation.cylinder(radius=radius, height=length, sections=32)
                mesh.apply_transform(T_col)
                segs.extend(_mesh_plane_2d(mesh, z_cut))
            elif mesh_el is not None:
                uri = mesh_el.findtext("uri")
                scale_text = mesh_el.findtext("scale")
                scale = (
                    np.array([float(v) for v in scale_text.split()], dtype=float)
                    if scale_text
                    else np.ones(3, dtype=float)
                )
                mesh_path = resolve_model_uri(uri, model_dirs)
                if mesh_path.lower().endswith(".dae"):
                    segs.extend(_collada_sections(mesh_path, scale, T_col, z_cut))
                else:
                    gm = trimesh.load(mesh_path, force="mesh")
                    gm.vertices *= scale
                    gm.apply_transform(T_col)
                    segs.extend(_mesh_plane_2d(gm, z_cut))
    return segs


def world_to_grid(x, y, origin_x, origin_y, resolution, height):
    """Convert Gazebo world (x, y) to image (row, col) pixel indices."""
    col = int(math.floor((x - origin_x) / resolution))
    row = height - 1 - int(math.floor((y - origin_y) / resolution))
    return row, col


def draw_segment(grid, p0, p1, origin_x, origin_y, resolution, value=True):
    """Rasterize a 2D line segment onto grid by dense sampling along the segment."""
    height, width = grid.shape
    dx = (p1[0] - p0[0]) / resolution
    dy = (p1[1] - p0[1]) / resolution
    steps = max(int(math.ceil(max(abs(dx), abs(dy)) * 4.0)), 1)
    for i in range(steps + 1):
        t = i / steps
        x = p0[0] + t * (p1[0] - p0[0])
        y = p0[1] + t * (p1[1] - p0[1])
        row, col = world_to_grid(x, y, origin_x, origin_y, resolution, height)
        if 0 <= row < height and 0 <= col < width:
            grid[row, col] = value


def generate_map(
    sdf_path,
    model_dirs,
    output_dir,
    name="house",
    z_cut=0.19,
    resolution=0.05,
    margin=0.5,
    seed_xy=(1.0, 0.4),
    door_line=((0.6, -0.175), (1.65, -0.175)),
):
    """Build PGM and YAML occupancy grid from Gazebo SDF collisions."""
    tree = ET.parse(sdf_path)
    top_model = tree.getroot().find("model")
    if top_model is None:
        raise ValueError(f"No top-level <model> found in {sdf_path}")

    seg_arrays = collect_collision_segments(top_model, np.eye(4), model_dirs, z_cut)
    all_segs = np.vstack(seg_arrays)
    pts = all_segs.reshape(-1, 2)

    origin_x = round(math.floor((pts[:, 0].min() - margin) / resolution) * resolution, 4)
    max_x = round(math.ceil((pts[:, 0].max() + margin) / resolution) * resolution, 4)
    origin_y = round(math.floor((pts[:, 1].min() - margin) / resolution) * resolution, 4)
    max_y = round(math.ceil((pts[:, 1].max() + margin) / resolution) * resolution, 4)

    width = int(round((max_x - origin_x) / resolution))
    height = int(round((max_y - origin_y) / resolution))

    occupied = np.zeros((height, width), dtype=bool)
    for seg in all_segs:
        draw_segment(occupied, seg[0], seg[1], origin_x, origin_y, resolution, True)

    barrier = occupied.copy()
    if door_line is not None:
        draw_segment(barrier, door_line[0], door_line[1], origin_x, origin_y, resolution, True)

    seed_row, seed_col = world_to_grid(
        seed_xy[0], seed_xy[1], origin_x, origin_y, resolution, height
    )
    if not (0 <= seed_row < height and 0 <= seed_col < width):
        raise ValueError(f"Seed {seed_xy} is outside map bounds")
    if barrier[seed_row, seed_col]:
        raise ValueError(f"Seed {seed_xy} lies on an occupied/barrier cell")

    free = np.zeros((height, width), dtype=bool)
    queue = collections.deque([(seed_row, seed_col)])
    free[seed_row, seed_col] = True
    while queue:
        r, c = queue.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < height and 0 <= nc < width and not free[nr, nc] and not barrier[nr, nc]:
                free[nr, nc] = True
                queue.append((nr, nc))

    img = np.full((height, width), 205, dtype=np.uint8)
    img[free] = 254
    img[occupied] = 0

    os.makedirs(output_dir, exist_ok=True)
    pgm_filename = f"{name}.pgm"
    pgm_path = os.path.join(output_dir, pgm_filename)
    yaml_path = os.path.join(output_dir, f"{name}.yaml")

    with open(pgm_path, "wb") as f:
        f.write(f"P5\n{width} {height}\n255\n".encode("ascii") + img.tobytes())

    yaml_text = (
        f"image: {pgm_filename}\n"
        f"mode: trinary\n"
        f"resolution: {resolution}\n"
        f"origin: [{origin_x}, {origin_y}, 0.0]\n"
        f"negate: 0\n"
        f"occupied_thresh: 0.65\n"
        f"free_thresh: 0.196\n"
    )
    with open(yaml_path, "w", encoding="utf-8") as f:
        f.write(yaml_text)

    return width, height, origin_x, origin_y, pgm_path, yaml_path


def main():
    repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdf", default=None, help="Path to turtlebot3_house model.sdf")
    parser.add_argument(
        "--models-dir",
        action="append",
        default=[],
        help="Additional directories to resolve model:// URIs",
    )
    parser.add_argument(
        "--output-dir",
        default=os.path.join(repo_dir, "map"),
        help="Directory to write house.pgm and house.yaml",
    )
    parser.add_argument("--z-cut", type=float, default=0.19)
    parser.add_argument("--resolution", type=float, default=0.05)
    parser.add_argument("--margin", type=float, default=0.5)
    parser.add_argument("--seed-x", type=float, default=1.0)
    parser.add_argument("--seed-y", type=float, default=0.4)
    args = parser.parse_args()

    sdf_path = args.sdf or find_default_sdf()
    model_dirs = list(args.models_dir)
    for env_var in ("GAZEBO_MODEL_PATH", "GZ_SIM_RESOURCE_PATH"):
        for p in os.environ.get(env_var, "").split(os.pathsep):
            if p and p not in model_dirs:
                model_dirs.append(p)
    for default_dir in ("/usr/share/gazebo-11/models", os.path.expanduser("~/.gazebo/models")):
        if os.path.isdir(default_dir) and default_dir not in model_dirs:
            model_dirs.append(default_dir)

    width, height, ox, oy, pgm_path, yaml_path = generate_map(
        sdf_path=sdf_path,
        model_dirs=model_dirs,
        output_dir=args.output_dir,
        z_cut=args.z_cut,
        resolution=args.resolution,
        margin=args.margin,
        seed_xy=(args.seed_x, args.seed_y),
    )
    print(f"Generated {pgm_path} and {yaml_path}: {width} x {height}, origin [{ox}, {oy}]")


if __name__ == "__main__":
    main()
