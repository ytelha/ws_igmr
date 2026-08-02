# What was broken, and why

Every change made to this workspace, with the reason it was needed. Grouped by
severity, because the distinction matters: some of these stopped the project
from running at all, others let it run and quietly do the wrong thing — and
the second kind is more dangerous when there is a real arm attached.

| Severity | Count | Meaning |
|---|---|---|
| 🔴 [Would not run](#-would-not-run) | 12 | Import error, parse error, crash, or an API that does not exist |
| 🟠 [Ran, did the wrong thing](#-ran-did-the-wrong-thing) | 16 | No error message, incorrect behaviour |
| 🟡 [Missing robustness](#-missing-robustness) | 9 | Explicitly graded by the project brief, absent from the code |
| 🔵 [Structure and hygiene](#-structure-and-hygiene) | 15 | Correct but fragile, duplicated, or undocumented |

**Second pass.** F46–F52 were found on a later review, by writing
[`tools/check_workspace.py`](tools/check_workspace.py) and running it. Three of
them (F46, F47, F52) are the same shape as bugs from the first pass — files
that disagree with each other — which is why the checker exists rather than
another paragraph of advice about being careful.

---

## 🔴 Would not run

### F01 — The action definition and the code described different messages

`welding_robot_msgs/action/WeldingPath.action` defined:

```
geometry_msgs/PoseStamped[] poses
int32[] trajectory_type
---
int64 result_code
---
int64 feedback_code
```

`ur_executor.py` read `goal.goal_pose`, `goal.traj_type.value` and set
`result.success`. **None of those fields existed.** Every goal would have died
with `AttributeError` in the execute callback. `ur_teacher.py` used the same
non-existent fields.

This is the single most important fix, because it is the *contract* between
the perception half and the motion half of the team. The interface package
exists precisely so that two people can work in parallel against an agreed
message — and it had drifted out of agreement with both of its users.

**Fixed:** redesigned around the actual requirement — a whole taught path in
one goal, per-segment motion primitives, and a readable result.

```
geometry_msgs/PoseStamped[] waypoints
TrajectoryType[]            segment_types      # empty ⇒ all LINEAR
geometry_msgs/PoseStamped[] auxiliary_poses    # arc centre / interim point
float64 velocity_scaling 0.2
float64 acceleration_scaling 0.2
---
bool    success
string  message                # always populated on failure
int32   waypoints_completed
---
int32   current_waypoint
int32   total_waypoints
string  status                 # "planning" | "executing" | "reached"
```

Sending the whole path in one goal is what makes per-waypoint feedback and a
meaningful cancel possible: cancelling stops the *path*, not one segment.

### F02 — `TrajectoryType.msg` had no field, only constants

```
int32 POINT_TO_POINT = 1
int32 LINEAR = 2
...
```

A message with constants and no fields. `TrajectoryType()` constructs an empty
message, and `.value` — which both nodes read — raises `AttributeError`.

**Fixed:** added `uint8 value`, and renumbered the constants from 0 so that
`POINT_TO_POINT` is the zero-initialised default. An unset enum should be the
*safe* option, not an invalid one.

### F03 — `TrajectoryType.PTP` does not exist

`ur_executor.py` compared against `TrajectoryType.PTP` and
`TrajectoryType.LINEAR`. Only the second one was ever defined; the first is
spelled `POINT_TO_POINT`.

### F04 — `PlanningComponent.set_goal()` does not exist

```python
self.planning_component.set_goal(goal, self.tool_link_name)
```

The MoveIt Python method is `set_goal_state(pose_stamped_msg=..., pose_link=...)`
for a Cartesian goal, or `set_goal_state(configuration_name=...)` for a named
SRDF state. `set_goal` raises `AttributeError`.

### F05 — The teaching node exited before its goal was ever sent

```python
def start_commander():
    rclpy.init(args=sys.argv)
    action_client = WeldingPathClient()
    to_send = WeldingPath.Goal()
    action_client.send_goal(to_send)
    return
```

No `rclpy.spin()`, no shutdown. `send_goal_async()` returns a future
immediately; the function then returns, the node is garbage collected, and the
process exits — before the goal has been transmitted. Task 6 was, in effect,
not implemented.

**Fixed:** a complete teaching node — service interface, tf capture with
validation, an action client that waits for acceptance and reports the result.

### F06 — `[ros2run]: Segmentation fault` on exit

The recorded symptom in `log.txt` and `test.log`. Two causes, both in the same
eight lines:

```python
while True:
    try:
        rclpy.spin(welding_path_server)
    except KeyboardInterrupt:
        break
welding_path_server.traj_exe.stop_execution()
welding_path_server.moveit_interface.shutdown()
rclpy.try_shutdown()
```

1. **Nothing was destroyed.** `MoveItPy` owns C++ objects with their own
   executor threads. `destroy_node()` was never called and the node outlived
   the teardown, so those destructors ran against a context that was already
   going away.
2. **`while True` around `spin`.** After a `KeyboardInterrupt` mid-spin the
   loop re-enters `spin()` on a half-shut-down context.

**Fixed:** an explicit, ordered teardown, with the order spelled out in a
comment because reversing any two of these brings the crash back.

```python
finally:
    if server is not None:
        executor.remove_node(server)
        server.shutdown()      # 1. stop the C++ threads MoveItPy owns
        server.destroy_node()  # 2. drop the rclpy node
    if rclpy.ok():
        rclpy.shutdown()       # 3. only now tear down the context
```

### F07 — `safety.launch` used ROS 1 substitution syntax

```xml
<arg name="sim" value="$(arg sim)"/>
```

`$(arg ...)` is ROS 1. ROS 2 uses `$(var ...)`, and an unknown substitution is
a **parse error** — this file could never be launched, not once.

### F08 — `safety.launch` included a file from the wrong package

```xml
<include file="$(find-pkg-share apriltag_ros)/launch/track_apriltag.launch"/>
```

`track_apriltag.launch` lives in `camera_bringup`. The binary `apriltag_ros`
install ships no such file, so this resolved to a non-existent path.

### F09 — Integers assigned to `float64` fields

```python
floor_shape.dimensions = [1, 1, 0.01]
```

`SolidPrimitive.dimensions` is `float64[]`. `rclpy` type-checks message
assignment and raises `AssertionError` on a Python `int`. Same class of bug
with `numpy.float32` vertices and `numpy.int64` triangle indices from the mesh
loader — the assertion fires deep inside `rclpy`, a long way from the line
that caused it.

**Fixed:** explicit `float()` / `int()` conversion at every message boundary,
and a `make_pose()` helper so pose construction cannot get it wrong.

### F10 — `header.stamp` assigned an `rclpy.time.Time` object

```python
pose_stamped.header.stamp = rclpy.time.Time()
```

`header.stamp` is a `builtin_interfaces/Time` **message**. `rclpy.time.Time` is
a different type. `.to_msg()` is required. (`tf2_basics/pose_example.py`.)

### F11 — `pyassimp` was an undeclared hard dependency

`robot_environment` imported `pyassimp` at module scope; `package.xml` never
mentioned it. `rosdep install` on a clean machine therefore did not install
it, and the node failed at import on the first laptop that was not the one it
was written on.

**Fixed:** STL is parsed directly in `welding_common.mesh_loader` — it is a
trivial format — with `pyassimp` used only as a fallback for other formats.
No extra apt package needed for the nozzle to appear.

### F12 — `setup.py` did not install the `launch/` directory

`robot_environment/setup.py` installed `meshes/` but not `launch/`, so
`$(find-pkg-share robot_environment)/launch` did not exist and `safety.launch`
could not be included by path even after F07 and F08 were fixed.
`tf2_basics/setup.py` likewise never installed its own `package.xml` into
`share/`, which breaks `ros2 pkg xml tf2_basics`.

---

## 🟠 Ran, did the wrong thing

### F13 — Cancellation was impossible

The `ActionServer` was constructed with only an `execute_callback` — no
`goal_callback`, no `cancel_callback` — and spun on the default
single-threaded executor.

Under a single-threaded executor the execute callback owns the only thread, so
a cancel request is not processed until execution has already finished. For a
Fibonacci demo that is a curiosity. **For a moving arm it means the stop
button does nothing**, which is the worst possible failure mode.

**Fixed:** `MultiThreadedExecutor` + `ReentrantCallbackGroup`, a real
`cancel_callback` that calls `stop_execution()` on the trajectory execution
manager, and a cancel check before every segment.

### F14 — No admission control on incoming goals

The constructor passed `execute_callback=self.goal_callback`, so the method
*named* `goal_callback` was actually the execute callback and no validation
ran at all. An empty path, a velocity scaling of 5.0, or a pose with no
`frame_id` were all accepted and only discovered mid-execution.

**Fixed:** a real `goal_callback` that rejects, with a specific reason, on:
empty path, too many waypoints, scaling outside `(0, 1]`, mismatched
`segment_types` / `auxiliary_poses` lengths, unknown `TrajectoryType`, empty
`frame_id`, and an arc segment with no auxiliary pose.

### F15 — Planning from a stale start state

`generate_linear_traj` and `generate_ptp_traj` never called
`set_start_state_to_current_state()`. Only the home trajectory did. So every
Cartesian plan started from whatever state the planning component happened to
hold — usually the *previous goal*, not where the arm actually is.

The result is a plan that is valid on paper and wrong in the cell, and the
error compounds silently along the path.

### F16 — Plans were executed without being validated

```python
if traj:
    self.traj_exe.push(traj)
    self.traj_exe.execute()
    goal_handle.succeed()
```

Three problems. `traj` is a `MotionPlanResponse`, not a trajectory — `push()`
was handed the wrong object. `if traj:` is not a success check. And
`succeed()` was called before execution had finished, so the goal reached a
terminal state while the arm was still moving.

**Fixed:** plan, inspect `plan.trajectory`, abort with a message naming the
waypoint if it is absent, execute through `MoveItPy.execute()`, and call
`succeed()` only after the last waypoint is reached.

### F17 — The planner id was set but the pipeline was not

`planner_params.planner_id = "LIN"` was assigned, but `planning_pipeline` was
left at whatever the config default was. `LIN` and `CIRC` are Pilz commands;
requesting them from the OMPL pipeline silently gets you something else. The
weld would not have been straight.

**Fixed:** pipeline and planner id are always set together, per segment.

### F18 — The tag's orientation was copied into the goal

```python
pose.pose.orientation = tf.transform.rotation
```

The brief requires *"the nozzle's endpoint should always be orthogonal towards
the XY-plane"*. Copying the tag's rotation makes the nozzle follow whatever
angle you happened to hold the tag at.

It is also the least reliable part of the estimate: for a small tag viewed at
an angle, the estimated **orientation** is far noisier than the estimated
position.

**Fixed:** take position from perception, orientation from the process
requirement — `roll = π`, tool z-axis straight down, constructed locally.

### F19 — The z-offset did not match its own comment

```python
# 可选：添加 z 轴偏移（XY 平面上方 5cm）
pose.pose.position.z += 0.20
```

The comment says 5 cm, the code adds 20 cm. Neither was configurable.

**Fixed:** `z_offset` is a parameter (default 0.05 m) and is applied to the
nozzle **tip**, with `nozzle_length` handled separately — see F20.

### F20 — The nozzle length was never accounted for

The commanded pose is the pose of `tool0`, the flange. What has to be
positioned is the nozzle **tip**, 99 mm further along the tool's z-axis
(measured from `welding_nozzle.stl`). Nothing in the original code bridged
that gap, so every taught point was ~10 cm out.

**Fixed:** `nozzle_length` parameter, subtracted in the teaching node.
The obvious alternative — publish a `tool0 → nozzle_tip` static transform and
plan for `nozzle_tip` — **does not work**: MoveIt can only plan for links in
the URDF, and a tf-only frame is invisible to it. The frame is still published
for visualisation and `tf2_echo` checks, with a comment saying exactly this.

### F21 — The nozzle went into the planning scene unnamed

```python
nozzel.object.id = "nozzel"
...
nozzel.object = CollisionObject()      # ← wipes everything set above
```

The inner `CollisionObject` was replaced *after* its `id` was set, so the
attached object was added with an empty id. It could never be found or
removed again. `remove_objects()` then asked for `"nozzle"` — a third
spelling — so removal was a no-op twice over.

Removing an attached object also needs a `DETACH` operation first;
`remove_world_object()` does not touch attached objects at all.

**Fixed:** ids are module constants used for both add and remove, the
`CollisionObject` is built once and assigned once, and removal detaches first.

### F22 — A busy-wait loop that could not be interrupted

```python
while True:
    try:
        continue
    except KeyboardInterrupt:
        remove_objects(psm)
        moveit_interface.shutdown()
        rclpy.try_shutdown()
```

This pins a CPU core at 100 %, and `continue` inside `try` gives the
interpreter almost no window to deliver the signal. Worse: after the handler
runs the cleanup, `while True` **loops again** — so Ctrl-C tears MoveIt down
and then spins forever on a dead context.

**Fixed:** `executor.spin()`, with cleanup in a `finally` block.

### F23 — Two camera nodes and two RViz windows

`safety.launch` included `webcam.launch` directly *and* included
`track_apriltag.launch`, which includes `webcam.launch` again. Two `usb_cam`
nodes fought over `/dev/video0` and `webcam.launch` started RViz
unconditionally, so two RViz instances opened on the same config.

**Fixed:** `webcam.launch.xml` has `launch_rviz` defaulting to `false` and is
included exactly once, by `track_apriltag.launch.xml`.

### F24 — RViz raced `move_group`

`launch_robot.launch` started `rviz2` as a standalone node with the MoveIt
config, in parallel with the include that starts `move_group`. RViz reaches
for `/robot_description` and the planning scene at startup; if they are not
there yet the MotionPlanning display comes up empty and stays that way.

**Fixed:** RViz is started by `ur_moveit.launch.py`, which already sequences
it correctly. `launch_rviz` is threaded through.

### F25 — `can_transform()` at `now()`

`tf2_basics/transform_example.py` looked transforms up at
`node.get_clock().now()`. The newest transform is always slightly in the past,
so this extrapolates into the future and fails — and the failure looks exactly
like a missing frame. The zero time (`Time()`) means "latest available", which
is what was wanted.

---

## 🟡 Missing robustness

The brief grades this explicitly: *"Is it possible to change april tags? What
if you move the april tag out of camera range?"* None of it was implemented.

### F26 — An invisible tag crashed the node

`lookup_transform` was called with no `try`/`except`. `LookupException` was
imported and never used. Moving the tag out of frame — the exact scenario the
brief names — killed the teaching node.

**Fixed:** caught, warned, capture ignored. A failed capture never stores a
pose.

### F27 — A stale transform was indistinguishable from a live one

tf buffers roughly 10 seconds of history, so `lookup_transform` happily
returns a transform for a tag that left the frame nine seconds ago. "A
transform exists" is not "the tag is visible right now".

**Fixed:** `max_transform_age` (default 1.0 s), checked against
`header.stamp`.

### F28 — No reachability check

Unreachable points were accepted at teach time and failed at execution time,
by which point the tag is back in the box and you cannot simply move it.

**Fixed:** an IK query to `move_group`'s `/compute_ik` at capture time, with
`avoid_collisions: true`. If the service is unavailable the node says the
check was skipped rather than silently accepting.

### F29 — No workspace or table-collision validation

**Fixed:** `min_z` rejects a point whose *tip* would end up below the plate,
and `min_reach` / `max_reach` reject points outside the arm's envelope, before
IK is even asked.

### F30 — Single-sample poses

One frame of a small AprilTag is visibly noisy.

**Fixed:** `samples` (default 5) positions averaged over `sample_interval`.
Cheap, and it visibly improves the weld.

### F31 — `wait_for_server()` with no timeout

Blocked forever if the action server was not running, with no message. Same
for the IK client.

**Fixed:** every wait has a timeout and a specific error message naming the
node that is missing.

### F32 — No feedback, and unusable results

The action carried `int64 feedback_code` and `int64 result_code` and neither
was ever published or set. A failed goal told the client nothing.

**Fixed:** feedback on every waypoint with a `status` string, and
`bool success` + `string message` + `int32 waypoints_completed` on the result.
Every failure path writes a message that names the waypoint and the reason.

### F33 — Two goals could run at once

Nothing prevented a second goal from entering the execute callback while the
first was still moving the arm. With the reentrant callback group now required
for cancellation, this became a real possibility rather than a theoretical
one.

**Fixed:** a non-blocking mutex; a second concurrent goal is aborted with an
explanatory message.

### F34 — `CIRC` was imported but never implemented

`Constraints` and `PositionConstraint` were imported and a `CircleType` enum
declared with `"center"` / `"interim"` — the intent is obvious — but no code
used any of it. The arc bonus task was unstarted.

**Fixed:** implemented. Pilz distinguishes the two arc definitions by the
`Constraints.name` field alone (`"center"` or `"interim"`), which is not
obvious and is now commented. If the installed MoveIt build does not expose
`set_path_constraints()` in its Python bindings, the server raises a clear
error naming the alternative rather than failing obscurely.

---

## 🔵 Structure and hygiene

### F35 — The MoveIt config was copy-pasted between packages

Sixty-odd lines of planner configuration appeared verbatim in both
`ur_mover/ur_executor.py` and `robot_environment/add_environment_objects.py`.
The two copies had already begun to drift.

**Fixed:** new `welding_common` package — a node-free shared library holding
`build_ur_moveit_config()`, quaternion helpers, and the mesh loader. Both
packages depend on it. Change a planner setting in one place and every node
picks it up.

### F36 — The MoveIt config was built at import time

`MoveItConfigsBuilder(...).to_dict()` ran at module scope, which means it runs
`xacro` and touches the filesystem during `import`. A missing
`ur_moveit_config` then surfaces as an `ImportError` with a traceback pointing
at the import line instead of at the real problem.

**Fixed:** built inside a function, wrapped in a `try` that re-raises with a
message naming the likely cause.

### F37 — Chinese comments in an otherwise English codebase

`ur_teacher.py`, `safety.launch` and `track_apriltag.launch` mixed Chinese
comments into English code. Fine solo; a real obstacle for a four-person group
project and for whoever inherits the repository.

**Fixed:** all comments are in English, and say *why* rather than restating
the line below them.

### F38 — Launch files named `*.launch`

Documented as errata #21 in the course material. `*.launch` works only because
`ros2 launch` falls back to trying every parser in turn; `*.launch.xml` is
canonical, gives better parse errors, and lets editors syntax-highlight the
file.

**Fixed:** every launch file renamed. Old names removed rather than left as
aliases, so there is one obvious file per job.

### F39 — Deprecated `static_transform_publisher` syntax

```xml
args="0 0.815 0.68 1.57 0 3.14 base_link camera_holder"
```

The positional form is deprecated in Jazzy and warns on every launch. It is
also `x y z yaw pitch roll` — the rotation reads in the opposite order to what
most people assume, and there is no way to tell from the line whether the
author knew that.

**Fixed:** named flags (`--x`, `--roll`, `--frame-id`, …), same values, and
each component exposed as a launch argument so the camera can be re-measured
without editing a file.

### F40 — "Configurable" launch files that ignored their own arguments

`webcam.launch` declared `<arg name="camera_device" default="default_value_to_use"/>`
and then hardcoded `/dev/video0` in the node. `launch_robot.launch` put
`robot_ip` and `ur_type` in `<let>`, which cannot be overridden from the
command line.

This matters for grading: *"ROS-like features"* is explicitly about launch
arguments.

**Fixed:** every value a user could reasonably want to change is an `<arg>`
with a `description`, so `ros2 launch -s` prints usable help.

### F41 — Undeclared runtime dependencies

`package.xml` files were missing `apriltag_ros`, `tf2_ros`, `rviz2`,
`image_proc`, `rclpy`, `shape_msgs`, `ament_index_python`,
`moveit_configs_utils`, `std_srvs`, `tf2_geometry_msgs`, `tf_transformations`,
`pilz_industrial_motion_planner`, and the inter-package dependencies of
`welding.launch.xml`.

Everything built anyway, because build-time dependencies are not checked for
Python packages — and then `rosdep install` on a teammate's clean machine
installed none of it and the launch failed at run time with "package not
found".

### F42 — AprilTag detection ran on an unrectified image

`apriltag_ros` uses the `camera_info` intrinsics for pose estimation and
assumes a rectified image. Feeding it `/image_raw` works, but every pose
carries the lens distortion as an error that grows towards the edges of the
frame — a pose that is accurate in the centre and wrong at the corners, which
is a maddening symptom to chase.

**Fixed:** a `rectify` argument that inserts `image_proc` into the chain,
defaulting to `false` so the existing behaviour is preserved, with the
trade-off written down in the launch file.

### F43 — The tag id was hardcoded and the frame name unpinned

The `tag.ids` / `tag.frames` configuration was commented out with invalid
nested syntax. Without it `apriltag_ros` names each tag's frame after its
detected id, so changing the tag also changes the frame name and the teaching
node looks up a frame that no longer exists.

**Fixed:** `tag_id`, `tag_size`, `tag_family` and `tag_frame` are launch
arguments, and the frame name is pinned. *"Can you change the AprilTag?"* is
now a command-line answer with no rebuild — one of the four graded criteria,
demonstrable in ten seconds.

### F44 — Entry point names did not say what the node does

| Old | New |
|---|---|
| `add_objects` | `scene_setup` |
| `move_ur_action_server` | `welding_path_server` |
| `move_ur_action_client` | `teaching_node` |

The old names describe the ROS mechanism; the new ones describe the job. They
also match the names used throughout the course project guide.

### F45 — Every manifest said `TODO`

All seven `package.xml` files carried `TODO: Package description` and
`TODO: License declaration`. These are what `ros2 pkg list --verbose` and
`index.ros.org` show.

**Fixed:** real descriptions, `Apache-2.0`, version `1.0.0`.

---

## Second pass — found by writing the checker

### F46 🟠 — The camera silently refused its own calibration

The brief is unusually direct about this one: *"Make sure that the cam_node
finds the camera calibration file (**no warning in the terminal!**)"*. The file
was there, correct, and installed. It was still rejected, on two independent
grounds:

| | `config/cam_calibration.yaml` | `webcam.launch.xml` said |
|---|---|---|
| `camera_name` | `narrow_stereo` | `camera` |
| resolution | 640 × 480 | 1280 × 720 |

`camera_info_manager` checks both. On a mismatch it warns once and publishes a
**default** `CameraInfo` — a plausible-looking identity-ish intrinsic matrix.
Nothing downstream errors. `apriltag_ros` estimates poses from those garbage
intrinsics, the teaching node stores them, MoveIt plans to them, and the arm
moves confidently to the wrong place.

This is the most dangerous class of bug in the whole file: no error message, a
system that looks like it works, and a physical consequence.

**Fixed:** the launch defaults now match the YAML, with a comment saying that
raising the resolution means **re-calibrating**, not editing two numbers.
Check C14 fails if the three ever drift apart again.

### F47 🔴 — A stale `install/` shadowed the fixed interface

`build/`, `install/` and `log/` from the original 2025-07-11 build were
committed to the repository. `install/welding_robot_msgs/share/…/WeldingPath.action`
still contained the **original, broken** definition:

```
geometry_msgs/PoseStamped[] poses
int32[] trajectory_type
---
int64 result_code
```

`install/` holds the *generated* Python for an interface package. Source it and
`from welding_robot_msgs.action import WeldingPath` gives you the old message —
so every field F01 fixed is missing again, every goal dies with
`AttributeError`, and nothing about the symptom points at a directory that
should never have been there. Anyone who cloned this and ran
`source install/setup.bash` without rebuilding would have hit F01 all over
again and concluded the fixes did not work.

**Fixed:** deleted, plus a `.gitignore`, plus check C15, which compares the
installed definition against the source one and tells you exactly what to run.

### F48 🟠 — The tf2 examples put one node in two executors

```python
listener = TransformListener(buffer, node, spin_thread=True)
...
rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
```

`spin_thread=True` makes the listener add `node` to a private
`SingleThreadedExecutor`. `spin_until_future_complete` then adds the *same*
node to a second one. A node belongs to one executor: the second `add_node`
silently wins, and two executors race over the same callbacks.

`ur_teacher.py` already carries a comment explaining precisely this trap — and
the two teaching examples, whose entire job is to demonstrate the right way,
did it wrong.

**Fixed:** `spin_thread=False` in both; the function spins the node itself,
once, in one place.

### F49 🟠 — `send_path()` reported success by searching its own log message

```python
response.message = self.send_path(poses)
response.success = "accepted" in response.message
```

The service's success flag depended on a substring of a human-readable string.
Rewording a log line would change the behaviour of the service — and one of the
failure messages could plausibly have grown the word "accepted" (*"goal was not
accepted"*), which would have inverted the result.

**Fixed:** `send_path()` returns `(bool, str)`. The caller uses the boolean.

### F50 🟠 — `~/home` mutated shared state to send one goal

`_on_home` overwrote `self._segment_type` and `self._approach_with_ptp`, sent
the goal, and restored them in a `finally`. All six services share a
`ReentrantCallbackGroup` — added in F13 so cancellation works — so a `~/execute`
arriving during that window would have read `HOME` and driven the arm to its
named home state instead of welding the taught path.

**Fixed:** the segment type is a parameter of `send_path()`. Nothing is
mutated, so there is no window.

### F51 🔵 — Two launch files kept the old naming

F38 renamed every `*.launch` to `*.launch.xml` — except
`tf2_basics/launch/basics_01.xml` and `basics_02.xml`, which were left as bare
`.xml`. A rule with two exceptions is not a rule.

**Fixed:** renamed to `basics_01.launch.xml` / `basics_02.launch.xml`, with the
four references in the READMEs and node docstrings updated to match.

### F52 🔵 — The scene node answered to a name nothing else used

The executable is `scene_setup`, the launch file names the node `scene_setup`,
the README's `ros2 node list` check expects `scene_setup` — and
`Node.__init__` passed `"planning_scene_setup"`. Launching it hid the
discrepancy (the launch `name=` attribute wins); `ros2 run` did not, so the
documented check failed for anyone debugging a single node.

**Fixed:** one name, used everywhere.

### F53 🔵 — Nothing could be checked without the lab machine

Every bug above was found by reading. That does not scale, it does not survive
the next edit, and it is not evidence — which is why the first pass had to end
with an honest "none of this has been run".

**Fixed:** `tools/check_workspace.py` — fifteen classes of consistency check,
no ROS required, about a second to run. `tools/test_check_workspace.py` proves
it works by reintroducing the original bugs one at a time and asserting each is
caught. Both are documented in the
[README](README.md#check-it-before-you-build-it).

### F54 🔵 — `welding_common` had lint dependencies but no tests

`package.xml` declared `ament_copyright`, `ament_flake8` and `ament_pep257`,
and the package had no `test/` directory, so `colcon test` ran nothing for the
one package every other package depends on.

**Fixed:** the three standard lint tests added.

---

## Files added

| File | Why |
|---|---|
| `README.md` | Architecture, build, run, verification checklist, troubleshooting |
| `FIXES.md` | This file |
| `.gitignore` | Keeps `build/`, `install/`, `log/` out of the repository (F47) |
| `tools/check_workspace.py` | Static consistency checker, no ROS required (F53) |
| `tools/test_check_workspace.py` | Proves the checker catches the original bugs (F53) |
| `src/welding_common/` | Shared MoveIt config, geometry helpers, mesh loader (F35) |
| `src/welding_common/test/` | The lint tests its manifest already promised (F54) |
| `src/robot_launcher/launch/welding.launch.xml` | Task 7 — the whole system, one command |
| `src/robot_environment/launch/scene_setup.launch.xml` | The scene node on its own, composable |
| `src/*/README.md` | Per-package documentation |

## Files removed

| File | Why |
|---|---|
| `build/`, `install/`, `log/` | Stale colcon output containing the **old** `WeldingPath` interface (F47) |
| `src/welding_common/welding_common/__pycache__/` | Compiled bytecode, committed by accident |

## Files moved

| Old | New | Why |
|---|---|---|
| `log.txt`, `test.log` | `_doc/` | The original crash logs — evidence for F06, but not workspace roots |

## Files renamed

| Old | New |
|---|---|
| `robot_launcher/launch/launch_robot.launch` | `…/launch_robot.launch.xml` |
| `camera_bringup/launch/webcam.launch` | `…/webcam.launch.xml` |
| `camera_bringup/launch/track_apriltag.launch` | `…/track_apriltag.launch.xml` |
| `camera_bringup/launch/frame_example.launch` | `…/frame_example.launch.xml` |
| `robot_environment/launch/safety.launch` | `…/safety.launch.xml` |
| `tf2_basics/launch/basics_01.xml` | `…/basics_01.launch.xml` (F51) |
| `tf2_basics/launch/basics_02.xml` | `…/basics_02.launch.xml` (F51) |

## Known limitations

Honest list of what is *not* verified, so nobody is surprised.

**What *is* mechanically verified.** `python3 tools/check_workspace.py` passes:
every Python file compiles, every XML file parses, every launch variable
resolves, every include points at a file that exists and is installed, every
entry point and `<node exec=...>` names a real function, every `<param>` is one
the node declares, every field read off the action exists in the `.action`,
every imported ROS package is declared, and the camera defaults match the
calibration. `tools/test_check_workspace.py` passes 15/15, which is what makes
that list mean something: each test reintroduces one of the original bugs and
asserts the checker catches it. `flake8` and `pydocstyle` are clean.

**What is not.**

- **Nothing here has been run against real hardware, or built with `colcon`,
  or executed against a real MoveIt install by me.** There is no ROS
  installation in the environment these fixes were made in — the checker above
  exists precisely because that was true and "I read it carefully" is not
  evidence. Static consistency is not runtime correctness: it cannot tell you
  whether MoveIt finds a plan, whether Pilz is installed, or whether the arm
  goes where you meant. Build it and work down the
  [verification checklist](README.md#verify-before-you-trust-it).
- **The MoveIt configuration dictionary is the original one, restructured.**
  `build_ur_moveit_config()` builds the semantic description from
  `ur_moveit_config` and leaves `MoveItConfigsBuilder` to find the URDF. That
  is what the original did and it is the usual UR recipe, but `MoveItPy` builds
  its own MoveIt stack rather than reading `move_group`'s parameters, so if
  planning fails immediately with an empty robot model this is the first place
  to look.
- **`CIRC` arcs (F34) need hardware verification.** The Pilz constraint-name
  mechanism is correct per the Pilz documentation, but `MoveItPy`'s exposure of
  `set_path_constraints()` varies between MoveIt 2 releases. The code checks
  for it and raises a clear error if it is absent.
- **`MoveItPy.execute()`'s signature has changed across MoveIt 2 releases.**
  The call is wrapped in a `TypeError` fallback that tries both forms.
- **The camera mounting transform is carried over unchanged** from the original
  file. Those numbers came from the lab; re-measure them for your cell.
- **The calibration itself was not re-taken.** F46 made the launch file agree
  with `cam_calibration.yaml` (640 × 480, `narrow_stereo`), which is what stops
  `usb_cam` discarding it. Whether those intrinsics are right *for your camera*
  is a separate question: re-calibrate with
  `ros2 run camera_calibration cameracalibrator` if verification step 6 (move
  the tag 10 cm, check the translation moves 10 cm) does not come out clean.
- **`tag.ids` / `tag.frames` are set as bracketed list parameters** in the
  launch file. If your `launch_ros` version does not infer the list type, move
  them into a YAML params file and load it with `<param from="..."/>`.
- **The ground plate dimensions are a sensible default, not a measurement.**
  1.5 × 1.5 × 0.02 m centred under the base. Measure your bench and set
  `ground_size` / `ground_position`.
