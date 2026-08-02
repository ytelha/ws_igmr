# ws_igmr — AprilTag-Guided Welding with a UR Arm

ROS 2 **Jazzy Jalisco** workspace for the IGMR (RWTH Aachen) ROS 2 training
course project: teach a welding path point-by-point by holding an AprilTag
over a plate, then plan and execute that path on a Universal Robots arm with
MoveIt 2.

> **Status.** The project as handed in did not run. The action interface and
> the code that used it described two different messages, the motion server
> segfaulted on exit, the teaching node was a stub that exited before its goal
> was ever transmitted, and the combined launch file used ROS 1 substitution
> syntax. All of that is fixed. Every change, with the reason it was needed,
> is in **[FIXES.md](docs/FIXES.md)**.
>
> Run `python3 tools/check_workspace.py` before you build. It needs nothing but
> a Python interpreter and it currently passes — see
> [Check it before you build it](#check-it-before-you-build-it) for what that
> does and does not prove.

---

## Table of contents

- [What the system does](#what-the-system-does)
- [Architecture](#architecture)
- [Packages](#packages)
- [Prerequisites](#prerequisites)
- [Check it before you build it](#check-it-before-you-build-it)
- [Build](#build)
- [Run it](#run-it)
- [The teaching workflow](#the-teaching-workflow)
- [Verify before you trust it](#verify-before-you-trust-it)
- [Parameter reference](#parameter-reference)
- [Troubleshooting](#troubleshooting)
- [Safety](#safety)

---

## What the system does

1. A webcam watches the work plate. `apriltag_ros` finds an AprilTag in the
   image and publishes its pose as a tf frame.
2. You hold the tag at a point on the weld seam and call a service. The
   **teaching node** looks the tag up in the robot's base frame, throws away
   the tag's *orientation*, keeps its *position*, adds a safety standoff, and
   validates that the arm can actually reach it.
3. Repeat for every point of the seam.
4. Call `execute`. The whole path travels to the **welding path action server**
   as one goal. The server plans each segment as a straight Cartesian line
   (Pilz `LIN`), checks the plan, and only then executes it — streaming
   progress feedback and honouring a cancel request mid-motion.

The interesting engineering is in three places: the tf chain that turns a
camera detection into a robot goal, the planning scene that stops MoveIt from
driving the nozzle through the table, and the action contract that lets the
perception half and the motion half of the team work in parallel.

## Architecture

```
   ┌──────────┐  /image_raw    ┌───────────────┐  tf: camera_holder → marker_pose
   │ usb_cam  │───────────────►│ apriltag_ros  │──────────────┐
   └──────────┘  /camera_info  └───────────────┘              │
        ▲                                                     ▼
  cam_calibration.yaml                             ┌────────────────────────┐
  (intrinsics)                                     │     teaching_node      │  Task 6
                                                   │  ~/capture ~/undo      │
   ┌────────────────────┐                          │  ~/list ~/clear        │
   │   scene_setup      │  collision objects       │  ~/execute ~/home      │
   │  plate + nozzle    │───────────┐              │                        │
   └────────────────────┘           │              │  tf lookup → validate  │
                                    ▼              └───────────┬────────────┘
                       ┌──────────────────────────┐            │
                       │  MoveIt 2                │            │ action:
                       │  move_group + MoveItPy   │◄───────────┤ /welding_path
                       │  plan · IK · collisions  │  plan &    │
                       └────────────┬─────────────┘  execute   ▼
                                    │              ┌────────────────────────┐
                                    │              │  welding_path_server   │  Task 5
                                    │              └────────────────────────┘
                                    ▼ JointTrajectory
                       ┌──────────────────────────┐
                       │ ur_robot_driver → arm    │   (or mock hardware, sim:=true)
                       └──────────────────────────┘
```

### The tf chain

```
world ─── base_link ─┬─ shoulder_link ─ … ─ tool0 ─── nozzle_tip   (static, visualisation only)
                     │
                     └─ camera_holder ─── marker_pose              (from apriltag_ros)
```

`base_link → camera_holder` is the camera mounting transform, published as a
static transform from `track_apriltag.launch.xml` and overridable with launch
arguments. Everything else tf composes for you: one
`lookup_transform("base_link", "marker_pose")` and there is no matrix algebra
left to write.

**`nozzle_tip` is a tf frame, not a robot link.** MoveIt can only plan for
links in the URDF, so goals are commanded for `tool0` and the teaching node
subtracts the nozzle length itself. The frame exists so you can *see* and
`tf2_echo` the tip.

## Packages

| Package | Type | What it is |
|---|---|---|
| **`welding_robot_msgs`** | `ament_cmake` | The interface contract: `WeldingPath.action` and `TrajectoryType.msg`. Agree this first and the two halves of the team can work in parallel. |
| **`welding_common`** | `ament_python` | Shared, node-free library: the MoveIt configuration dictionary, quaternion helpers, and an STL loader. New — see [FIXES.md](docs/FIXES.md), item F35. |
| **`robot_launcher`** | `ament_cmake` | `launch_robot.launch.xml` (Task 1: driver + MoveIt) and `welding.launch.xml` (Task 7: the whole system, one command). |
| **`camera_bringup`** | `ament_cmake` | `webcam.launch.xml` (Task 2) and `track_apriltag.launch.xml` (Task 3), plus the camera calibration and the mounting transform. |
| **`robot_environment`** | `ament_python` | `scene_setup` node (Task 4): the ground plate as a world collision object, the welding nozzle attached to the flange. |
| **`ur_mover`** | `ament_python` | `welding_path_server` (Task 5) and `teaching_node` (Task 6). |
| **`tf2_basics`** | `ament_python` | Course tf2 worked examples. Not part of the running system. |

Each package has its own `README.md` with the details.

Outside `src/`:

| Path | What it is |
|---|---|
| `tools/check_workspace.py` | Static consistency checker, no ROS required — see [below](#check-it-before-you-build-it) |
| `tools/test_check_workspace.py` | Self-test: reintroduces each original bug and asserts the checker catches it |
| `docs/FIXES.md` | Every defect found and fixed, with the reason it was needed |
| `docs/course/` | The IGMR ROS 2 course notes this project was built for — see below |

The original `_doc/log.txt` and `_doc/test.log` run logs are the evidence behind
[FIXES.md](docs/FIXES.md) F06 (`[ros2run]: Segmentation fault`). They are build
artefacts rather than source, so they are kept outside the repository in
`_archive/ROS/` rather than committed.

### Course documentation

The workspace is the group project for the IGMR ROS 2 (Jazzy) course at RWTH
Aachen. The written course material lives in `docs/course/`:

| Document | What's in it |
|---|---|
| [`00_Course_Map_and_Resource_Index.md`](docs/course/00_Course_Map_and_Resource_Index.md) | What is in the course archive, lecture by lecture, and — importantly — what is *not* |
| [`ROS2_Course_Study_Guide.md`](docs/course/ROS2_Course_Study_Guide.md) | The concepts, in the order the course introduces them |
| [`ROS2_Exercise_Solutions.md`](docs/course/ROS2_Exercise_Solutions.md) | Complete runnable solutions for every exercise |
| [`ROS2_Errata_and_Reference.md`](docs/course/ROS2_Errata_and_Reference.md) | Corrections where the slides and exercise sheets disagree |
| [`ROS2_Welding_Project_Guide.md`](docs/course/ROS2_Welding_Project_Guide.md) | The project brief (Tasks 0–7) that this workspace implements |

The original course archive (slides, PDFs, the reference video — ~190 MB) is not
in the repository; it is kept in `_archive/ROS/course-material/`.

## Prerequisites

Ubuntu 24.04 with ROS 2 Jazzy installed.

```bash
sudo apt update && sudo apt install -y \
  ros-jazzy-ur-robot-driver \
  ros-jazzy-ur-moveit-config \
  ros-jazzy-moveit \
  ros-jazzy-moveit-py \
  ros-jazzy-pilz-industrial-motion-planner \
  ros-jazzy-apriltag-ros \
  ros-jazzy-usb-cam \
  ros-jazzy-tf-transformations \
  python3-colcon-common-extensions
```

`pilz-industrial-motion-planner` is **not optional**. It provides the
`LIN` and `CIRC` primitives; without it every welding segment fails to plan
and the only thing that works is `PTP`.

`ros-jazzy-image-proc` is optional — only needed with `rectify:=true`.

Once the sources are in place, let `rosdep` do the rest. This is exactly why
the `package.xml` files were made honest:

```bash
cd ~/ws_igmr
rosdep install --from-paths src --ignore-src -r -y
```

## Check it before you build it

```bash
python3 tools/check_workspace.py          # ~1 second, no ROS required
python3 tools/check_workspace.py -v       # show every check that passed
python3 tools/test_check_workspace.py     # prove the checker still works
```

A `colcon build` on a machine with the full UR/MoveIt stack is the real test,
but most of the bugs this project actually had were *consistency* bugs, and
consistency is checkable without a robot: an entry point that names a function
that does not exist, a launch file that passes an argument nobody declares, an
`.action` field the code reads under a different name. Those cost hours to find
on the lab machine and one second to find here.

The checker reads the workspace and reports:

| | Check |
|---|---|
| C01–C02 | Python compiles; XML is well-formed |
| C03–C04 | No ROS 1 `$(arg ...)`; every `$(var X)` is declared |
| C05–C06 | Every include resolves to a file that exists **and is installed**; every argument passed into an include is one the target declares |
| C07–C08 | Every `<node exec=...>` and every `console_scripts` entry point resolves to a real `module:function` |
| C09 | Every `launch/`, `config/`, `meshes/` directory is actually installed into `share/` |
| C10 | Every `<param>` set on a node is one that node calls `declare_parameter` for |
| C11 | Every field read off a goal/result/feedback exists in `WeldingPath.action` |
| C12–C13 | Manifests are complete; every imported ROS package is declared |
| C14 | `usb_cam` defaults match the calibration YAML |
| C15 | No stale `install/` shadowing a changed interface |

`tools/test_check_workspace.py` is the part that makes the green tick worth
something: each test copies the workspace, **reintroduces one of the original
bugs**, and asserts the checker catches it. A checker that cannot fail is not
evidence of anything.

**What this does not prove.** It is static analysis. It cannot tell you whether
MoveIt will find a plan, whether the Pilz pipeline is installed, whether the
camera transform is measured correctly, or whether the arm goes where you
meant. Work down the [verification checklist](#verify-before-you-trust-it) for
that.

## Build

```bash
source /opt/ros/jazzy/setup.bash
cd ~/ws_igmr
colcon build --symlink-install
source install/setup.bash
```

`--symlink-install` means edits to Python files take effect without
rebuilding. Interfaces (`welding_robot_msgs`) still need a rebuild when
changed.

`build/`, `install/` and `log/` are **not** in version control (see
`.gitignore`), and the stale ones from the original build have been deleted.
That matters more than it sounds: `install/` holds the *generated* copy of
`welding_robot_msgs`, so sourcing an old one after the `.action` has changed
makes Python import the old message definition. The fields the nodes read then
do not exist, every goal dies with `AttributeError`, and nothing about the
symptom points at a stale build directory. Check C15 fails if this ever
happens again.

If you are rebuilding after pulling changes to an interface, start clean:

```bash
rm -rf build install log
colcon build --symlink-install
```

Set a domain id so you cannot command another group's robot:

```bash
echo 'export ROS_DOMAIN_ID=17' >> ~/.bashrc   # pick your own number
```

## Run it

### Everything, one command

```bash
# simulation — nothing physical moves
ros2 launch robot_launcher welding.launch.xml

# real robot, a different tag, a larger standoff
ros2 launch robot_launcher welding.launch.xml sim:=false tag_id:=2 z_offset:=0.08

# every available argument, without starting anything
ros2 launch -s robot_launcher welding.launch.xml
```

### Piece by piece, while debugging

```bash
ros2 launch robot_launcher launch_robot.launch.xml          # Task 1: arm + MoveIt
ros2 launch camera_bringup webcam.launch.xml                # Task 2: camera
ros2 launch camera_bringup track_apriltag.launch.xml        # Task 3: + detection
ros2 launch robot_environment scene_setup.launch.xml        # Task 4: planning scene
ros2 run   ur_mover welding_path_server                     # Task 5: motion server
ros2 run   ur_mover teaching_node                           # Task 6: teaching
```

## The teaching workflow

From a second terminal, with the stack running:

```bash
# hold the tag at a seam point, then:
ros2 service call /teaching_node/capture std_srvs/srv/Trigger

# ... repeat for every point ...

ros2 service call /teaching_node/list    std_srvs/srv/Trigger   # review the path
ros2 service call /teaching_node/undo    std_srvs/srv/Trigger   # drop the last point
ros2 service call /teaching_node/execute std_srvs/srv/Trigger   # weld it
ros2 service call /teaching_node/home    std_srvs/srv/Trigger   # back to the home state
ros2 service call /teaching_node/clear   std_srvs/srv/Trigger   # start over
```

Services rather than keyboard input because they compose with everything else,
work over the network, need no TTY, and demo well. Pass `use_keyboard:=true`
if you would rather press Enter in the node's own terminal.

**A capture can be refused, and that is the feature.** The node rejects a
point and says why when the tag is not visible, when the newest detection is
stale, when the tip would end up below the plate, when the point is outside
the arm's reach, or when MoveIt cannot find an IK solution. It never stores a
default or stale pose.

You can also drive the action server directly, without the teaching node:

```bash
ros2 action list
ros2 action info /welding_path -t
ros2 action send_goal /welding_path welding_robot_msgs/action/WeldingPath \
  "{waypoints: [{header: {frame_id: 'base_link'},
                 pose: {position: {x: 0.4, y: 0.1, z: 0.3},
                        orientation: {x: 1.0, y: 0.0, z: 0.0, w: 0.0}}}],
    velocity_scaling: 0.1}" --feedback
```

## Verify before you trust it

Do these in order. Each one catches a class of failure that is much more
expensive to find later.

| # | Check | Command | What you should see |
|---|---|---|---|
| 0 | Workspace is self-consistent | `python3 tools/check_workspace.py` | `0 failure(s)` |
| 1 | Nodes are up | `ros2 node list` | `welding_path_server`, `teaching_node`, `scene_setup`, `apriltag_node`, `usb_cam`, `move_group` |
| 2 | Camera is streaming | `ros2 topic hz /image_raw` | ~30 Hz |
| 3 | **Calibration loaded, no warning** | `ros2 topic echo /camera_info --once` | non-zero `k`, and `width`/`height` equal to the values in `cam_calibration.yaml` (640×480). A `camera_info` full of zeros, or a resolution that does not match the YAML, means `usb_cam` rejected the file |
| 4 | Tag is detected | `ros2 topic echo /detections` | your tag id |
| 5 | Frame tree is connected | `ros2 run tf2_tools view_frames` | one tree, `base_link` to `marker_pose` connected |
| 6 | **Poses are metrically right** | `ros2 run tf2_ros tf2_echo base_link marker_pose` | move the tag 10 cm, the translation moves 10 cm |
| 7 | Planning scene is populated | RViz → MotionPlanning → Scene Geometry | plate and nozzle visible |
| 8 | **Collisions are real** | plan a motion into the plate in RViz | MoveIt **refuses** to plan |
| 9 | Action is advertised | `ros2 action info /welding_path -t` | one server, `welding_robot_msgs/action/WeldingPath` |
| 10 | Cancel actually stops the arm | send a long goal, then `Ctrl-C` the `send_goal` | the arm stops within a fraction of a second |

Step 6 and step 8 are the two that people skip and then lose a day to.

## Parameter reference

Top-level arguments of `welding.launch.xml`:

| Argument | Default | Meaning |
|---|---|---|
| `sim` | `true` | `true` = mock hardware. **`false` moves the real arm.** |
| `launch_rviz` | `true` | Start RViz with the MotionPlanning display |
| `ur_type` | `ur7e` | UR model, expands the SRDF xacro |
| `robot_ip` | `192.168.56.101` | Controller address, ignored when `sim:=true` |
| `video_device` | `/dev/video0` | V4L2 node; find yours with `v4l2-ctl --list-devices` |
| `tag_id` | `0` | AprilTag id to track |
| `tag_size` | `0.025` | Black square edge length **in metres** |
| `tag_family` | `Standard41h12` | Must match the printed tag |
| `tag_frame` | `marker_pose` | tf frame name for the tag |
| `rectify` | `false` | Insert `image_proc` between camera and detector |
| `tool_link` | `tool0` | Link the Cartesian goals apply to; must exist in the URDF |
| `nozzle_length` | `0.10` | `tool0` to nozzle tip, metres |
| `z_offset` | `0.05` | Standoff of the nozzle **tip** above the taught plane |
| `velocity_scaling` | `0.2` | Joint velocity scaling |
| `acceleration_scaling` | `0.2` | Joint acceleration scaling |
| `segment_type` | `linear` | `linear` or `ptp` for the weld segments |
| `allow_ompl_fallback` | `false` | Retry a failed `LIN` with OMPL — the path will **not** be straight |
| `use_keyboard` | `false` | Also offer an `input()` prompt in the node's terminal |

Per-node parameters are documented in each package's README.

## Troubleshooting

Work down this list; it is ordered by how often each one is the answer.

**Before anything else, run `python3 tools/check_workspace.py`.** It takes a
second and rules out the entire class of "the files disagree with each other"
problems, which is what most of the entries below used to be.

**`ros2 launch` says "package not found"** — you did not source the workspace,
or the package failed to build. `source install/setup.bash`, then
`colcon build --packages-select <pkg>` and read the error.

**A goal dies with `AttributeError` on a field that is clearly in the
`.action`** — you are running against a stale `install/`. `rm -rf build install
log && colcon build --symlink-install`. Check C15 catches this.

**`usb_cam` warns about the calibration** — the `camera_name` or the resolution
in `webcam.launch.xml` does not match `config/cam_calibration.yaml`. All three
must agree; the brief is explicit that this warning must not be there, because
`usb_cam` then publishes plausible-looking garbage intrinsics and every pose
downstream is wrong. Check C14.

**Every plan fails immediately, nothing moves** — check
`ros2 topic hz /joint_states`. MoveItPy waits 10 s for the first joint state
and then gives up; a node that started fine but plans nothing is almost always
this. Also check that the ground plate is not swallowing the robot base:
`scene_setup` warns if its top surface ends up above z = 0.

**`LIN` plans fail but `PTP` works** — either
`ros-jazzy-pilz-industrial-motion-planner` is not installed, or the straight
line really is unreachable (it passes through a singularity or a collision
object). Try `segment_type:=ptp` to confirm which.

**The teaching node says "no marker visible"** — `ros2 topic echo /detections`.
No detections means the tag family or size is wrong, or the lighting is poor.
Detections but no tf means `tag.frames` did not take effect; check
`ros2 param get /apriltag_node tag.frames`.

**Captured points are consistently wrong by a scale factor** — `tag_size` is
wrong. It is the edge of the black square, in metres, and it multiplies every
distance estimate.

**Captured points drift as the tag moves across the image** — the camera is
uncalibrated or you are feeding the raw image to the detector. Check
`/camera_info`, then try `rectify:=true`.

**Two RViz windows, or the camera says "device busy"** — you launched a file
that includes `webcam.launch.xml` *and* launched the camera separately.
`track_apriltag.launch.xml` already starts the camera.

**The process dies with `[ros2run]: Segmentation fault`** — that was the
original teardown bug and is fixed. If it comes back, something is destroying
a node after `rclpy.shutdown()`, or MoveItPy is outliving the rclpy context.
See [FIXES.md](docs/FIXES.md), item F06.

**General debugging order**, which answers about ninety per cent of problems:

```bash
ros2 node list          # is it even running?
ros2 topic list         # is the topic there?
ros2 topic echo <t>     # is data flowing?
ros2 topic info -v <t>  # do the QoS profiles match?
ros2 run tf2_tools view_frames   # is the frame tree connected?
rqt_graph               # is it wired the way you think?
```

## Safety

1. **Emergency stop within reach at all times.** Know where it is before you
   launch anything.
2. **`sim:=true` is not optional while you are learning.** Check the argument
   every single time before pressing Enter.
3. **Clear the workspace, and run `scene_setup` first.** MoveIt only avoids
   what it knows about. Until Task 4 has run, collision avoidance in this cell
   is largely fictional.
4. **Inspect the plan in RViz before executing.** Plan and Execute are two
   buttons for a reason. The action server does the software equivalent — it
   validates every plan before executing it — but a valid plan can still be
   the wrong plan.
5. **Keep velocity and acceleration scaling at 0.2** for first motions on real
   hardware. A correct plan executed at 100 % is still a fast heavy arm
   swinging near people.

---

*ROS 2 Jazzy Jalisco · IGMR, RWTH Aachen University*
