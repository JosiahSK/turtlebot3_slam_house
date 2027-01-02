# TurtleBot3 Burger SLAM & Nav2 House Simulation (ROS 2 Humble Branch)

A ROS 2 package for **TurtleBot3 Burger** SLAM and autonomous navigation in the Classic Gazebo House world. It provides live 2D SLAM (`slam_toolbox`), Nav2 autonomous navigation (`config/nav2_params.yaml`) both on a saved map and concurrently with SLAM, dedicated RViz2 views, a Docker-based Humble environment, and a custom Tkinter Teleop GUI controller.

> [!NOTE]
> **ROS 2 Distro Support**: This is the **`humble`** branch configured for **ROS 2 Humble** and **Classic Gazebo** (`gazebo_ros` / `gazebo_plugins`).
> For ROS 2 Jazzy (Gazebo Sim / `ros_gz`), switch to the [`main`](https://github.com/JosiahSK/turtlebot3_slam_house/tree/main) branch.

> [!NOTE]
> **Verification Status (Docker-Tested)**:
> This package—including builds, `slam_house.launch.py`, `nav_house.launch.py`, `slam_nav.launch.py`, RViz2 visualization/QoS, and teleop behavior—has been tested in the **ROS 2 Humble Docker container** (`osrf/ros:humble-desktop` via `docker/run.sh`) on an Ubuntu 24.04 host. It has **not** been tested on a native Ubuntu 22.04 install.
> - `nav_house.launch.py` (with the default reference map `map/house.yaml`) passed strict multi-room navigation checks across all 7 rooms (`SUCCEEDED`, `|map - odom| < 0.2 m`, `|odom - goal| <= 0.35 m`).
> - `slam_nav.launch.py` activates all 9 Nav2 lifecycle nodes and navigates sequentially across rooms when each goal lies inside `slam_toolbox`'s already-expanded `/map`, but fails if a goal is sent outside the current `/map` bounding box (`worldToMap failed`) and can exceed the strict `0.35 m` `odom`-to-goal limit on long multi-room runs when SLAM drift adds to `xy_goal_tolerance: 0.25`.

<table>
  <tr>
    <td align="center"><b>Gazebo House Environment</b></td>
    <td align="center"><b>RViz2 2D Mapping (Complete)</b></td>
  </tr>
  <tr>
    <td><img src="docs/images/gazebo_house_world.png" alt="Gazebo House World" width="100%"></td>
    <td><img src="docs/images/rviz_map_complete.png" alt="RViz2 Complete Map" width="100%"></td>
  </tr>
</table>

---

## Features

- **Classic Gazebo House World**: Spawns TurtleBot3 Burger at `(-2.0, -0.5, 0.0)` inside the TurtleBot3 House world via `turtlebot3_gazebo`.
- **2D Online SLAM (`slam_house.launch.py`)**: Runs `slam_toolbox` (online async mode) using `config/mapper_params_online_async.yaml` with `rviz/slam_house.rviz`.
- **Nav2 on the Reference or Saved Map (`nav_house.launch.py`)**: Runs `nav2_bringup`'s `bringup_launch.py` (`slam:=False`, `use_composition:=False`) with `map_server`, `amcl` (differential motion model, `base_frame_id: base_footprint`, initial pose `(-2.0, -0.5, 0.0)`), and `config/nav2_params.yaml` (`robot_radius: 0.11`, `inflation_radius: 0.3`, max velocities `0.22 m/s` linear / `1.0 rad/s` angular). Defaults to the geometric reference map `map/house.yaml` (generated from `turtlebot3_house/model.sdf` via `tools/make_map.py`) or accepts a custom map via `map:=`. Does not start `slam_toolbox`.
- **Simultaneous SLAM + Nav2 (`slam_nav.launch.py`)**: Runs `slam_toolbox` alongside Nav2 (`navigation_launch.py`) without `amcl` or `map_server` so the robot can navigate inside areas as `slam_toolbox` expands `/map`. Goals must fall inside the already-mapped `/map` bounding box, and live SLAM drift adds to Nav2 stopping error over multi-room runs.
- **RViz2 Configurations (`rviz/slam_house.rviz`, `rviz/nav2_house.rviz`)**: `nav2_house.rviz` displays `Map`, `LaserScan`, `TF`, `RobotModel`, `Global Costmap`, `Local Costmap`, `Global Path`, `Local Path`, `Footprint`, the `Navigation 2` panel, and the `Nav2 Goal` tool, with `Transient Local` QoS on `/map`, `/robot_description`, costmaps, and `/local_costmap/published_footprint` so late-joining RViz2 windows still render them.
- **Idle-Silent Teleop GUI (`scripts/teleop_gui.py`)**: Publishes `/cmd_vel` at 10 Hz only while a button or arrow key is held, sends one zero `Twist` on release or emergency stop, and stays silent when idle so it never fights Nav2.

---

## Prerequisites

- **Recommended (Tested): Docker + X11 Host**
  - Docker Engine (`docker`) and an X11 display session (`xhost`, `/tmp/.X11-unix`, and `/dev/dri` for GPU acceleration).
  - `docker/Dockerfile` builds from `osrf/ros:humble-desktop` and installs `ros-humble-gazebo-ros-pkgs`, `ros-humble-turtlebot3-gazebo`, `ros-humble-slam-toolbox`, `ros-humble-navigation2`, `ros-humble-nav2-bringup`, `python3-tk`, and `python3-colcon-common-extensions`, and preloads the House world furniture models (`cafe_table`, `first_2015_trash_can`, `mailbox`, `table_marble`) into `/usr/share/gazebo-11/models/`.
- **Alternative (Untested): Native Ubuntu 22.04 LTS**
  - Ubuntu 22.04 LTS with ROS 2 Humble Desktop, Classic Gazebo (`ros-humble-gazebo-ros-pkgs`, `ros-humble-turtlebot3-gazebo`), `ros-humble-slam-toolbox`, `ros-humble-navigation2`, `ros-humble-nav2-bringup`, `python3-tk`, and `python3-colcon-common-extensions`.

---

## Quick Start with Docker (Recommended)

### 1. Clone and Launch the Humble Container

From your host terminal (inside your home directory, e.g., `~/` — on Ubuntu hosts with Snap Docker, `/tmp` is isolated from container bind mounts):

```bash
git clone -b humble https://github.com/JosiahSK/turtlebot3_slam_house.git
cd turtlebot3_slam_house
./docker/run.sh
```

What `./docker/run.sh` does automatically:
- Builds the `turtlebot3_slam_house:humble` image from `docker/Dockerfile` on the first run.
- Grants local-root X11 access (`xhost +local:root`) for Gazebo, RViz2, and Tkinter GUIs.
- Starts the container with `--rm`, `--net=host`, `--device /dev/dri`, `-e ROS_DOMAIN_ID=30`, and your clone mounted at `/ws/src/turtlebot3_slam_house`.
- Sources `/opt/ros/humble/setup.bash` and `/usr/share/gazebo/setup.sh`, and sets `TURTLEBOT3_MODEL=burger` via `/root/.bashrc`.

> [!IMPORTANT]
> The container runs with `--rm`, so `/ws/build`, `/ws/install`, and `/ws/log` are discarded when you exit the container, while files inside `/ws/src/turtlebot3_slam_house` (including `/ws/src/turtlebot3_slam_house/maps/`) persist on your host.

### 2. Build Inside the Container

Inside the container shell (`/ws`):

```bash
colcon build --symlink-install
source install/setup.bash
```

### 3. Open a Second Terminal in the Running Container

Whenever you need another terminal (for saving a map, sending CLI goals, or inspecting topics with `ROS_DOMAIN_ID=30`), run `./docker/run.sh` again from your host repo directory:

```bash
./docker/run.sh
```

While container `turtlebot3_slam_house_humble` is already running, `./docker/run.sh` opens a second shell inside it (`docker exec`) with `/ws/install/setup.bash` already sourced via `/root/.bashrc`.

### 4. Host X11 Cleanup After Exiting

After closing all container shells on the host, revoke the temporary X11 access rule:

```bash
xhost -local:root
```

---

## Alternative: Native Ubuntu 22.04 Setup (Untested)

If you are running natively on Ubuntu 22.04 LTS with ROS 2 Humble (not tested in Docker-only verification):

1. Clone into a ROS 2 workspace `src/` folder:
   ```bash
   mkdir -p ~/slam_ws/src
   cd ~/slam_ws/src
   git clone -b humble https://github.com/JosiahSK/turtlebot3_slam_house.git
   ```

2. Install dependencies from apt / `package.xml`:
   ```bash
   sudo apt update
   sudo apt install -y python3-tk ros-humble-gazebo-ros-pkgs ros-humble-turtlebot3-gazebo ros-humble-slam-toolbox ros-humble-navigation2 ros-humble-nav2-bringup
   cd ~/slam_ws
   rosdep update
   rosdep install --from-paths src --ignore-src -r -y
   ```

3. Build and source:
   ```bash
   cd ~/slam_ws
   colcon build --symlink-install
   source /opt/ros/humble/setup.bash
   source /usr/share/gazebo/setup.sh
   source ~/slam_ws/install/setup.bash
   export TURTLEBOT3_MODEL=burger
   ```

4. When running natively on bare-metal Ubuntu 22.04, replace `/ws/src/turtlebot3_slam_house/maps/` in the map-saving and `nav_house.launch.py` commands below with `~/slam_ws/src/turtlebot3_slam_house/maps/`.

---

## Workflows

### Mode Launcher GUI (`launcher_gui`)

For point-and-click switching between navigation and SLAM without opening separate launch terminals:

```bash
ros2 run turtlebot3_slam_house launcher_gui
```

- **SLAM**: Launches `slam_nav.launch.py use_teleop:=true`.
- **Nav2**: Launches `nav_house.launch.py` using the default reference map (`map/house.yaml`), or `maps/my_house_map.yaml` once a map has been saved during the open launcher session.
- **Save Map** (enabled only while in SLAM): Runs `nav2_map_server map_saver_cli` with `use_sim_time:=true` and writes `maps/my_house_map.yaml` and `maps/my_house_map.pgm`.
- **Stop** / closing the window cleanly stops the running launch process group (`SIGINT`, up to `15 s` wait, then `SIGKILL`) and prompts before leaving SLAM with an unsaved map.

### 1. Mapping with `slam_house.launch.py`

Start Gazebo House, `slam_toolbox`, RViz2, and the Teleop GUI:

```bash
ros2 launch turtlebot3_slam_house slam_house.launch.py
```

Drive TurtleBot3 around the house using the Teleop GUI until the walls and rooms are mapped in RViz2:

![SLAM Mapping in Progress](docs/images/rviz_mapping_in_progress.png)

#### Saving the Map (`/ws/src/turtlebot3_slam_house/maps/`)

Open a second container shell (`./docker/run.sh` from a new host terminal) and save into the mounted repository so the files persist on the host after the container exits:

```bash
mkdir -p /ws/src/turtlebot3_slam_house/maps
ros2 run nav2_map_server map_saver_cli -f /ws/src/turtlebot3_slam_house/maps/my_house_map --ros-args -p use_sim_time:=true
```

This writes `my_house_map.yaml` and `my_house_map.pgm` inside `/ws/src/turtlebot3_slam_house/maps/`. Both `maps/` and `*.pgm` are listed in `.gitignore`, so generated maps are kept out of version control.

#### How to Reset / Restart Mapping

In ROS 2 Humble, `slam_toolbox` is **not** a lifecycle node (so `ros2 lifecycle` commands do not work), and calling `/slam_toolbox/clear_changes` does **not** erase the built map.

To start a fresh mapping session, stop the running launch with `Ctrl+C` in its terminal and relaunch (or restart the `slam_toolbox` node):

```bash
ros2 launch turtlebot3_slam_house slam_house.launch.py
```

---

### 2. Navigation on the Reference or Saved Map (`nav_house.launch.py`)

`nav_house.launch.py` defaults to the bundled geometric reference map `<package share>/map/house.yaml` (`map/house.pgm` + `map/house.yaml`, `324 x 236` pixels at `0.05 m/px`, origin `[-8.1, -5.9]`), generated directly from `turtlebot3_house/model.sdf` in the Gazebo world frame so it aligns cleanly with AMCL's spawn pose `(-2.0, -0.5, 0.0)` (`slam_toolbox` is not started):

```bash
ros2 launch turtlebot3_slam_house nav_house.launch.py
```

To navigate on your own saved SLAM map instead (make sure its coordinate origin matches `(-2.0, -0.5, 0.0)`, or adjust with **2D Pose Estimate** in RViz2):

```bash
ros2 launch turtlebot3_slam_house nav_house.launch.py map:=/ws/src/turtlebot3_slam_house/maps/my_house_map.yaml
```

> [!NOTE]
> **Regenerating the Reference Map (`tools/make_map.py`)**:
> If needed, `python3 tools/make_map.py` regenerates `map/house.pgm` and `map/house.yaml` using `trimesh`, `pycollada` (`collada`), and `numpy` by slicing all box, cylinder, and scaled/unit-converted mesh collisions at `z = 0.19 m` (lidar height) and flood-filling indoor free space from `(1.0, 0.4)` while stopping at the front door `(0.6, -0.175)`–`(1.65, -0.175)` (leaving the outside unknown).

AMCL initializes automatically at `(-2.0, -0.5, 0.0)` matching the TurtleBot3 Burger Gazebo spawn pose (`config/nav2_params.yaml`).

Send a navigation goal either by clicking **Nav2 Goal** in RViz2 (see [RViz2 Navigation View & Nav2 Goal](#rviz2-navigation-view--nav2-goal)) or from a second container shell (`./docker/run.sh`):

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: 'map'}, pose: {position: {x: -1.0, y: -0.5, z: 0.0}, orientation: {w: 1.0}}}}"
```

---

### 3. Simultaneous SLAM and Nav2 (`slam_nav.launch.py`)

Run `slam_toolbox` and the Nav2 stack together (without `amcl` or `map_server`) so the robot maps and navigates in the same session:

```bash
ros2 launch turtlebot3_slam_house slam_nav.launch.py
```

To also open the Teleop GUI alongside Nav2 so you can drive into new rooms manually while SLAM builds the map:

```bash
ros2 launch turtlebot3_slam_house slam_nav.launch.py use_teleop:=true
```

> [!IMPORTANT]
> **Goals Must Be Inside the Mapped Area**:
> With `slam_nav.launch.py`, Nav2 plans only inside the `/map` bounding box already published by `slam_toolbox`. Goals placed outside the current `/map` bounds abort immediately (`worldToMap failed: ... The goal sent to the planner is off the global costmap`). Keep **Nav2 Goal** targets inside already-scanned free space, step toward doorways before commanding deeper rooms, and note that live SLAM drift adds to controller goal tolerance over multi-room runs.

You can save the map built during `slam_nav.launch.py` at any time with the same `map_saver_cli` command shown above.

---

## Launch Arguments

| Launch File | Argument | Default | Required | Description |
| --- | --- | --- | --- | --- |
| `slam_house.launch.py` | `use_sim_time` | `true` | No | Use Gazebo `/clock` simulation time |
| `slam_house.launch.py` | `use_rviz` | `true` | No | Launch RViz2 with `rviz/slam_house.rviz` |
| `slam_house.launch.py` | `use_teleop` | `true` | No | Launch Tkinter `teleop_gui` node |
| `slam_nav.launch.py` | `use_sim_time` | `true` | No | Use Gazebo `/clock` simulation time |
| `slam_nav.launch.py` | `use_rviz` | `true` | No | Launch RViz2 with `rviz/nav2_house.rviz` |
| `slam_nav.launch.py` | `use_teleop` | `false` | No | Launch Tkinter `teleop_gui` node |
| `nav_house.launch.py` | `map` | `<share>/map/house.yaml` | No | Full path to map `.yaml` file |
| `nav_house.launch.py` | `use_sim_time` | `true` | No | Use Gazebo `/clock` simulation time |
| `nav_house.launch.py` | `use_rviz` | `true` | No | Launch RViz2 with `rviz/nav2_house.rviz` |
| `nav_house.launch.py` | `use_teleop` | `false` | No | Launch Tkinter `teleop_gui` node |

Examples overriding launch arguments:

```bash
ros2 launch turtlebot3_slam_house slam_house.launch.py use_rviz:=false use_teleop:=false
```

```bash
ros2 launch turtlebot3_slam_house nav_house.launch.py use_teleop:=true
```

---

## RViz2 Navigation View & Nav2 Goal

Both `slam_nav.launch.py` and `nav_house.launch.py` launch RViz2 with `rviz/nav2_house.rviz`, which configures:
- **Displays**: `Grid`, `RobotModel` (`/robot_description`), `TF` (TurtleBot3 Burger links), `LaserScan` (`/scan`), `Map` (`/map`), `Global Costmap` (`/global_costmap/costmap`), `Global Path` (`/plan`), `Local Costmap` (`/local_costmap/costmap`), `Local Path` (`/local_plan`), and `Footprint` (`/local_costmap/published_footprint`).
- **Late-Start Compatible QoS**: `/map`, `/robot_description`, global/local costmaps (`costmap` and `costmap_updates`), and `/local_costmap/published_footprint` use `Transient Local` durability so displays still populate even if RViz2 is started after SLAM or Nav2 finishes activating.
- **Navigation 2 Panel & Tools**: Includes the `Navigation 2` status/control panel (`nav2_rviz_plugins/Navigation 2`), `Nav2 Goal` (`nav2_rviz_plugins/GoalTool`), and `2D Pose Estimate` (`/initialpose`).

### Sending a Goal in RViz2

1. Wait until the **Navigation 2** panel shows Navigation is **active** (map and costmaps visible).
2. Click **Nav2 Goal** in the top RViz2 toolbar.
3. Click on a reachable spot inside the free (white/clear) mapped area, hold the mouse button and drag in the desired final heading direction, then release.
4. Watch the red **Global Path** (`/plan`), blue **Local Path** (`/local_plan`), and live feedback in the **Navigation 2** panel as the robot drives to the goal.
5. In `nav_house.launch.py`, if AMCL is ever misaligned after moving the robot manually, use **2D Pose Estimate** in the toolbar to set `/initialpose`.

---

## Driving the Robot (Teleop Controller)

The Tkinter Teleop GUI (`scripts/teleop_gui.py`, installed as executable `teleop_gui`) opens automatically for `slam_house.launch.py` (`use_teleop:=true` by default) and can optionally be enabled in Nav2 launches with `use_teleop:=true` or launched standalone via `ros2 run turtlebot3_slam_house teleop_gui`.

<p align="center">
  <img src="docs/images/teleop_gui.png" alt="TurtleBot3 Teleop GUI Controller" width="380">
</p>

- **Idle-Silent `/cmd_vel` Publishing**: Publishes `/cmd_vel` at 10 Hz **only while** an on-screen directional button or keyboard arrow key is held. When idle, it sends nothing so it does not compete with Nav2 velocity commands.
- **Clean Release & Emergency Stop**: Releasing the button/key, losing window focus, clicking **STOP**, or pressing **Spacebar** publishes a single zero `Twist` message and immediately stops publishing.
- **Smooth Hold & Safety Interlock**: X11 keyboard auto-repeat is debounced (`30 ms` release debounce) so holding an arrow key drives continuously without stuttering. If **STOP** or **Spacebar** is triggered while an arrow key is still held down, that key remains suppressed until it is released and pressed again.
- **Speed Sliders**: Linear speed `0.02 – 0.50 m/s` (default `0.15 m/s`) and angular speed `0.10 – 2.00 rad/s` (default `0.80 rad/s`). Note that autonomous Nav2 speed in `config/nav2_params.yaml` is capped at `0.22 m/s` linear and `1.0 rad/s` angular (TurtleBot3 Burger limits).

---

## Project Structure

```text
turtlebot3_slam_house/
├── .gitignore                              # Ignores build/, install/, log/, __pycache__/, maps/, *.pgm (except !map/house.pgm)
├── CMakeLists.txt                          # Installs teleop_gui and launcher_gui plus launch/, rviz/, config/, map/
├── LICENSE                                 # Apache License 2.0
├── README.md                               # Project documentation and ROS 2 Humble Study Guide
├── package.xml                             # ROS 2 package metadata and runtime dependencies
├── config/
│   ├── mapper_params_online_async.yaml     # SLAM Toolbox online async mapping parameters
│   └── nav2_params.yaml                    # Nav2 parameters for TurtleBot3 Burger (Humble, use_sim_time: true)
├── docker/
│   ├── Dockerfile                          # osrf/ros:humble-desktop + Humble Gazebo/SLAM/Nav2 pkgs + house models
│   └── run.sh                              # X11, /dev/dri, --net=host, ROS_DOMAIN_ID=30 container runner
├── docs/
│   └── images/                             # Screenshots for README
│       ├── gazebo_house_world.png
│       ├── rviz_mapping_in_progress.png
│       ├── rviz_map_complete.png
│       └── teleop_gui.png
├── launch/
│   ├── slam_house.launch.py                # Gazebo House + slam_toolbox + rviz/slam_house.rviz + teleop_gui
│   ├── slam_nav.launch.py                  # Gazebo House + slam_toolbox + Nav2 navigation_launch + rviz/nav2_house.rviz
│   └── nav_house.launch.py                 # Gazebo House + Nav2 bringup (map_server + AMCL) + rviz/nav2_house.rviz
├── map/
│   ├── house.pgm                           # Geometric reference occupancy map (324 x 236 @ 0.05 m/px, origin [-8.1, -5.9])
│   └── house.yaml                          # Map metadata for map/house.pgm (default map for nav_house.launch.py)
├── rviz/
│   ├── slam_house.rviz                     # Mapping RViz2 layout (Map & RobotModel set to Transient Local)
│   └── nav2_house.rviz                     # Navigation RViz2 layout (costmaps, paths, footprint, Nav2 panel & GoalTool)
├── scripts/
│   ├── launcher_gui.py                     # Tkinter mode launcher GUI (SLAM / Nav2 / Save Map / Stop)
│   └── teleop_gui.py                       # Idle-silent Tkinter teleop GUI node (/cmd_vel only when driving)
└── tools/
    └── make_map.py                         # Generates map/house.{pgm,yaml} from turtlebot3_house model.sdf collisions
```

---

## Reference Environment & Packages (ROS 2 Humble)

- **Base Image**: `osrf/ros:humble-desktop` (Ubuntu 22.04 LTS / ROS 2 Humble Hawksbill)
- **`ros-humble-gazebo-ros-pkgs`**: Classic Gazebo 11 ROS 2 integration
- **`ros-humble-turtlebot3-gazebo`**: TurtleBot3 House world, Burger model, and Gazebo plugins
- **`ros-humble-slam-toolbox`**: 2D graph-based SLAM (`online_async_launch.py`)
- **`ros-humble-navigation2` / `ros-humble-nav2-bringup`**: Nav2 stack (`navigation_launch.py`, `bringup_launch.py`, `map_server`, `amcl`)
- **`python3-tk` / `python3-colcon-common-extensions`**: Tkinter GUI support and workspace build tooling

---

## License

This project is licensed under the [Apache License 2.0](LICENSE).

---

## ROS 2 Humble Study Guide (For Students)

Welcome to the beginner study guide! If you are a student new to robotics, Linux terminals, Docker containers, or ROS 2, this guide connects core ROS 2 concepts directly to the files in `turtlebot3_slam_house`.

---

### 1. What is ROS 2?

A modern robot is not one giant program—it is a team of specialized programs working together: sensor drivers reading lidar scans, state publishers tracking robot geometry, SLAM nodes building a map, navigation planners computing paths, and GUIs showing what the robot sees. **ROS 2 (Robot Operating System 2)** is the middleware framework that lets all of these pieces talk over named topics, services, actions, and coordinate transforms (`tf2`).

ROS 2 is not an operating system kernel like Linux or Windows; ROS 2 Humble runs on top of Ubuntu 22.04 Linux (or inside our Ubuntu 22.04 Docker container if your host runs a newer Ubuntu release such as 24.04).

> **Checkpoint**
>
> **Question**: Is ROS 2 an operating system like Linux or Windows that boots your computer hardware?
>
> **Answer**: No! ROS 2 is **middleware** (libraries and communication tools) running on top of Linux so separate robotics programs can communicate seamlessly.

> **Try It Yourself**
>
> Inside the container (`./docker/run.sh`) or on a Humble system, verify the active ROS 2 distribution:
> ```bash
> source /opt/ros/humble/setup.bash
> echo $ROS_DISTRO
> ```
> *Expected output*: `humble`

---

### 2. Core Building Blocks

#### Node (A Single Running Program)
- **Definition**: A **Node** is one standalone process with a single responsibility.
- **Concrete Example**: `scripts/teleop_gui.py` runs as the `/teleop_gui` node. Nav2 adds specialized lifecycle nodes such as `/planner_server`, `/controller_server`, `/bt_navigator`, `/behavior_server`, `/velocity_smoother`, `/map_server`, and `/amcl`.

#### Topic (A Publish/Subscribe Channel)
- **Definition**: A **Topic** is a named message bus for asynchronous data streams. **Publishers** send messages without knowing who listens; **Subscribers** receive them.
- **Concrete Example**: `teleop_gui` publishes `geometry_msgs/msg/Twist` messages to `/cmd_vel` only while you hold a key or button. During autonomous navigation, Nav2's `velocity_smoother` publishes smoothed `Twist` messages to `/cmd_vel` for Gazebo's `turtlebot3_diff_drive` plugin.
- **QoS & `Transient Local` vs `Volatile`**: Latched topics that rarely change—such as `/robot_description`, `/tf_static`, `/map`, `/global_costmap/costmap`, `/local_costmap/costmap`, and `/local_costmap/published_footprint`—publish with **`Transient Local`** durability so late-starting subscribers like RViz2 still receive the latest message immediately. Streaming data like `/scan` and replanned trajectories (`/plan`, `/local_plan`) use **`Volatile`** durability.

#### Package (An Organized App Folder)
- **Definition**: A **Package** bundles launch files, configs, nodes, and manifests (`package.xml` + `CMakeLists.txt`).
- **Concrete Example**: `turtlebot3_slam_house` bundles `launch/slam_house.launch.py`, `launch/slam_nav.launch.py`, `launch/nav_house.launch.py`, `config/mapper_params_online_async.yaml`, `config/nav2_params.yaml`, `rviz/slam_house.rviz`, `rviz/nav2_house.rviz`, and `scripts/teleop_gui.py`.

#### Workspace (Your Project Binder)
- **Definition**: A **Workspace** is the parent directory containing `src/` where `colcon build` compiles and installs packages.
- **Concrete Example**: Inside the Docker container, your workspace is `/ws` (with your host repo mounted at `/ws/src/turtlebot3_slam_house`). Natively, it is `~/slam_ws`.

#### Launch File (The Conductor)
- **Definition**: A **Launch file** starts and configures multiple ROS 2 nodes together.
- **Concrete Example**: This package provides three launch files:
  - `launch/slam_house.launch.py` — Gazebo House + `slam_toolbox` + `rviz/slam_house.rviz` + `teleop_gui`
  - `launch/slam_nav.launch.py` — Gazebo House + `slam_toolbox` + Nav2 (`navigation_launch.py`) + `rviz/nav2_house.rviz`
  - `launch/nav_house.launch.py` — Gazebo House + Nav2 (`bringup_launch.py` with `map_server` + `amcl`) + `rviz/nav2_house.rviz`

> **Checkpoint**
>
> **Question**: What happens if you try to run `ros2 launch turtlebot3_slam_house slam_house.launch.py` before running `source install/setup.bash`?
>
> **Answer**: ROS 2 will not find the `turtlebot3_slam_house` package in `$AMENT_PREFIX_PATH` and will raise `Package 'turtlebot3_slam_house' not found`.

> **Try It Yourself**
>
> Verify that your built workspace sees the package (run from `/ws` in Docker after `colcon build --symlink-install`):
> ```bash
> source /opt/ros/humble/setup.bash
> source /ws/install/setup.bash
> ros2 pkg list | grep turtlebot3_slam_house
> ```
> *Expected output*: `turtlebot3_slam_house`

---

### 3. Anatomy of This Workspace

Inside the Docker container (`/ws`) or a native workspace (`~/slam_ws`):

```text
/ws/                                      # Workspace root inside Docker container (~/slam_ws on native Linux)
├── src/                                  # SOURCE SPACE: Mounted host repo lives here
│   └── turtlebot3_slam_house/            # Our ROS 2 package (persists on host)
├── build/                                # BUILD SPACE: CMake/ament intermediate build files
├── install/                              # INSTALL SPACE: Executables, launch files, setup.bash
└── log/                                  # LOG SPACE: colcon build logs
```

#### Manifest Files: `package.xml` vs `CMakeLists.txt`
- **`package.xml`**: Declares runtime dependencies (`rclpy`, `geometry_msgs`, `turtlebot3_gazebo`, `gazebo_ros`, `slam_toolbox`, `navigation2`, `nav2_bringup`, `nav2_map_server`, `rviz2`, `robot_state_publisher`).
- **`CMakeLists.txt`**: Installs `scripts/teleop_gui.py` as executable `teleop_gui` into `lib/turtlebot3_slam_house/`, and installs `launch/`, `rviz/`, and `config/` into `share/turtlebot3_slam_house/`.

#### How the Launch Files Connect Nodes

In **`launch/slam_house.launch.py`** (mapping only):

```text
                 [ teleop_gui ]  (publishes ONLY while held; silent when idle)
                        │
                        ▼
                     /cmd_vel
                        │
                        ▼
[ Gazebo House ] ───► /scan ───► [ slam_toolbox ] ───► /map ───► [ RViz2 ]
  spawn (-2,-0.5)       │               ▲
                        └────► /tf ─────┘
```

1. **`set_tb3_model`**: Exports `TURTLEBOT3_MODEL=burger`.
2. **`turtlebot3_house_cmd`**: Starts Classic Gazebo (`gzserver` + `gzclient`) with the House world, spawns TurtleBot3 Burger's SDF model (`spawn_entity.py`) at `(-2.0, -0.5, 0.0)`, and starts `robot_state_publisher` reading the Burger URDF to broadcast `/robot_description` and `/tf_static`.
3. **`slam_toolbox_cmd`**: Starts `slam_toolbox` (`online_async_launch.py`) with `config/mapper_params_online_async.yaml`, consuming `/scan` and `/tf` (`odom -> base_footprint`) to publish `/map` and the `map -> odom` transform.
4. **`rviz2_cmd`** (when `use_rviz:=true`): Launches RViz2 with `rviz/slam_house.rviz`.
5. **`teleop_gui_cmd`** (when `use_teleop:=true`): Launches `teleop_gui`, publishing `Twist` messages to `/cmd_vel` at 10 Hz only while driving.

In **Nav2 launches** (`nav_house.launch.py` and `slam_nav.launch.py`):
- **`nav_house.launch.py`**: `map_server` serves the saved `.yaml`/`.pgm` map on `/map`, `amcl` localizes the robot using `/scan` and `/odom` (publishing `map -> odom`), and `planner_server`, `controller_server`, `behavior_server`, and `velocity_smoother` convert `/navigate_to_pose` goals into `/cmd_vel` commands.
- **`slam_nav.launch.py`**: Uses `slam_toolbox` instead of `map_server` + `amcl` so `/map` grows dynamically while Nav2 navigates within the already-mapped space.

> **Try It Yourself**
>
> Rebuild from `/ws` inside the container:
> ```bash
> cd /ws
> colcon build --symlink-install
> source /ws/install/setup.bash
> ```

---

### 4. Essential CLI Commands

1. **Source ROS 2 and the workspace** (inside `/ws` in Docker):
   ```bash
   source /opt/ros/humble/setup.bash
   source /ws/install/setup.bash
   ```
2. **Build with symlinks** (so edits to `.py`, `.launch.py`, `.yaml`, and `.rviz` files don't require rebuilding if using `--symlink-install`, except newly added files):
   ```bash
   colcon build --symlink-install
   ```
3. **Launch mapping, navigation, or SLAM + Nav2**:
   ```bash
   ros2 launch turtlebot3_slam_house slam_house.launch.py
   ```
4. **Run the standalone Teleop GUI node**:
   ```bash
   ros2 run turtlebot3_slam_house teleop_gui
   ```
5. **Inspect active topics and message rates**:
   ```bash
   ros2 topic list
   ros2 topic hz /cmd_vel
   ```
   When `teleop_gui` is idle, `ros2 topic hz /cmd_vel` prints nothing; while driving with an arrow key or button, it reports roughly `10 Hz`.
6. **Check Nav2 lifecycle node states**:
   ```bash
   ros2 lifecycle nodes
   ros2 lifecycle get /bt_navigator
   ```
7. **Check `TURTLEBOT3_MODEL`**:
   ```bash
   export TURTLEBOT3_MODEL=burger
   echo $TURTLEBOT3_MODEL
   ```
   *Expected output*: `burger`

---

### 5. Troubleshooting Lab

#### Mystery 1: `Package 'turtlebot3_gazebo' not found`
- **Cause**: Either `ros-humble-turtlebot3-gazebo` is not installed (natively) or `/opt/ros/humble/setup.bash` was not sourced.
- **Fix**: Inside Docker this package is preinstalled in `turtlebot3_slam_house:humble`. Natively on Ubuntu 22.04, install `sudo apt install ros-humble-turtlebot3-gazebo` and source `/opt/ros/humble/setup.bash`.

#### Mystery 2: `install/setup.bash: No such file or directory`
- **Cause**: The workspace has not been built in this container yet (`docker/run.sh` removes containers on exit with `--rm`).
- **Fix**: Build inside `/ws`:
  ```bash
  cd /ws
  colcon build --symlink-install
  source /ws/install/setup.bash
  ```

#### Mystery 3: `cannot open display` or Missing GUI Window
- **Cause**: X11 access was not granted or `DISPLAY` is unset on the host.
- **Fix**: Always start the container via `./docker/run.sh` from a desktop/X11 session so `xhost +local:root`, `DISPLAY`, and `/tmp/.X11-unix` are configured automatically (and run `xhost -local:root` on the host after finishing).

#### Mystery 4: `E: Unable to locate package ros-humble-gazebo-ros-pkgs` (Native Ubuntu 22.04)
- **Cause**: You are either on an Ubuntu version other than 22.04 (such as Ubuntu 24.04) or `universe` / ROS 2 apt sources are not enabled on Ubuntu 22.04.
- **Fix**: On Ubuntu 24.04, do **not** install Humble on the host—use `./docker/run.sh`. On native Ubuntu 22.04:
  ```bash
  sudo apt-get install software-properties-common
  sudo add-apt-repository universe
  sudo apt update
  sudo apt install ros-humble-gazebo-ros-pkgs
  ```

#### Mystery 5: Gazebo Stuck on `"Preparing your world..."`
- **Cause**: Classic Gazebo stalls trying to download house furniture models from `http://models.gazebosim.org/`.
- **Fix**: Our `docker/Dockerfile` already solves this automatically by sparse-cloning `cafe_table`, `first_2015_trash_can`, `mailbox`, and `table_marble` into `/usr/share/gazebo-11/models/`. If running natively on Ubuntu 22.04, clone those models into `~/.gazebo/models/`:
  ```bash
  git clone --depth 1 --filter=blob:none --sparse https://github.com/osrf/gazebo_models.git /tmp/gazebo_models
  cd /tmp/gazebo_models && git sparse-checkout set cafe_table first_2015_trash_can mailbox table_marble
  mkdir -p ~/.gazebo/models && cp -r cafe_table first_2015_trash_can mailbox table_marble ~/.gazebo/models/
  ```

#### Mystery 6: `TURTLEBOT3_MODEL` not set or custom `map` path not found
- **Cause**: TurtleBot3 packages require `TURTLEBOT3_MODEL=burger`, or a custom `map:=<path>` passed to `nav_house.launch.py` does not point to an existing `.yaml` file.
- **Fix**: `nav_house.launch.py` defaults to `<package share>/map/house.yaml` (so omitting `map:=` works out of the box), and all three launch files set `TURTLEBOT3_MODEL=burger` automatically alongside `docker/Dockerfile`:
  ```bash
  ros2 launch turtlebot3_slam_house nav_house.launch.py
  ```

---

### 6. End-of-Guide Quiz

1. Why must saved maps in Docker be written under `/ws/src/turtlebot3_slam_house/maps/` instead of `~/maps/`?
2. Why does `scripts/teleop_gui.py` stay silent when idle instead of continuously publishing zero velocities?
3. What happens if you try to run `ros2 lifecycle set /slam_toolbox ...` or `/slam_toolbox/clear_changes` to reset the map in Humble?
4. When using `slam_nav.launch.py`, where should you place **Nav2 Goal** targets?
5. Why do `Map`, `RobotModel`, and Costmap displays in `rviz/nav2_house.rviz` use `Transient Local` durability?

#### Quiz Answer Key

1. Because `docker/run.sh` launches containers with `--rm`; `/root` inside the container disappears on exit, whereas `/ws/src/turtlebot3_slam_house` is bind-mounted from the host (and `maps/` is gitignored).
2. Continuous zero `/cmd_vel` messages from teleop would override or fight Nav2's `/cmd_vel` velocity commands during autonomous navigation.
3. Humble's `slam_toolbox` is not a lifecycle node and `clear_changes` does not erase the map; stop and restart the launch (or restart `slam_toolbox`) to begin a fresh map.
4. Inside the already-mapped area (`map`), because `slam_toolbox` has not yet scanned walls and obstacles in unknown regions.
5. So latched messages published before RViz2 starts (or late-joins) are still delivered immediately upon subscription.
