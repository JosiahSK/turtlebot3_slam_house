#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
IMAGE_NAME="${IMAGE_NAME:-turtlebot3_slam_house:humble}"
CONTAINER_NAME="${CONTAINER_NAME:-turtlebot3_slam_house_humble}"

if ! docker image inspect "${IMAGE_NAME}" >/dev/null 2>&1; then
  echo "Building Docker image ${IMAGE_NAME}..."
  docker build -t "${IMAGE_NAME}" "${SCRIPT_DIR}"
fi

# Allow local root connections to the host X server for Gazebo / RViz2 / Tkinter
if command -v xhost >/dev/null 2>&1; then
  xhost +local:root >/dev/null 2>&1 || true
fi

TTY_ARGS=()
if [ -t 0 ] && [ -t 1 ]; then
  TTY_ARGS=(-it)
fi

if docker ps --format '{{.Names}}' | grep -qx "${CONTAINER_NAME}"; then
  if [ "$#" -gt 0 ]; then
    exec docker exec "${TTY_ARGS[@]}" "${CONTAINER_NAME}" /ros_entrypoint.sh "$@"
  else
    exec docker exec "${TTY_ARGS[@]}" "${CONTAINER_NAME}" /ros_entrypoint.sh bash
  fi
fi

DOCKER_ARGS=(
  --rm
  --name "${CONTAINER_NAME}"
  --net=host
  --device /dev/dri
  -e "DISPLAY=${DISPLAY:-:0}"
  -e "QT_X11_NO_MITSHM=1"
  -e "ROS_DOMAIN_ID=30"
  -v /tmp/.X11-unix:/tmp/.X11-unix:rw
  -v "${REPO_DIR}:/ws/src/turtlebot3_slam_house"
)

if [ "$#" -gt 0 ]; then
  exec docker run "${TTY_ARGS[@]}" "${DOCKER_ARGS[@]}" "${IMAGE_NAME}" "$@"
else
  exec docker run "${TTY_ARGS[@]}" "${DOCKER_ARGS[@]}" "${IMAGE_NAME}" bash
fi
