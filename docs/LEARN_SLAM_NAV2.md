# Learn SLAM and Nav2 with TurtleBot3 Burger

A hands-on course in the Gazebo house, for ROS 2 Humble. Do the lessons in order. Each has a **Do**, a **Look** and a **Why**.

| Lesson | You learn |
| --- | --- |
| 0 | Start the simulator |
| 1 | Nodes and topics |
| 2 | The robot's sensors |
| 3 | Coordinate frames (TF) |
| 4 | SLAM: build a map |
| 5 | Localization (AMCL) |
| 6 | Costmaps |
| 7 | Planning, control and recovery |
| 8 | SLAM and Nav2 together |

Lines starting with `ros2` are typed **inside the container**. Press `Ctrl+C` to stop a command. Stop one launch before you start another.

---

## Lesson 0: Start the simulator

**On your computer** (Docker must already be installed):

```bash
git clone -b humble https://github.com/JosiahSK/turtlebot3_slam_house.git
cd turtlebot3_slam_house
./docker/run.sh
```

`git clone` downloads the project. `run.sh` opens a shell inside a ready-made Humble system. The first run takes a while because it builds that system.

**Inside the container:**

```bash
colcon build --symlink-install
source install/setup.bash
```

`colcon build` installs the project into the workspace. `source` tells this terminal where to find it.

**Second terminal:** several lessons need one. On your computer, run `./docker/run.sh` again from the project folder.

---

## Lesson 1: Nodes and topics

A **node** is one running program. A **topic** is a named channel that nodes use to send messages.

**Do** (terminal 1):

```bash
ros2 launch turtlebot3_slam_house slam_house.launch.py
```

**Do** (terminal 2):

```bash
ros2 node list
ros2 topic list
ros2 topic info /scan
```

**Look:** you should find `/slam_toolbox` and `/teleop_gui` among the nodes. `/scan` has one publisher (the laser) and at least one subscriber. If something is missing, run the command again; it can take a few seconds to be discovered.

**Why:** no node calls another directly. The laser publishes, and anything interested listens. This is why you can swap one part without rewriting the others.

---

## Lesson 2: The robot's sensors

The Burger has two drive wheels and a 360 degree laser scanner (LiDAR).

**Do:**

```bash
ros2 topic echo /scan --once
ros2 topic hz /scan
ros2 topic echo /odom --once
```

**Look**

- `/scan` holds a list, `ranges`: the distance to the nearest object in each direction. `inf` means nothing was in range (3.5 m).
- `hz` shows how often scans arrive, about 5 per second.
- `/odom` is the robot's position worked out from its own motion.

**Why:** the laser says what is around the robot. Odometry says how the robot has moved. SLAM and Nav2 combine the two.

On a real robot, odometry drifts because wheels slip. **In this simulation `/odom` is the true position**, so you can use it to check how accurate SLAM and localization are.

---

## Lesson 3: Coordinate frames (TF)

A position only means something in a **frame**. TF keeps track of how frames relate:

```text
map  ->  odom  ->  base_footprint  ->  base_link  ->  base_scan
```

- `map`: fixed to the house
- `odom`: where odometry started counting
- `base_footprint`: the robot, on the floor
- `base_scan`: the laser

**Do:**

```bash
ros2 run tf2_ros tf2_echo map base_footprint
ros2 run tf2_ros tf2_echo base_link base_scan
```

**Look:** the first changes as you drive. The second never changes, because the laser is bolted on. A "frame does not exist" message in the first second is normal.

**Why:** SLAM (or AMCL) publishes `map -> odom`. It is the correction that removes odometry drift.

---

## Lesson 4: SLAM, building a map

**SLAM** means Simultaneous Localization and Mapping: draw the map while working out where you are on it. This project uses `slam_toolbox`.

**Do:** drive with the teleop window (hold the buttons or arrow keys). Go slowly, visit each room, then return to where you started.

**Look** in RViz:

| Colour | Meaning |
| --- | --- |
| White | Free space |
| Black | Wall or object |
| Grey-green | Not seen yet |

**Why: how it works**

1. **Scan matching:** each new scan is slid and turned until it fits what was seen before. That gives a better position than odometry alone.
2. **Pose graph:** positions are saved as points joined by measurements.
3. **Loop closure:** when you return to a known place, the graph is adjusted so the whole map agrees.
4. **Occupancy grid:** the scans are drawn into 5 cm squares.

**Save your map** (terminal 2):

```bash
mkdir -p /ws/src/turtlebot3_slam_house/maps
ros2 run nav2_map_server map_saver_cli -f /ws/src/turtlebot3_slam_house/maps/my_house_map --ros-args -p use_sim_time:=true
```

You get a picture (`.pgm`) and a settings file (`.yaml`). `use_sim_time` makes the program use the simulator's clock.

**Experiment:** in `config/mapper_params_online_async.yaml`, set `resolution` to `0.10`, restart, and compare the maps. Then set `do_loop_closing` to `false` and drive a long loop. Restore both afterwards.

---

## Lesson 5: Localization with AMCL

Now the map already exists. The only question is: **where am I on it?**

**Do:** stop SLAM, then:

```bash
ros2 launch turtlebot3_slam_house nav_house.launch.py
```

This uses the reference map in `map/`. The robot starts just outside the front door, which this map shows as unknown (grey). To use your own, add `map:=/ws/src/turtlebot3_slam_house/maps/my_house_map.yaml`.

**Look:** the laser points should lie on the black walls. If they do, the robot knows where it is.

**Why:** AMCL keeps between 500 and 2000 guesses of the robot's position, called **particles**. Guesses that match the laser survive; poor ones are dropped. It updates after the robot moves 0.25 m or turns 0.2 radians.

**Experiment:** click **2D Pose Estimate** in RViz and set a deliberately wrong position. Watch the laser points stop matching the walls. Then set it correctly.

---

## Lesson 6: Costmaps

A map says where walls are. A **costmap** says how risky each square is to drive on.

| | Global costmap | Local costmap |
| --- | --- | --- |
| Covers | The whole map | 3 m by 3 m around the robot |
| Used for | Choosing the route | Steering right now |
| Layers | saved map, obstacles, inflation | obstacles, inflation |

**Inflation** adds a cost halo around obstacles so the robot keeps its distance. Here `robot_radius` is 0.11 m and `inflation_radius` is 0.3 m.

**Do:**

```bash
ros2 param get /global_costmap/global_costmap inflation_layer.inflation_radius
ros2 param set /global_costmap/global_costmap inflation_layer.inflation_radius 0.6
```

**Look:** the coloured halo grows, and narrow doorways become more expensive. Set it back to `0.3`.

---

## Lesson 7: Planning, control and recovery

**Do:** click **Nav2 Goal**, then click and drag on a free spot.

Or from a terminal:

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 1.1, y: 0.4}, orientation: {w: 1.0}}}}" --feedback
```

An **action** is a request that takes time: it sends progress and then a result.

**Why: who does what**

| Node | Job |
| --- | --- |
| `bt_navigator` | The manager. Follows a **behaviour tree** that decides what happens next |
| `planner_server` | Finds a route on the global costmap (NavFn, Dijkstra's method) |
| `smoother_server` | Can smooth a route |
| `controller_server` | Follows the route (DWB: tries many speeds and picks the best scoring one) |
| `behavior_server` | Recovery moves: spin, back up, wait |
| `velocity_smoother` | Stops sudden changes in speed |

The robot stops within 0.25 m of the goal. That is the allowed **goal tolerance**, not an error.

```bash
ros2 lifecycle get /controller_server
```

Nav2 nodes are **lifecycle** nodes. They only work once they are `active`, so wait for that before sending a goal.

**Experiment:** while the robot drives, add a box in Gazebo in its path. Watch the route change. Then compare:

```bash
ros2 param set /controller_server FollowPath.max_vel_x 0.1
```

The robot should drive more slowly. Set it back to `0.22` afterwards.

---

## Lesson 8: SLAM and Nav2 together

**Do:**

```bash
ros2 launch turtlebot3_slam_house slam_nav.launch.py use_teleop:=true
```

**Look:** set goals only inside the area already mapped. The map grows as the robot moves.

**Why:** `slam_toolbox` replaces both the map server and AMCL.

| Launch file | Map comes from | Position comes from |
| --- | --- | --- |
| `slam_house` | SLAM (being built) | SLAM |
| `nav_house` | A saved file | AMCL |
| `slam_nav` | SLAM (being built) | SLAM |

You can switch modes with buttons: `ros2 run turtlebot3_slam_house launcher_gui`.

---

## If something goes wrong

| Problem | Try |
| --- | --- |
| `Package not found` | `source install/setup.bash` |
| Goal is rejected | Wait until Nav2 is active |
| Goal aborts in `slam_nav` | The goal is outside the map. Choose a nearer one |
| Laser does not match the walls | Use **2D Pose Estimate** |
| Map looks doubled or tilted | Restart SLAM and drive more slowly |
| Strange behaviour after switching | Close every launch and container, then start again |

## Check yourself

1. What is the difference between mapping and localization?
2. Which node publishes `map -> odom` in `nav_house`, and in `slam_nav`?
3. Why are there two costmaps?
4. What does loop closure fix?
5. Why does the robot stop short of the exact goal?

<details><summary>Answers</summary>

1. Mapping builds the map. Localization finds your position on an existing map.
2. `amcl`, and `slam_toolbox`.
3. One plans the whole route; the other reacts to what is close by.
4. Position error that built up while driving around a loop.
5. It is within the 0.25 m goal tolerance.

</details>
