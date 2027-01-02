# TurtleBot3 Burger SLAM & Nav2 House Simulation (ROS 2 Humble)

Drive a simulated **TurtleBot3 Burger** robot inside a Gazebo house world, map rooms with **SLAM** (`slam_toolbox`), and navigate autonomously with **Nav2** (`config/nav2_params.yaml`).

> [!TIP]
> **[Start here: student course](docs/LEARN_SLAM_NAV2.md)** — follow Lessons 0–8 step by step in the simulator.

> [!NOTE]
> **Branch**: You are on the **`humble`** branch (ROS 2 Humble + Classic Gazebo).
> For ROS 2 Jazzy (Gazebo Sim), switch to [`main`](https://github.com/JosiahSK/turtlebot3_slam_house/tree/main).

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

## Your first run

Follow these numbered steps in order to go from installing Docker to watching the robot drive around the house with the **Mode Launcher** GUI.

### Step 1: Install Docker and fix the permission-denied error

If Docker is not installed on your Ubuntu computer yet, install it and add your user account to the `docker` group so you do not get `permission denied while trying to connect to the Docker daemon socket`.

**On your computer:**

```bash
sudo apt-get update
sudo apt-get install -y docker.io
sudo usermod -aG docker "$USER"
newgrp docker
```

- **What it does**: Updates Ubuntu's package list, installs Docker Engine, adds your Linux user to the `docker` permission group, and refreshes your current terminal's groups.
- **What each important part means**:
  - `docker.io`: Ubuntu's Docker Engine package.
  - `usermod -aG docker "$USER"`: Appends (`-a`) your user to group (`-G`) `docker` so you can run `docker` without `sudo`.
  - `newgrp docker`: Activates the new group in your open terminal right away (for new terminals later, log out and log back into Ubuntu once).
- **What you should see**: Package installation finishing without errors, followed by your normal terminal prompt. Running `docker --version` should print the installed Docker version.
- **How to stop it**: Each command finishes on its own (press `Ctrl+C` if you need to cancel `apt-get`).

---

### Step 2: Download (clone) this repository

Clone the **`humble`** branch into your home folder (avoid `/tmp` because Ubuntu's Snap Docker cannot share `/tmp` into containers).

**On your computer:**

```bash
cd ~
git clone -b humble https://github.com/JosiahSK/turtlebot3_slam_house.git
cd turtlebot3_slam_house
```

- **What it does**: Downloads the project folder (`turtlebot3_slam_house`) onto your computer and moves your terminal into it.
- **What each important part means**:
  - `cd ~`: Moves into your home directory (`/home/<your-name>`).
  - `-b humble`: Checks out the ROS 2 Humble branch instead of `main`.
- **What you should see**: `Cloning into 'turtlebot3_slam_house'...` and `Resolving deltas: 100%, done.`, then your prompt ends inside `turtlebot3_slam_house`.
- **How to stop it**: Finishes automatically once the download completes.

---

### Step 3: Build and enter the Humble Docker container

**On your computer:**

```bash
./docker/run.sh
```

- **What it does**: Starts an Ubuntu 22.04 + ROS 2 Humble Docker container with X11 screen forwarding so Gazebo, RViz2, and GUI windows can appear on your desktop. On the very first run, it automatically builds the Docker image (`turtlebot3_slam_house:humble`) from `docker/Dockerfile`, which can take several minutes.
- **What each important part means**:
  - `./docker/run.sh`: Runs the helper script inside `docker/`. It grants local X11 access (`xhost +local:root`), sets `ROS_DOMAIN_ID=30`, sets `TURTLEBOT3_MODEL=burger`, uses `--rm` (container deletes itself on exit), and mounts your repo at `/ws/src/turtlebot3_slam_house` inside the container.
- **What you should see**: On first run, `docker build` logs followed by a container shell prompt like `root@<hostname>:/ws#`. Wait—your files saved inside `/ws/src/turtlebot3_slam_house` stay on your computer even after exiting!
- **How to stop it**: When you are completely finished using the container, type `exit` inside the container shell and press `Enter`.

---

### Step 4: Build the ROS 2 workspace inside the container

Every time you start a brand-new container (because `--rm` cleans temporary build folders on exit), build once in `/ws`.

**Inside the container:**

```bash
colcon build --symlink-install
source install/setup.bash
```

- **What it does**: Compiles and installs the `turtlebot3_slam_house` package into `/ws/install/` and tells ROS 2 where to find its launch files, maps, configs, and GUIs.
- **What each important part means**:
  - `colcon build`: ROS 2's build tool for all packages in `/ws/src/`.
  - `--symlink-install`: Links Python scripts, YAML configs, and launch files instead of copying them, so quick edits take effect without rebuilding (unless you add brand-new files).
  - `source install/setup.bash`: Loads this workspace into your active terminal environment so `ros2 run` and `ros2 launch` can find `turtlebot3_slam_house`.
- **What you should see**: `Starting >>> turtlebot3_slam_house`, `Finished <<< turtlebot3_slam_house`, and `Summary: 1 package finished`.
- **How to stop it**: Both commands finish on their own in a few seconds.

---

### Step 5: Open the Mode Launcher GUI

**Inside the container:**

```bash
ros2 run turtlebot3_slam_house launcher_gui
```

- **What it does**: Opens the **TurtleBot3 Mode Launcher** control window so you can switch between **SLAM** and **Nav2**, save maps, and stop simulations with mouse clicks instead of juggling terminals.
- **What each important part means**:
  - `ros2 run`: Starts one standalone executable program from a ROS 2 package.
  - `turtlebot3_slam_house`: The package name.
  - `launcher_gui`: The installed executable for `scripts/launcher_gui.py`.
- **What you should see**: A small dark window titled **TurtleBot3 Mode Launcher** with four buttons (**SLAM**, **Nav2**, **Save Map**, **Stop**) and a status bar at the bottom reading `Idle - ready to launch`.
- **How to stop it**: Close the launcher window (`X` button) or press `Ctrl+C` in its terminal. Closing the window automatically stops any simulation or navigation process it started.

---

### Step 6: Make the robot move using the Launcher GUI

With **TurtleBot3 Mode Launcher** open, try both autonomous navigation (**Nav2**) and manual mapping (**SLAM**):

1. **Try autonomous navigation first (Nav2)**:
   - Click **Nav2** in the launcher window. Because no map has been saved in this launcher session yet, it loads the built-in reference house map (`map/house.yaml`).
   - Wait ~10–15 seconds until **Gazebo** (`turtlebot3_house`) and **RViz2** open, the **Navigation 2** panel in RViz2 shows **Navigation: active**, and the map/costmap colors appear.
   - In the top RViz2 toolbar, click **Nav2 Goal**. Click inside a white hallway (for example just through the front door), **hold and drag** in the direction you want the robot to face, and release. You should see a red global path line appear and the TurtleBot3 drive there in both Gazebo and RViz2!

2. **Switch to SLAM, drive manually, and save your own map**:
   - Click **SLAM** in the launcher window. The launcher automatically sends `SIGINT` (waits up to 15 seconds, then `SIGKILL` if needed) to close Nav2 and Gazebo cleanly without freezing the window, then starts `slam_nav.launch.py use_teleop:=true`.
   - Wait until Gazebo, RViz2, and **TurtleBot3 Teleop Controller** appear.
   - Click the **TurtleBot3 Teleop Controller** window and hold the keyboard **Arrow keys** (or the on-screen arrows) to drive out into the rooms. Watch the map grow in RViz2! (Press **Spacebar** or click **STOP** for an immediate brake.)
   - Click **Save Map** in the launcher window (only enabled while in SLAM). Wait 1–3 seconds until the status line says `Saved map: /ws/src/turtlebot3_slam_house/maps/my_house_map.yaml`.
   - Click **Nav2** again. Because you saved a map while this launcher window was open, Nav2 now loads `/ws/src/turtlebot3_slam_house/maps/my_house_map.yaml`. Send another **Nav2 Goal** in RViz2 inside the area you mapped!
   - Click **Stop** in the launcher window to shut down Gazebo, RViz2, and all ROS 2 nodes cleanly. (If you ever try to click **Nav2**, **Stop**, or close the window while in SLAM without saving first, an **Unsaved SLAM Map** popup asks whether you want to discard the map.)

---

### Step 7: Exit and clean up X11 access

When you are finished for the day, exit every open container terminal, then revoke the temporary display permission on your host.

**Inside the container:**

```bash
exit
```

- **What it does**: Closes your interactive shell inside the Docker container (and removes the temporary container because `./docker/run.sh` uses `--rm`).
- **What each important part means**: `exit` ends the container's bash session.
- **What you should see**: Your prompt returns to your normal Ubuntu computer terminal.
- **How to stop it**: Finishes immediately.

**On your computer:**

```bash
xhost -local:root
```

- **What it does**: Removes the local-root X11 display access rule that `./docker/run.sh` added for Gazebo/RViz2/Tkinter.
- **What each important part means**:
  - `xhost`: Controls which programs may draw windows on your X11 screen.
  - `-local:root`: Revokes local root user access once no container needs GUI windows.
- **What you should see**: `non-network local connections being removed from access control list`.
- **How to stop it**: Finishes immediately.

---

## Manual launches & CLI workflows (without the Launcher GUI)

If you prefer running launch files from the terminal instead of clicking buttons in `launcher_gui`, you can launch each mode directly.

> [!WARNING]
> **Press `Ctrl+C` before starting another launch!**
> Running a second `ros2 launch` while an earlier Gazebo, SLAM, or Nav2 session is still active causes duplicate `gzserver` processes, broken transforms, and fighting robots. Always press **`Ctrl+C`** in the running launch terminal and wait until all processes finish shutting down before starting another launch (or use `launcher_gui`, which handles this for you).

### Opening a second container terminal

Whenever a terminal inside the container is busy running `ros2 launch` and you need another shell to inspect topics, save a map, or send CLI goals, open a second host terminal in your repo folder and run `./docker/run.sh` again.

**On your computer:**

```bash
cd ~/turtlebot3_slam_house
./docker/run.sh
```

- **What it does**: Connects a second terminal (`docker exec`) into the already-running `turtlebot3_slam_house_humble` container without starting a duplicate container.
- **What each important part means**:
  - `cd ~/turtlebot3_slam_house`: Ensures `./docker/run.sh` runs from the repository root.
  - `./docker/run.sh`: Detects that `turtlebot3_slam_house_humble` is already running and opens an extra bash shell inside it with `/ws/install/setup.bash` sourced.
- **What you should see**: A second `root@<hostname>:/ws#` container prompt.
- **How to stop it**: Type `exit` in that extra shell when finished.

---

### Option A: Mapping only (`slam_house.launch.py`)

**Inside the container:**

```bash
ros2 launch turtlebot3_slam_house slam_house.launch.py
```

- **What it does**: Starts Classic Gazebo House with TurtleBot3 Burger, `slam_toolbox` mapping, RViz2 (`rviz/slam_house.rviz`), and the Teleop GUI (`teleop_gui`) without Nav2.
- **What each important part means**:
  - `ros2 launch`: Starts a Python launch file that coordinates multiple ROS 2 nodes together.
  - `slam_house.launch.py`: Uses `use_sim_time:=true`, `use_rviz:=true`, and `use_teleop:=true` by default.
- **What you should see**: Gazebo House window, RViz2 showing the laser scan and growing 2D map, and the **TurtleBot3 Teleop Controller** window. Drive around until all rooms are filled in:

![SLAM Mapping in Progress](docs/images/rviz_mapping_in_progress.png)

- **How to stop it**: Press **`Ctrl+C`** in the terminal where you ran `ros2 launch` and wait until the prompt returns before starting another launch.

To save the map while `slam_house.launch.py` (or `slam_nav.launch.py`) is running, open a **second container terminal** and run:

**Inside the container:**

```bash
mkdir -p /ws/src/turtlebot3_slam_house/maps
ros2 run nav2_map_server map_saver_cli -f /ws/src/turtlebot3_slam_house/maps/my_house_map --ros-args -p use_sim_time:=true
```

- **What it does**: Creates the `maps/` folder inside your mounted repository and saves the live `/map` topic into `my_house_map.yaml` and `my_house_map.pgm`.
- **What each important part means**:
  - `mkdir -p`: Creates the directory if missing (`-p` avoids error if it already exists). Save under `/ws/src/turtlebot3_slam_house/maps/` (not `~/maps/`) so files survive after the `--rm` container exits.
  - `-f .../my_house_map`: Base file path without extension (writes `.yaml` + `.pgm`).
  - `--ros-args -p use_sim_time:=true`: Tells `map_saver_cli` to sync timestamps with Gazebo's simulated `/clock`.
- **What you should see**: `Map saved successfully` in the terminal and two files in `/ws/src/turtlebot3_slam_house/maps/`.
- **How to stop it**: Finishes on its own once saved.

> [!NOTE]
> **How to reset / erase a map in SLAM**: In ROS 2 Humble, `slam_toolbox` is not a lifecycle node (`ros2 lifecycle` commands do not work on it), and calling `/slam_toolbox/clear_changes` does not erase the built map. Press `Ctrl+C` and relaunch `slam_house.launch.py` (or click **SLAM** in `launcher_gui`) to start with a clean map.

---

### Option B: Nav2 on a known map (`nav_house.launch.py`)

**Inside the container:**

```bash
ros2 launch turtlebot3_slam_house nav_house.launch.py
```

- **What it does**: Starts Gazebo House, `map_server`, AMCL localization (initial pose `(-2.0, -0.5, 0.0)`), the Nav2 stack, and RViz2 (`rviz/nav2_house.rviz`), without starting `slam_toolbox`.
- **What each important part means**:
  - Default `map`: Automatically loads `<share>/map/house.yaml`, a clean geometric map built from Gazebo's house model so localization aligns accurately right at spawn.
- **What you should see**: Gazebo House, plus RViz2 showing the full house map, global/local costmaps, robot footprint, and **Navigation 2** panel showing **active**.
- **How to stop it**: Press **`Ctrl+C`** in the terminal where you ran `ros2 launch` and wait for shutdown before launching anything else.

To navigate on your own saved SLAM map instead:

**Inside the container:**

```bash
ros2 launch turtlebot3_slam_house nav_house.launch.py map:=/ws/src/turtlebot3_slam_house/maps/my_house_map.yaml
```

- **What it does**: Same Nav2 stack as above, but replaces the default reference map with your saved `my_house_map.yaml`.
- **What each important part means**:
  - `map:=...`: Overrides the `map` launch argument with the full path to a `.yaml` map whose origin matches spawn `(-2.0, -0.5, 0.0)` (otherwise use **2D Pose Estimate** in RViz2).
- **What you should see**: RViz2 displays your saved map inside the costmaps.
- **How to stop it**: Press **`Ctrl+C`** in its terminal and wait for exit.

To send a navigation goal from a **second container terminal** instead of clicking **Nav2 Goal** in RViz2:

**Inside the container:**

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: 'map'}, pose: {position: {x: 1.1, y: 0.4, z: 0.0}, orientation: {w: 1.0}}}}"
```

- **What it does**: Commands Nav2's action server to plan a path and drive the robot through the front door into `(1.1, 0.4)` in the central hallway.
- **What each important part means**:
  - `ros2 action send_goal`: Sends an asynchronous ROS 2 action goal and waits for completion.
  - `/navigate_to_pose`: Nav2's `bt_navigator` goal topic of type `nav2_msgs/action/NavigateToPose`.
  - `frame_id: 'map'`: Expresses `(x: 1.1, y: 0.4)` in world/map coordinates (meters).
- **What you should see**: `Goal accepted`, live distance feedback while the robot drives in Gazebo/RViz2, and `Goal finished with status: SUCCEEDED`.
- **How to stop it**: Finishes automatically when the robot arrives (or press `Ctrl+C` in the terminal to stop watching / cancel).

---

### Option C: Simultaneous SLAM + Nav2 (`slam_nav.launch.py`)

**Inside the container:**

```bash
ros2 launch turtlebot3_slam_house slam_nav.launch.py use_teleop:=true
```

- **What it does**: Runs `slam_toolbox` together with Nav2 (`navigation_launch.py`) and optional Teleop GUI, so you can build the map and navigate in the same session (`amcl` and `map_server` are not started).
- **What each important part means**:
  - `use_teleop:=true`: Also opens **TurtleBot3 Teleop Controller** (default is `false` for `slam_nav.launch.py`) so you can drive into new rooms if needed.
- **What you should see**: Gazebo, RViz2 showing the live growing map and costmaps, plus the Teleop GUI window. Keep **Nav2 Goal** points inside areas already visible on the `/map` (if you click outside the current `/map` bounding box, `planner_server` aborts with `worldToMap failed`).
- **How to stop it**: Press **`Ctrl+C`** in the launch terminal and wait until shutdown finishes before starting another launch.

To run headless without RViz2 or Teleop (for example while scripting CLI goals in `slam_house.launch.py`):

**Inside the container:**

```bash
ros2 launch turtlebot3_slam_house slam_house.launch.py use_rviz:=false use_teleop:=false
```

- **What it does**: Starts Gazebo House and `slam_toolbox` only, skipping RViz2 and the Teleop window to save CPU/GPU resources.
- **What each important part means**:
  - `use_rviz:=false`: Skips starting `rviz2`.
  - `use_teleop:=false`: Skips starting `teleop_gui`.
- **What you should see**: Gazebo House running with `/scan`, `/odom`, and `/map` publishing.
- **How to stop it**: Press **`Ctrl+C`** in the launch terminal and wait for clean exit.

---

## Quick check commands

Use these inside a second container shell (`./docker/run.sh` on your computer) while a simulation is running to verify topics, nodes, and environment variables.

### Check ROS 2 distro, package, and TurtleBot3 model

**Inside the container:**

```bash
echo "ROS_DISTRO=$ROS_DISTRO TURTLEBOT3_MODEL=$TURTLEBOT3_MODEL"
ros2 pkg list | grep turtlebot3_slam_house
```

- **What it does**: Prints your active ROS 2 distro and TurtleBot3 model, then checks that `colcon build` registered this package.
- **What each important part means**:
  - `ROS_DISTRO` must be `humble` and `TURTLEBOT3_MODEL` must be `burger`.
  - `ros2 pkg list | grep ...`: Searches installed ROS 2 packages for `turtlebot3_slam_house`.
- **What you should see**: `ROS_DISTRO=humble TURTLEBOT3_MODEL=burger` followed by `turtlebot3_slam_house`.
- **How to stop it**: Both commands finish immediately.

### Run the standalone Teleop GUI & inspect `/cmd_vel`

**Inside the container:**

```bash
ros2 run turtlebot3_slam_house teleop_gui
```

- **What it does**: Opens the **TurtleBot3 Teleop Controller** window by itself without starting Gazebo or RViz2.
- **What each important part means**: Runs the installed `teleop_gui` binary from `scripts/teleop_gui.py`.
- **What you should see**: The Teleop GUI window (`Linear` and `Angular` sliders, arrow buttons, **STOP** button).
- **How to stop it**: Close the window or press `Ctrl+C` in its terminal.

In another container terminal, inspect topics and velocity rate:

**Inside the container:**

```bash
ros2 topic list
ros2 topic hz /cmd_vel
```

- **What it does**: Lists all active ROS 2 topics, then measures how often velocity commands are published on `/cmd_vel`.
- **What each important part means**:
  - `ros2 topic hz /cmd_vel`: Prints message frequency in Hz. Because `teleop_gui` stays silent when idle, nothing prints until you hold a drive key/button (`~10 Hz`), and one `0` Twist stops motion on release.
- **What you should see**: Topic names (`/scan`, `/odom`, `/map`, `/cmd_vel`, etc.), then silence while idle and `average rate: ~10.0` while holding an arrow key.
- **How to stop it**: `ros2 topic list` finishes automatically; press `Ctrl+C` to stop `ros2 topic hz`.

### Check Nav2 lifecycle nodes

**Inside the container:**

```bash
ros2 lifecycle nodes
ros2 lifecycle get /bt_navigator
```

- **What it does**: Lists managed Nav2 lifecycle nodes and queries the current state of `/bt_navigator`.
- **What each important part means**:
  - Nav2 nodes start `unconfigured` and must reach `active [3]` before accepting navigation goals (`slam_toolbox` in Humble is not in this list).
- **What you should see**: Nav2 node names (`/bt_navigator`, `/controller_server`, `/planner_server`, etc.), followed by `active [3]`.
- **How to stop it**: Both commands finish on their own.

---

## Beginner Troubleshooting

- **`permission denied while trying to connect to the Docker daemon socket`**: Run `sudo usermod -aG docker "$USER"` then `newgrp docker` **On your computer** (Step 1), or log out and back into Ubuntu once.
- **`install/setup.bash: No such file or directory`**: The `--rm` flag removes `/ws/build` and `/ws/install` when you close a container. Run `colcon build --symlink-install && source install/setup.bash` **Inside the container** after starting `./docker/run.sh`.
- **`cannot open display` / GUI windows missing**: Always launch the container via `./docker/run.sh` from an active desktop/X11 session so `xhost +local:root`, `DISPLAY`, and `/tmp/.X11-unix` are set up.
- **`Package 'turtlebot3_gazebo' not found`**: Inside Docker it is preinstalled (`docker/Dockerfile`). On native Ubuntu 22.04, run `sudo apt install ros-humble-turtlebot3-gazebo` and `source /opt/ros/humble/setup.bash`.
- **`E: Unable to locate package ros-humble-gazebo-ros-pkgs` on Ubuntu 24.04**: Do **not** install ROS 2 Humble natively on Ubuntu 24.04; use `./docker/run.sh` instead. On native Ubuntu 22.04, make sure the `universe` repository and ROS 2 apt source are enabled (`sudo add-apt-repository universe && sudo apt update`).
- **Gazebo stuck on `"Preparing your world..."`**: Classic Gazebo stalls trying to download house furniture models online. `docker/Dockerfile` preloads `cafe_table`, `first_2015_trash_can`, `mailbox`, and `table_marble` into `/usr/share/gazebo-11/models/`. If running natively on Ubuntu 22.04 without Docker, download them into `~/.gazebo/models/`:

  **On your computer (Native Ubuntu 22.04 only):**

  ```bash
  git clone --depth 1 --filter=blob:none --sparse https://github.com/osrf/gazebo_models.git /tmp/gazebo_models
  cd /tmp/gazebo_models && git sparse-checkout set cafe_table first_2015_trash_can mailbox table_marble
  mkdir -p ~/.gazebo/models && cp -r cafe_table first_2015_trash_can mailbox table_marble ~/.gazebo/models/
  ```

  - **What it does**: Downloads only the four house furniture folders needed by the Gazebo world and copies them where Classic Gazebo looks locally.
  - **What each important part means**: `--depth 1 --sparse` downloads only those four folders instead of the entire repository.
  - **What you should see**: The four model folders copied into `~/.gazebo/models/` with no errors.
  - **How to stop it**: Finishes automatically once copied.

- **Custom `map:=` fails to load**: `nav_house.launch.py` already defaults to `<package share>/map/house.yaml`, so only pass `map:=` when loading your own `.yaml` file, and use the full absolute path (e.g., `/ws/src/turtlebot3_slam_house/maps/my_house_map.yaml`).
- **Second terminal / fresh workspace fails `ros2 pkg` lookup**: Ensure you sourced `/opt/ros/humble/setup.bash` and `/ws/install/setup.bash` and that `TURTLEBOT3_MODEL=burger` is set.

---

## Technical Details, Reference & Test Results

### Verified Test Results (ROS 2 Humble Docker on Ubuntu 24.04 Host)

> [!NOTE]
> All checks below ran inside the **ROS 2 Humble Docker container** (`osrf/ros:humble-desktop` via `./docker/run.sh`) on an Ubuntu 24.04 host. Native Ubuntu 22.04 bare-metal execution has **not** been tested.

- **Default Nav2 (`nav_house.launch.py` with `map/house.yaml`)**: All 11 Nav2 lifecycle nodes reached `active [3]`. Passed **12/12** goals across all 7 rooms under strict limits (`SUCCEEDED`, `|map - odom| < 0.2 m`, `|odom - goal| <= 0.35 m`; observed max `|map - odom| = 0.139 m`, max `|odom - goal| = 0.297 m`).
- **Simultaneous SLAM + Nav2 (`slam_nav.launch.py`)**: All 9 Nav2 lifecycle nodes reached `active [3]`. In a 22-waypoint full-house tour using sequential doorway-visible waypoints, all 22 goals returned `SUCCEEDED` with `|map - odom| <= 0.153 m < 0.2 m`; **21/22** goals met `|odom - goal| <= 0.35 m`, while Goal 10 (Room 4) stopped at `|odom - goal| = 0.362 m` (`0.012 m` over `0.35 m` due to live SLAM drift combining with Nav2's `xy_goal_tolerance: 0.25`). Jumping straight outside `slam_toolbox`'s expanded `/map` bounding box aborts (`worldToMap failed: ... The goal sent to the planner is off the global costmap`).
- **Mode Launcher GUI (`ros2 run turtlebot3_slam_house launcher_gui`)**: Tested the full transition sequence **`Nav2 -> SLAM -> Save Map -> Nav2 -> Stop`** plus unsaved-SLAM dialog prompt (declining keeps SLAM active) and window-close cleanup:
  - First `Nav2` loaded `/ws/install/turtlebot3_slam_house/share/turtlebot3_slam_house/map/house.yaml` (`gzserver` PID `165`, `29` nodes) and completed `(1.10, 0.40)` (`SUCCEEDED`, `|map - odom| = 0.066 m`, `|odom - goal| = 0.297 m`).
  - Switching `Nav2 -> SLAM` terminated `gzserver` PID `165` cleanly via `SIGINT`, started `gzserver` PID `926` (`28` nodes including `/slam_toolbox` and `/teleop_gui`, no `/amcl` or `/map_server`).
  - Clicking **Save Map** updated `/ws/src/turtlebot3_slam_house/maps/my_house_map.yaml` and `.pgm`.
  - Switching `SLAM -> Nav2` terminated `gzserver` PID `926` cleanly via `SIGINT`, started `gzserver` PID `1894` loading `/ws/src/turtlebot3_slam_house/maps/my_house_map.yaml`, and completed `(1.10, 0.40)` (`SUCCEEDED`, `|map - odom| = 0.083 m`, `|odom - goal| = 0.149 m`).
  - Clicking **Stop** shut down Gazebo (`gzserver PIDs: []`, `ROS 2 Nodes (0)`), and closing the window while running SLAM prompted on unsaved map and cleanly stopped the child process group.

---

### Technical Architecture & Parameters

- **Gazebo House Spawn**: TurtleBot3 Burger spawns at `(-2.0, -0.5, 0.0)` inside `turtlebot3_house` via `turtlebot3_gazebo`.
- **Nav2 Configuration (`config/nav2_params.yaml`)**:
  - `use_sim_time: true` across all nodes, `robot_radius: 0.11`, `inflation_radius: 0.3` in global & local costmaps, `/scan` obstacle range `<= 3.0 m` / raytrace `<= 3.5 m`.
  - Speed caps in `controller_server` (`FollowPath`, DWB) and `velocity_smoother`: `0.22 m/s` linear, `1.0 rad/s` angular (`xy_goal_tolerance: 0.25`).
  - AMCL: `DifferentialMotionModel`, `base_frame_id: base_footprint`, `set_initial_pose: true` at `(-2.0, -0.5, 0.0)`.
- **SLAM Configuration (`config/mapper_params_online_async.yaml`)**: Online async `slam_toolbox` (`base_frame: base_footprint`, `resolution: 0.05`, `max_laser_range: 3.5`, `map_update_interval: 2.0`).
- **RViz2 Navigation View (`rviz/nav2_house.rviz`)**: Configures `Grid`, `RobotModel` (`/robot_description`), `TF`, `LaserScan` (`/scan`), `Map` (`/map`), `Global Costmap`, `Global Path` (`/plan`), `Local Costmap`, `Local Path` (`/local_plan`), `Footprint` (`/local_costmap/published_footprint`), `Navigation 2` panel, `Nav2 Goal` tool, and `2D Pose Estimate`. Topics `/map`, `/robot_description`, costmaps, and `/local_costmap/published_footprint` use `Transient Local` durability so late-starting RViz2 windows still display latched data.
- **Idle-Silent Teleop GUI (`scripts/teleop_gui.py`)**:

  <p align="center">
    <img src="docs/images/teleop_gui.png" alt="TurtleBot3 Teleop GUI Controller" width="380">
  </p>

  - Publishes `/cmd_vel` at 10 Hz **only while** an arrow button or keyboard arrow key is held, sends one zero `Twist` on release / focus loss / **STOP** / **Spacebar**, debounces X11 keyboard auto-repeat (`30 ms`), suppresses held keys after **STOP** or **Spacebar** until released, and offers linear (`0.02 – 0.50 m/s`, default `0.15 m/s`) and angular (`0.10 – 2.00 rad/s`, default `0.80 rad/s`) sliders.
- **Mode Launcher GUI (`scripts/launcher_gui.py`)**: Stops the previous launch process group (`os.killpg` `SIGINT`, polls non-zombie PIDs in `/proc` for up to `15 s`, then `SIGKILL`) on a background thread so Tkinter never blocks; tracks `my_house_map.yaml` saved within the open window session; prompts before leaving unsaved SLAM; stops everything on window close.
- **Reference Map Generator (`tools/make_map.py`, maintainers only)**: Slices SDF box, cylinder, and scaled/COLLADA-unit-converted mesh collisions at `z = 0.19 m` and flood-fills indoor rooms from `(1.0, 0.4)` stopping at front door `(0.6, -0.175)–(1.65, -0.175)` to generate `map/house.pgm` (`324 x 236 @ 0.05 m/px`, origin `[-8.1, -5.9, 0.0]`) and `map/house.yaml`. Because `map/house.pgm` and `map/house.yaml` are already committed and installed, end users do **not** need to run this script. Maintainers regenerating the map inside the Humble container need an isolated virtual environment (so `numpy` does not conflict with Ubuntu 22.04's system `scipy`):

  **Inside the container (maintainers only):**

  ```bash
  apt-get update && apt-get install -y python3-venv python3-pip
  python3 -m venv /tmp/map_venv
  /tmp/map_venv/bin/pip install trimesh pycollada numpy
  /tmp/map_venv/bin/python /ws/src/turtlebot3_slam_house/tools/make_map.py
  ```

  - **What it does**: Installs `venv`/`pip`, creates a temporary Python environment at `/tmp/map_venv`, installs `trimesh`, `pycollada`, and `numpy`, and regenerates `map/house.pgm` and `map/house.yaml` from `/opt/ros/humble/share/turtlebot3_gazebo/models/turtlebot3_house/model.sdf`.
  - **What each important part means**: Using `/tmp/map_venv` keeps newer `numpy` isolated from system ROS packages; `trimesh` slices 3D geometry at `z = 0.19 m` and `pycollada` reads COLLADA `<unit meter=...>` metadata (such as the inch-unit `mailbox` mesh).
  - **What you should see**: `Generated /ws/src/turtlebot3_slam_house/map/house.pgm and .../map/house.yaml: 324 x 236, origin [-8.1, -5.9]`.
  - **How to stop it**: Finishes automatically once the files are written (press `Ctrl+C` to cancel `apt-get`/`pip`).

#### Launch Arguments Reference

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

---

### Project Structure & Workspace Layout

```text
turtlebot3_slam_house/
├── .gitignore                              # Ignores build/, install/, log/, __pycache__/, maps/, *.pgm (except !map/house.pgm)
├── CMakeLists.txt                          # Installs teleop_gui and launcher_gui into lib/, plus launch/, rviz/, config/, map/ into share/
├── LICENSE                                 # Apache License 2.0
├── README.md                               # Beginner guide, workflows, reference & study guide
├── package.xml                             # ROS 2 package metadata and runtime dependencies
├── config/
│   ├── mapper_params_online_async.yaml     # SLAM Toolbox online async mapping parameters
│   └── nav2_params.yaml                    # Nav2 parameters for TurtleBot3 Burger (Humble, use_sim_time: true)
├── docker/
│   ├── Dockerfile                          # osrf/ros:humble-desktop + Humble Gazebo/SLAM/Nav2 pkgs + house models
│   └── run.sh                              # X11, /dev/dri, --net=host, ROS_DOMAIN_ID=30 container runner
├── docs/
│   ├── LEARN_SLAM_NAV2.md                  # Hands-on student course (Lessons 0–8)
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
    └── make_map.py                         # Maintainer tool: generates map/house.{pgm,yaml} from turtlebot3_house model.sdf
```

Inside the Docker container (`/ws`) or a native workspace (`~/slam_ws`):

```text
/ws/                                      # Workspace root inside Docker container (~/slam_ws on native Linux)
├── src/                                  # SOURCE SPACE: Mounted host repo lives here
│   └── turtlebot3_slam_house/            # Our ROS 2 package (persists on host)
├── build/                                # BUILD SPACE: CMake/ament intermediate build files
├── install/                              # INSTALL SPACE: lib/turtlebot3_slam_house/ (GUIs) and share/turtlebot3_slam_house/ (launch, rviz, config, map)
└── log/                                  # LOG SPACE: colcon build logs
```

---

### Reference Environment & Packages (ROS 2 Humble)

- **Base Image**: `osrf/ros:humble-desktop` (Ubuntu 22.04 LTS / ROS 2 Humble Hawksbill)
- **`ros-humble-gazebo-ros-pkgs`**: Classic Gazebo 11 ROS 2 integration
- **`ros-humble-turtlebot3-gazebo`**: TurtleBot3 House world, Burger model, and Gazebo plugins
- **`ros-humble-slam-toolbox`**: 2D graph-based SLAM (`online_async_launch.py`)
- **`ros-humble-navigation2` / `ros-humble-nav2-bringup`**: Nav2 stack (`navigation_launch.py`, `bringup_launch.py`, `map_server`, `amcl`)
- **`python3-tk` / `python3-colcon-common-extensions`**: Tkinter GUI support and workspace build tooling

---

### Alternative: Native Ubuntu 22.04 Setup (Untested)

If you already run Ubuntu 22.04 LTS with ROS 2 Humble directly on your computer (not verified in our Docker-only test runs):

1. Clone into a workspace `src/` folder:

   **On your computer (Native Ubuntu 22.04 only):**

   ```bash
   mkdir -p ~/slam_ws/src
   cd ~/slam_ws/src
   git clone -b humble https://github.com/JosiahSK/turtlebot3_slam_house.git
   ```

   - **What it does**: Creates a ROS 2 workspace folder and downloads the `humble` branch into `src/`.
   - **What each important part means**: `-p` creates parent folders cleanly; `-b humble` chooses the Humble branch.
   - **What you should see**: Repo cloned inside `~/slam_ws/src/turtlebot3_slam_house`.
   - **How to stop it**: Finishes automatically.

2. Install system packages and `package.xml` dependencies:

   **On your computer (Native Ubuntu 22.04 only):**

   ```bash
   sudo apt update
   sudo apt install -y python3-tk ros-humble-gazebo-ros-pkgs ros-humble-turtlebot3-gazebo ros-humble-slam-toolbox ros-humble-navigation2 ros-humble-nav2-bringup
   cd ~/slam_ws
   rosdep update
   rosdep install --from-paths src --ignore-src -r -y
   ```

   - **What it does**: Installs Tkinter, Classic Gazebo, TurtleBot3 simulation models, `slam_toolbox`, and Nav2, then checks any remaining ROS dependencies via `rosdep`.
   - **What each important part means**: `rosdep install --from-paths src --ignore-src -r -y` reads `package.xml` and installs missing dependencies automatically.
   - **What you should see**: Apt and `rosdep` completing with `All required rosdeps installed successfully`.
   - **How to stop it**: Finishes automatically (press `Ctrl+C` to abort apt).

3. Build, source, and replace `/ws/src/turtlebot3_slam_house/maps/` in CLI examples with `~/slam_ws/src/turtlebot3_slam_house/maps/`:

   **On your computer (Native Ubuntu 22.04 only):**

   ```bash
   cd ~/slam_ws
   colcon build --symlink-install
   source /opt/ros/humble/setup.bash
   source /usr/share/gazebo/setup.sh
   source ~/slam_ws/install/setup.bash
   export TURTLEBOT3_MODEL=burger
   ```

   - **What it does**: Builds `turtlebot3_slam_house` and loads ROS 2 Humble, Classic Gazebo paths, workspace overlays, and `TURTLEBOT3_MODEL=burger`.
   - **What each important part means**: Sourcing both `/opt/ros/humble/setup.bash` and `~/slam_ws/install/setup.bash` chains the base ROS 2 install with your local build.
   - **What you should see**: `Summary: 1 package finished` with a normal terminal prompt.
   - **How to stop it**: Finishes automatically.

---

### ROS 2 Humble Study Guide & Quiz

#### Core Concepts Connected to This Repo
- **Nodes**: Standalone processes such as `/teleop_gui`, `/slam_toolbox`, `/amcl`, `/map_server`, `/planner_server`, `/controller_server`, and `/bt_navigator`.
- **Topics & QoS**: `/cmd_vel` carries `geometry_msgs/msg/Twist`; `/map`, `/robot_description`, costmaps, and `/local_costmap/published_footprint` use `Transient Local` durability so late-joining RViz2 windows still render latched messages.
- **Launch Architecture**:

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

In `nav_house.launch.py`, `map_server` and `amcl` replace `slam_toolbox` to localize against a static map. In `slam_nav.launch.py`, `slam_toolbox` supplies `/map` and `map -> odom` live while Nav2 navigates within scanned areas. `CMakeLists.txt` installs `scripts/teleop_gui.py` as `teleop_gui` and `scripts/launcher_gui.py` as `launcher_gui` into `lib/turtlebot3_slam_house/`, and installs `launch/`, `rviz/`, `config/`, and `map/` into `share/turtlebot3_slam_house/`.

#### Quick Quiz

1. Why must saved maps in Docker be written under `/ws/src/turtlebot3_slam_house/maps/` instead of `~/maps/`?
2. Why does `scripts/teleop_gui.py` stay silent when idle instead of continuously publishing zero velocities?
3. What happens if you try to run `ros2 lifecycle set /slam_toolbox ...` or `/slam_toolbox/clear_changes` to reset the map in Humble?
4. When using `slam_nav.launch.py`, where should you place **Nav2 Goal** targets?
5. Why do `Map`, `RobotModel`, and Costmap displays in `rviz/nav2_house.rviz` use `Transient Local` durability?

<details>
<summary>Quiz Answer Key</summary>

1. Because `docker/run.sh` launches containers with `--rm`; `/root` inside the container disappears on exit, whereas `/ws/src/turtlebot3_slam_house` is bind-mounted from your host (and `maps/` is gitignored).
2. Continuous zero `/cmd_vel` messages from teleop would override or fight Nav2's `/cmd_vel` velocity commands during autonomous navigation.
3. Humble's `slam_toolbox` is not a lifecycle node and `clear_changes` does not erase the map; stop and restart the launch (or click **SLAM** in `launcher_gui`) to begin a fresh map.
4. Inside the already-mapped area (`/map`), because `slam_toolbox` has not yet scanned walls and obstacles in unknown regions (and targets outside `/map` bounds abort with `worldToMap failed`).
5. So latched messages published before RViz2 starts (or late-joins) are still delivered immediately upon subscription.

</details>

---

## License

This project is licensed under the [Apache License 2.0](LICENSE).
