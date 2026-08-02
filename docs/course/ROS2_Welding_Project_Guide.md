# ROS 2 Project Guide — AprilTag-Guided Welding with a UR Arm

**Source:** `02-ros-project/ros_project.pdf` (14 pages, Tasks 0–7)
**Goal:** teach a 2D welding path point-by-point using AprilTags filmed by a webcam, then plan and execute it on a Universal Robots 6-DoF arm.
**Duration:** two days of work, then a short group presentation.

Wednesday–Friday introduce four genuinely new concepts on top of Mon/Tue: **MoveIt 2**, **camera calibration**, **AprilTag pose estimation**, and **tf2 in anger**. Everything else is assembly.

## 📁 Slide deck shorthand — how to find what I cite

Throughout these documents I refer to lecture slides as **"Deck 02, slide 5"** and similar.
That is my shorthand, not the course's. It means *the folder with that number prefix inside
`01-basics/01_Monday/`*, and the slide number is the page of the PDF inside it.
Every deck exists as both `.pdf` and `.pptx` — identical content.

| My shorthand | Folder in `01-basics/01_Monday/` | File | Slides | Topic |
|---|---|---|---|---|
| **Intro** | `01_Introduction/` | `01_Introduction.pdf` | 15 | Course structure, Linux, what ROS 2 is |
| **Deck 02** | `02_Packages_Workspace/` | `02_packages_workspaces.pdf` | 6 | Packages, workspace, colcon, sourcing |
| **Deck 03** | `03_Nodes-Parameters-Launchfiles/` | `03_Nodes-Parameters-LaunchFiles.pdf` | 11 | Nodes, launch files, `setup.py` |
| **Deck 04** | `04_topics_messages_publisher/` | `04_Topics-Messages-Publisher.pdf` | 13 | Topics, messages, publishers |
| **Deck 05** | `05_subscriber/` | `05_Subscriber.pdf` | 8 | Subscribers, callbacks, `rqt_graph` |
| **Deck 06** | `06_RViz/` | `06_RVIZ.pdf` | 6 | RViz panels |
| **Deck 07** | `07_URDF/` | `07_URDF.pdf` | 14 | URDF links/joints, `robot_state_publisher` |

Tuesday has no slides — three written documents in `01-basics/02_Tuesday/`, each as `.md` and `.pdf`:

| My shorthand | File | Topic |
|---|---|---|
| **Tuesday doc 1** | `01-ROS2-Custom-Messages.md` | `.msg` files, `rosidl`, build types |
| **Tuesday doc 2** | `02-ROS2-Services.md` | `.srv` files, service server + client |
| **Tuesday doc 3** | `03-ROS2-Actions.md` | `.action` files, action server + client, parameters |

Exercise solution files live directly in `01-basics/01_Monday/` as
`01_Monday_Exercise0N_SolutionSteps.md` (and `.pdf`), for N = 1, 2, 3, 4, 6.
There is no Exercise 05 file — that slot is the RViz session.

---

---

## The system you are building

```
  ┌──────────┐  /image_raw   ┌───────────────┐   /tf: camera→marker_pose
  │ usb_cam  │──────────────>│ apriltag_ros  │──────────────┐
  └──────────┘  /camera_info └───────────────┘              │
       ▲                                                     ▼
  camera_calibration.yaml                          ┌──────────────────┐
  (intrinsics)                                     │  teaching_node   │  ← Task 6
                                                   │  keyboard input  │
  ┌────────────────────┐                           │  tf lookup +     │
  │ robot_environment  │  planning scene           │  transform to    │
  │ (nozzle, table)    │  collision objects        │  tool0 goal poses│
  └─────────┬──────────┘        ▲                  └────────┬─────────┘
            │                   │                            │ action: WeldPath
            ▼                   │                            ▼
  ┌──────────────────────────────────────┐          ┌──────────────────┐
  │  MoveIt 2  (move_group / MoveItPy)   │<─────────│   ur_mover       │  ← Task 5
  │  planning · IK · collision checking  │  plan &  │  action server   │
  └───────────────┬──────────────────────┘  execute └──────────────────┘
                  │ JointTrajectory
                  ▼
        ┌────────────────────┐
        │ UR driver → robot  │  (or sim:=true)
        └────────────────────┘
```

Seven nodes, one launch file at the end. Recognise the shape — it is Deck 05 slide 3's laser-scanner pipeline with more nodes.

---

## Task 0 — ROS package management

Two ways to get a package, and knowing which to use is the point.

**Released packages — install globally with apt:**

```bash
sudo apt install ros-jazzy-apriltag-ros
sudo apt install ros-jazzy-usb-cam
```

Installs to `/opt/ros/jazzy`, pre-compiled, available in **any** workspace once you source the underlay. Note the naming convention: `ros-<distro>-<package-name-with-hyphens>`. A package called `apriltag_ros` becomes `ros-jazzy-apriltag-ros` — underscores become hyphens.

**Unreleased packages — clone into your workspace:**

```bash
cd ~/ws_igmr/src
git clone <repo-url>
cd ~/ws_igmr
rosdep install --from-paths src --ignore-src -r -y   # pull its system dependencies
colcon build
source install/setup.bash
```

Available only in **this** workspace, and you must build it yourself.

**The trade-off:** apt gives you a tested binary with no build time but no ability to modify. Source gives you full control and the ability to patch, at the cost of build time and dependency management. Prefer apt unless you need to change the code.

**`rosdep` is the piece the material skips.** Every `<depend>` in a `package.xml` can be resolved to an Ubuntu package. `rosdep install --from-paths src --ignore-src -r -y` reads every manifest in your workspace and apt-installs whatever is missing. This is exactly why keeping `package.xml` honest matters — and it is the reason the ROS 1 dependency names in the Monday exercises (`rospy`, `roscpp`, `message_generation`) would be a real problem in a project.

**Finding packages:** [index.ros.org](https://index.ros.org) searches everything released, per distro. Filter to Jazzy before you get excited about something that only exists for Humble.

---

## Task 1 — Robot connection and first movement

### 1a. Simulation first

```bash
source /opt/ros/jazzy/setup.bash
cd ~/ws_igmr/
colcon build
source install/setup.bash

ros2 launch robot_launcher launch_robot.launch sim:=true launch_rviz:=true
```

In RViz: `Add → Trajectory` if not present, drag the interactive marker ball at the end effector, press **Plan**, then **Execute**.

> ⚠️ **`sim:=true` is not optional while you are learning.** With `sim:=false` the real arm moves. Check the argument every single time before pressing Enter.

### 1b. Safety — read this properly

The brief lists four rules. They are not boilerplate:

1. **Emergency stop within reach at all times.** Know where it is before you launch anything.
2. **Clear the workspace.** MoveIt prevents the arm from colliding *with itself*. It knows nothing about the ground plate, the welding nozzle, the camera rig, or your laptop **unless you add them to the planning scene** — which is Task 4. Until Task 4 is done, collision avoidance is largely fictional.
3. **Always inspect the planned path in RViz before executing.** Plan and Execute are two buttons for a reason.
4. **Scale velocity and acceleration down to 0.2** before the first real motion. A correct plan executed at 100 % is still a fast heavy arm swinging near people.

### 1c. Initialising the robot

On the teach pendant: PolyScope ≥ 3.x → enable and press start. Older → *Roboter EINSTELLEN* → *Roboter INITIALISIEREN*, release the e-stop, press *Ein*, then hold *Auto* (or move each joint individually) until every joint LED turns green. Release *Auto* and the robot stops immediately — that is the deadman, working as intended.

### 1d. Real robot

Network first: **only** the USB-Ethernet adapter cable, nothing in the built-in Ethernet port. Two active interfaces means the route to the robot is ambiguous and the driver fails to connect with an unhelpful message.

```bash
ros2 launch robot_launcher launch_robot.launch sim:=false launch_rviz:=true
```

For PolyScope ≥ 3.x you must also start the URCap program on the pendant: `OPEN → Program → 00_IGMR/ros.urp → play → Starting at the beginning`. Without it the driver connects and reports state but **cannot command motion** — a confusing failure where everything looks fine and nothing moves.

Then scale velocity/acceleration to 0.2 in the MotionPlanning widget before planning.

### Concept: what MoveIt 2 actually is

You will use MoveIt all week, so understand the parts:

| Component | Job |
|---|---|
| **`move_group`** | The central node. Owns the robot model, the planning scene, and the planning pipeline. Everything talks to it. |
| **URDF + SRDF** | URDF = geometry and kinematics (Monday's Exercise 06, scaled up). SRDF = semantics: which joints form the "arm" group, named poses like `home`, which link pairs never collide. |
| **Planning scene** | The world model: the robot plus collision objects. **Task 4 is entirely about populating this.** |
| **Planning pipeline** | Planner plugins. **OMPL** = sampling-based, finds *some* collision-free path, shape not guaranteed. **Pilz Industrial Motion Planner** = deterministic `PTP` / `LIN` / `CIRC` primitives. |
| **Kinematics plugin** | Inverse kinematics: Cartesian pose → joint angles. Default KDL is numerical and can fail on reachable poses; `ur_kinematics` (analytic) is faster and complete for UR arms. |
| **Trajectory execution** | Hands the time-parameterised trajectory to `ros2_control`, which streams it to the driver. |

**The Pilz planner is worth knowing about for this project.** Welding needs straight lines, not arbitrary collision-free wiggles — and the "additional task" asks for arcs between points. Pilz gives you exactly:

- `PTP` — point-to-point, fastest, arbitrary Cartesian path
- `LIN` — straight line in Cartesian space ← **your welding segments**
- `CIRC` — circular arc via an interim point ← **the arc bonus task, solved**

If `ros-jazzy-pilz-industrial-motion-planner` is available, this turns the hardest bonus task into a planner configuration choice rather than a custom interpolation algorithm. Worth thirty minutes of investigation on Thursday.

---

## Task 2 — Webcam into ROS

**Deliverable:** a launch file that starts `usb_cam` with parameters and shows the stream in RViz, with a saved RViz config and reusable launch arguments.

```bash
ros2 pkg create webcam_launch --build-type ament_python --dependencies rclpy
cd webcam_launch
mkdir -p config launch
cp <course_material>/camera_calibration.yaml config/
```

`config/cam_params.yaml`:
```yaml
/my_camera_node:
  ros__parameters:
    video_device: "/dev/video0"
    camera_name: "my_cam"
    frame_id: "camera_link"
    camera_info_url: "package://webcam_launch/config/camera_calibration.yaml"
    pixel_format: "yuyv"
    image_width: 1280
    image_height: 720
    framerate: 30.0
```

`launch/camera.launch.xml`:
```xml
<launch>
  <arg name="video_device" default="/dev/video0"/>
  <arg name="launch_rviz"  default="true"/>
  <arg name="camera_frame" default="camera_link"/>

  <node pkg="usb_cam" exec="usb_cam_node_exe" name="my_camera_node" output="screen">
    <param name="video_device"    value="$(var video_device)"/>
    <param name="camera_name"     value="my_cam"/>
    <param name="frame_id"        value="$(var camera_frame)"/>
    <param name="camera_info_url"
           value="package://webcam_launch/config/camera_calibration.yaml"/>
  </node>

  <!-- put the camera somewhere in the world; replace with your measured pose -->
  <node pkg="tf2_ros" exec="static_transform_publisher" name="world_to_camera"
        args="--frame-id world --child-frame-id $(var camera_frame)
              --x 0.5 --y 0.0 --z 0.8 --roll 0 --pitch 1.57 --yaw 0"/>

  <node pkg="rviz2" exec="rviz2" name="rviz2"
        args="-d $(find-pkg-share webcam_launch)/config/camera.rviz"
        if="$(var launch_rviz)"/>
</launch>
```

`setup.py`:
```python
data_files=[
    ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    (os.path.join('share', package_name, 'launch'), glob('launch/*')),
    (os.path.join('share', package_name, 'config'), glob('config/*')),
],
```

**Workflow:** launch once without a config, add the `Image` display in RViz, arrange the window, `File → Save Config As → config/camera.rviz`, rebuild, relaunch. Now RViz starts pre-configured — which is what the brief asks for.

### Concept: camera calibration and why the warning matters

The brief insists: *"Make sure that the cam_node finds the camera calibration file (no warning in the terminal!)"*. This is not tidiness.

A camera maps 3D points to 2D pixels through the **pinhole model**:

```
       ⎡ fx   0  cx ⎤
  K =  ⎢  0  fy  cy ⎥        u = fx·(X/Z) + cx
       ⎣  0   0   1 ⎦        v = fy·(Y/Z) + cy
```

`fx, fy` are focal lengths in pixels; `cx, cy` the principal point. Real lenses add radial and tangential **distortion** (`k1, k2, p1, p2, k3`). Calibration measures all of these and stores them in the YAML that `camera_info_url` points to. `usb_cam` republishes them on `/camera_info`.

**AprilTag pose estimation inverts this projection.** Knowing the tag's physical size and seeing its four corners in the image, it solves for the 6-DoF pose. Without correct intrinsics the solve is systematically wrong — typically the **depth (Z) is badly off** while X and Y look plausible. Your welding path ends up at the wrong height, and the nozzle either misses the plate or crashes into it. Since Z error is the failure mode, and Z is exactly what your safety offset controls, this is a safety issue, not a quality issue.

If the terminal warns about a missing calibration, `usb_cam` publishes a default `CameraInfo` with plausible-looking garbage. Everything downstream "works" and is wrong. That is why the brief is emphatic.

**Re-calibrate after you mount the camera** (the brief mentions this under Task 6). Focus and zoom changes invalidate intrinsics. Use `ros2 run camera_calibration cameracalibrator` with a checkerboard if results look off.

**Useful arguments to add** for later reuse: `video_device`, `launch_rviz`, `camera_frame`, `use_bag` (see Task 3).

---

## Task 3 — AprilTag tracking

```bash
sudo apt install ros-jazzy-apriltag-ros
```

`launch/apriltag.launch.xml`:
```xml
<launch>
  <arg name="video_device" default="/dev/video0"/>
  <arg name="launch_rviz"  default="true"/>
  <arg name="tag_id"       default="0"/>
  <arg name="tag_size"     default="0.025"/>

  <include file="$(find-pkg-share webcam_launch)/launch/camera.launch.xml">
    <arg name="video_device" value="$(var video_device)"/>
    <arg name="launch_rviz"  value="false"/>   <!-- avoid two RViz instances -->
  </include>

  <node pkg="apriltag_ros" exec="apriltag_node" name="apriltag_node" output="screen">
    <remap from="image_rect" to="image_raw"/>       <!-- we do no rectification -->
    <remap from="camera_info" to="camera_info"/>
    <param name="image_transport" value="raw"/>
    <param name="family"          value="Standard41h12"/>
    <param name="size"            value="$(var tag_size)"/>
    <param name="tag">
      <param name="ids"    value="[$(var tag_id)]"/>
      <param name="frames" value="[marker_pose]"/>
    </param>
  </node>

  <node pkg="rviz2" exec="rviz2" name="rviz2"
        args="-d $(find-pkg-share webcam_launch)/config/apriltag.rviz"
        if="$(var launch_rviz)"/>
</launch>
```

**Parameters, and why each is what it is:**

- **`remap image_rect → image_raw`.** `apriltag_node` expects *rectified* (undistorted) images on `image_rect`. You are not running a rectification node, so you point it at the raw stream. This is the textbook use of `<remap>`: adapt someone else's package from outside instead of forking it. (For a low-distortion webcam this is acceptable; if your lens is wide-angle, consider inserting `image_proc` and feeding genuinely rectified images — pose accuracy improves.)
- **`family: Standard41h12`.** Tag families trade detection range against false-positive rate. It must match your printed tags exactly or nothing is detected.
- **`size: 0.025`.** The physical tag edge length **in metres**. This is the scale factor for the entire pose estimate: if the tag is really 30 mm and you tell it 25 mm, every distance is wrong by 20 %. **Measure your printed tag with calipers.** Note that "size" refers to the black square's edge, not the white border — check the `apriltag_ros` docs for the exact convention.
- **`tag.ids` / `tag.frames`.** Leave `ids` empty first to detect everything and learn which IDs you actually have; then pin them down. `frames` renames the published tf frame from `tag36h11:0` to `marker_pose`, which makes every downstream lookup readable.

**Development without hardware:** the `camera_bag` package provides a pre-recorded stream. Add a launch argument to switch between live camera and bag playback — you can then develop Tasks 4–6 on the train.

### Validate before building on top of it

```bash
ros2 run tf2_tools view_frames          # → frames.pdf : is marker_pose in the tree?
ros2 run tf2_ros tf2_echo camera_link marker_pose
ros2 topic echo /detections
```

Sanity checks: move the tag 10 cm to the right and confirm the translation changes by ~0.10 in the expected axis. Hold the tag at a known distance and check Z. **Do this before Task 6.** A systematic pose error discovered on Friday morning is a disaster; discovered now it is a five-minute parameter fix.

### Concept: the tf chain you are assembling

```
world ──(static, from calibration/measurement)──> camera_link
                                                       │
                                                       │ (apriltag_ros, dynamic)
                                                       ▼
                                                  marker_pose
world ──(UR driver, dynamic)──> base_link ──> … ──> tool0
```

Once all of these are in one tree, tf answers the question you actually need:

```python
t = self.tf_buffer.lookup_transform('base_link', 'marker_pose', rclpy.time.Time())
```

"Where is the marker, in robot base coordinates?" — composed automatically through `world`. You never multiply a matrix by hand. **This is why the static `world → camera_link` transform matters so much**: it is the only link between the perception half and the robot half of the tree. Measure it carefully, or better, calibrate it by touching the tag with the tool tip and solving for the offset.

---

## Task 4 — Safety features (planning scene)

**Deliverable:** a Python node that adds collision objects to the MoveIt planning scene, plus a launch file combining Tasks 1–4.

### The concept

MoveIt only avoids what it knows about. Out of the box it knows the robot's own links (from the URDF) and their allowed-collision matrix (from the SRDF). It does **not** know about:

- the **welding nozzle** bolted to the flange — an unmodelled extension of the arm, and the part that will hit something first
- the **table / ground plate** the robot stands on
- the **camera rig**
- anything else in the cell

Adding these to the planning scene means every planning query is collision-checked against them, and a plan that would hit them is simply not returned.

Two distinct kinds of object, and the difference matters:

| | **Collision object** | **Attached collision object** |
|---|---|---|
| Frame | fixed in the world | attached to a robot link |
| Moves with arm? | no | yes |
| Use for | table, walls, fixtures | **the welding nozzle**, grippers, carried workpieces |

The nozzle must be **attached** to `tool0`, not placed in the world. Attached objects move with the link and are excluded from colliding with the link they are attached to — which is what you want, since the nozzle is bolted to the flange and touching it is not a collision.

### Scaffold

```python
import rclpy
from rclpy.node import Node
from moveit.planning import MoveItPy
from geometry_msgs.msg import Pose
from moveit_msgs.msg import CollisionObject
from shape_msgs.msg import SolidPrimitive


class PlanningSceneSetup(Node):
    def __init__(self):
        super().__init__("planning_scene_setup")
        self.robot = MoveItPy(node_name="planning_scene_setup_moveit")
        self.psm = self.robot.get_planning_scene_monitor()

        self.add_ground_plane()
        self.attach_nozzle()
        self.get_logger().info("Planning scene populated.")

    def add_ground_plane(self):
        co = CollisionObject()
        co.header.frame_id = "world"
        co.id = "table"

        box = SolidPrimitive()
        box.type = SolidPrimitive.BOX
        box.dimensions = [2.0, 2.0, 0.02]        # x, y, thickness — metres

        pose = Pose()
        pose.position.z = -0.011                  # just below the robot base
        pose.orientation.w = 1.0

        co.primitives.append(box)
        co.primitive_poses.append(pose)
        co.operation = CollisionObject.ADD

        with self.psm.read_write() as scene:
            scene.apply_collision_object(co)
            scene.current_state.update()

    def attach_nozzle(self):
        # load the STL from your package's meshes/ folder and attach to tool0
        # see the robot_environment starter package for the mesh-loading helper
        ...


def main():
    rclpy.init()
    node = PlanningSceneSetup()
    rclpy.spin(node)
    rclpy.shutdown()
```

> ⚠️ The exact `MoveItPy` / `PlanningSceneMonitor` API differs between MoveIt 2 releases. Treat this as a shape, not gospel — check the version installed on your laptop, and start from the provided `robot_environment` package, which is already known to work against your setup. `python3 -c "import moveit; print(moveit.__file__)"` then read the stubs if the docs disagree with reality.

### Verification — do not skip

```bash
ros2 launch robot_launcher launch_robot.launch sim:=true launch_rviz:=true
ros2 run robot_environment scene_setup
```

In RViz's MotionPlanning display, enable **Scene Geometry**. The green table and the nozzle should appear. Then deliberately plan a motion straight into the table: MoveIt should **fail to find a plan**. If it happily plans through the table, your object was not applied — and you have just learned that on Thursday in simulation rather than on Friday with a real arm.

### Combined launch file

```xml
<launch>
  <arg name="sim"          default="true"/>
  <arg name="launch_rviz"  default="true"/>
  <arg name="video_device" default="/dev/video0"/>
  <arg name="tag_id"       default="0"/>

  <include file="$(find-pkg-share robot_launcher)/launch/launch_robot.launch">
    <arg name="sim"         value="$(var sim)"/>
    <arg name="launch_rviz" value="$(var launch_rviz)"/>
  </include>

  <include file="$(find-pkg-share webcam_launch)/launch/apriltag.launch.xml">
    <arg name="video_device" value="$(var video_device)"/>
    <arg name="tag_id"       value="$(var tag_id)"/>
    <arg name="launch_rviz"  value="false"/>
  </include>

  <node pkg="robot_environment" exec="scene_setup" name="scene_setup" output="screen"/>
</launch>
```

Note `sim` threaded through to the included robot launcher. **One argument, one place, switches the whole stack between simulation and hardware.** That is precisely the reusability the brief grades.

---

## Task 5 — Movement action server

**Deliverable:** a node that accepts poses via an action, plans, and executes if the plan is valid — plus a test client.

### Why an action, not a service or a topic

Straight from Tuesday's summary table:

- Arm motion takes **seconds to minutes** → not a service (the client would block).
- You want **progress feedback** → not a service, not a topic.
- You **must be able to cancel** a moving arm → only actions have this built in.

This task is Tuesday's Fibonacci exercise with a robot instead of arithmetic. If Fibonacci made sense, this is the same code with different callback bodies.

### Action definition

In the provided `welding_robot_msgs` package (`ament_cmake`, already configured):

`action/WeldPath.action`:
```
# Goal
geometry_msgs/PoseStamped[] waypoints
float64 velocity_scaling 0.2
---
# Result
bool success
string message
---
# Feedback
int32 current_waypoint
int32 total_waypoints
```

Use `PoseStamped`, not bare floats: the `header.frame_id` travels with the data, so a pose can never be silently interpreted in the wrong frame. That is the lesson from §2.8 applied where it counts.

`CMakeLists.txt`:
```cmake
rosidl_generate_interfaces(${PROJECT_NAME}
  "action/WeldPath.action"
  DEPENDENCIES geometry_msgs std_msgs      # ← needed: your action uses geometry_msgs
)
```

### Server scaffold

```python
import rclpy
from rclpy.action import ActionServer, GoalResponse, CancelResponse
from rclpy.node import Node
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor

from moveit.planning import MoveItPy
from welding_robot_msgs.action import WeldPath


class URMover(Node):
    def __init__(self):
        super().__init__("ur_mover")
        self.robot = MoveItPy(node_name="ur_mover_moveit")
        self.arm = self.robot.get_planning_component("ur_manipulator")

        self._server = ActionServer(
            self, WeldPath, 'weld_path',
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            execute_callback=self.execute_callback,
            callback_group=ReentrantCallbackGroup())   # so cancel can be heard

    def goal_callback(self, goal):
        """Admission check — cheap validation before committing to anything."""
        if len(goal.waypoints) == 0:
            self.get_logger().warn("REJECT: empty path")
            return GoalResponse.REJECT
        if not (0.0 < goal.velocity_scaling <= 1.0):
            self.get_logger().warn("REJECT: bad velocity scaling")
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    def cancel_callback(self, goal_handle):
        self.get_logger().info("Cancel requested")
        return CancelResponse.ACCEPT

    def execute_callback(self, goal_handle):
        goal = goal_handle.request
        result = WeldPath.Result()
        feedback = WeldPath.Feedback()
        feedback.total_waypoints = len(goal.waypoints)

        for i, pose in enumerate(goal.waypoints):
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                result.success = False
                result.message = f"Cancelled at waypoint {i}"
                return result

            self.arm.set_start_state_to_current_state()
            self.arm.set_goal_state(pose_stamped_msg=pose, pose_link="tool0")

            plan = self.arm.plan()
            if not plan:                                    # ← plan BEFORE you move
                goal_handle.abort()
                result.success = False
                result.message = f"Planning failed at waypoint {i}"
                self.get_logger().error(result.message)
                return result

            self.robot.execute(plan.trajectory, controllers=[])

            feedback.current_waypoint = i + 1
            goal_handle.publish_feedback(feedback)

        goal_handle.succeed()
        result.success = True
        result.message = f"Executed {len(goal.waypoints)} waypoints"
        return result


def main():
    rclpy.init()
    node = URMover()
    executor = MultiThreadedExecutor()          # needed for responsive cancellation
    executor.add_node(node)
    executor.spin()
```

**The critical line is `if not plan:`.** Plan first, inspect the result, and only then execute. Never execute an unvalidated plan on a real arm. This is the software counterpart of the brief's "always check the planned path in RViz before executing."

**The `MultiThreadedExecutor` + `ReentrantCallbackGroup` combination** is what makes `is_cancel_requested` actually work. Under the default single-threaded executor, `execute_callback` monopolises the thread and the cancel request is not processed until execution finishes — i.e. cancellation does nothing, which is the worst possible behaviour for an arm in motion. This is the Fibonacci `time.sleep(3)` problem with real consequences.

### Test client

Write a small node that sends two or three hardcoded poses. Test in simulation until it is boring. Then, and only then, with the real robot at 0.2 scaling.

```bash
# CLI test without writing anything:
ros2 action list
ros2 action info /weld_path
ros2 action send_goal /weld_path welding_robot_msgs/action/WeldPath \
  "{waypoints: [...], velocity_scaling: 0.1}" --feedback
```

---

## Task 6 — Teaching node

**Deliverable:** a node that captures user input to save the current AprilTag pose as a goal, transformed into valid `tool0` goal poses with a z-offset.

This is the hardest task and the one where the coordinate-frame reasoning from Exercise 06 pays off.

### The transformation chain, stated precisely

What you have: `apriltag_ros` publishes `camera_link → marker_pose`.
What you need: a `tool0` pose expressed in `base_link`, such that the **nozzle tip** sits at a chosen offset above the tag.

Three separate corrections, and conflating them is the usual failure:

**1. Frame change.** `lookup_transform('base_link', 'marker_pose', Time())` gives you the tag's pose in robot base coordinates. tf composes the chain through `world`; you do no matrix algebra.

**2. Nozzle offset.** The pose you command is the pose of `tool0` (the flange), but what must be positioned is the **nozzle tip**. If the nozzle extends `L` along the flange's z-axis, the flange must sit `L` back along the tool's approach direction. Cleanest solution: publish a static transform `tool0 → nozzle_tip` in your URDF or launch file, then let tf do the arithmetic. Now you can reason in terms of "put `nozzle_tip` here" instead of tracking an offset by hand. Hardware dimensions are in the additional material.

**3. Orientation.** The brief: *"The nozzle's endpoint should always be orthogonal towards the XY-plane."* So the tool's z-axis must point straight down (−z in world), regardless of how the tag is rotated. **Do not copy the tag's orientation.** Take only the tag's **position**, and construct the orientation yourself:

```python
from tf_transformations import quaternion_from_euler
import math

# tool z-axis pointing down: rotate 180° about x
q = quaternion_from_euler(math.pi, 0.0, 0.0)
```

Take position from perception, orientation from your process requirement. This also makes you far more robust to noisy tag orientation estimates — which are much noisier than position estimates, especially for small tags viewed at an angle.

**4. Safety z-offset.** Add `z_offset` (a launch parameter, default a few centimetres) above the table plane so the nozzle traces the path *above* the surface rather than grinding into it.

### Scaffold

```python
import math
import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
from tf2_ros import Buffer, TransformListener
from geometry_msgs.msg import PoseStamped
from tf_transformations import quaternion_from_euler


class TeachingNode(Node):
    def __init__(self):
        super().__init__("teaching_node")
        self.declare_parameter("z_offset", 0.05)
        self.declare_parameter("marker_frame", "marker_pose")
        self.declare_parameter("base_frame", "base_link")

        self.z_offset     = self.get_parameter("z_offset").value
        self.marker_frame = self.get_parameter("marker_frame").value
        self.base_frame   = self.get_parameter("base_frame").value

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.taught_poses = []

    def capture_current_pose(self):
        """Look up the marker, build a valid tool0 goal, store it."""
        try:
            tf = self.tf_buffer.lookup_transform(
                self.base_frame, self.marker_frame,
                rclpy.time.Time(), timeout=Duration(seconds=0.5))
        except Exception as e:
            self.get_logger().warn(f"No marker visible: {e}")
            return None

        pose = PoseStamped()
        pose.header.frame_id = self.base_frame
        pose.header.stamp = self.get_clock().now().to_msg()

        # position: from the tag, lifted by the safety offset
        pose.pose.position.x = tf.transform.translation.x
        pose.pose.position.y = tf.transform.translation.y
        pose.pose.position.z = tf.transform.translation.z + self.z_offset

        # orientation: NOT from the tag — nozzle straight down
        qx, qy, qz, qw = quaternion_from_euler(math.pi, 0.0, 0.0)
        pose.pose.orientation.x = qx
        pose.pose.orientation.y = qy
        pose.pose.orientation.z = qz
        pose.pose.orientation.w = qw

        if not self.is_reachable(pose):
            self.get_logger().warn("Pose not reachable — point ignored")
            return None

        self.taught_poses.append(pose)
        self.get_logger().info(
            f"Captured point {len(self.taught_poses)}: "
            f"({pose.pose.position.x:.3f}, {pose.pose.position.y:.3f}, "
            f"{pose.pose.position.z:.3f})")
        return pose

    def is_reachable(self, pose):
        """Ask MoveIt for IK, or plan-without-execute, before accepting a point."""
        ...
```

**User input.** Simplest robust approach: a blocking `input()` loop on a **separate thread** from the executor, since `input()` blocks. Alternatives: a `std_srvs/Trigger` service you call from another terminal (`ros2 service call /capture std_srvs/srv/Trigger`), which is more ROS-idiomatic and easier to demo, or an RViz button panel if you have time to spare. The service approach is worth the ten extra minutes — it composes with everything else and it demos well.

### Robustness — this is explicitly graded

The brief's evaluation criteria name it: *"Is it possible to change april tags? What if you move the april tag out of camera range?"*

| Failure | Handling |
|---|---|
| Tag not visible | `lookup_transform` raises → catch, warn, **ignore the capture**. Never store a stale or default pose. |
| Tag momentarily lost mid-teach | tf buffers ~10 s; a short dropout is survivable. Consider requiring a fresh transform (check `tf.header.stamp` against now) rather than accepting anything in the buffer. |
| Pose unreachable | IK check at capture time, reject with feedback to the user. Far better than failing at execution. |
| Pose below the table | Validate `z > z_min` and reject. |
| Jittery estimate | Average N samples over ~0.5 s before accepting a point. Cheap, and visibly improves the weld. |
| Tag ID changed | It is a launch argument, so no code change needed — demonstrate this. |

Each of these is a few lines and each is a point in the presentation. Implement them.

### Bonus tasks

**Arcs between points.** Two viable approaches:
1. **Pilz `CIRC`** — the industrial answer. Teach three points (start, interim, end) and request a `CIRC` motion. Almost no custom maths.
2. **Manual interpolation** — fit a circle through three taught points, sample it into N intermediate waypoints, send them as a dense `LIN` sequence. More code, more control, works with any planner.

Mark arc segments in your data model, e.g. `[(pose, "LIN"), (pose, "CIRC", interim_pose), …]`.

**Cartesian speed between poses.** Extend the action goal with a per-segment velocity, and use MoveIt's velocity scaling — or, more precisely, time-parameterise the trajectory yourself so the *tool tip* moves at the requested m/s. Note the distinction: MoveIt's `velocity_scaling` scales **joint** velocities, which does not give constant Cartesian speed. Saying so in your presentation shows you understood the difference, even if you implement the simpler version.

**Orientation interpolation between two angles** (mentioned in the task summary): **SLERP** between the two quaternions, sampled per waypoint. `tf_transformations.quaternion_slerp(q0, q1, t)`. Linearly interpolating quaternion components does not work — it gives non-uniform angular velocity and unnormalised quaternions.

---

## Task 7 — Merge everything

**Deliverable:** one launch file, one command, no hardcoded values.

```xml
<launch>
  <!-- ═══ every knob a user could want ═══ -->
  <arg name="sim"             default="true"/>
  <arg name="launch_rviz"     default="true"/>
  <arg name="video_device"    default="/dev/video0"/>
  <arg name="tag_id"          default="0"/>
  <arg name="tag_size"        default="0.025"/>
  <arg name="z_offset"        default="0.05"/>
  <arg name="velocity_scaling" default="0.2"/>

  <include file="$(find-pkg-share robot_launcher)/launch/launch_robot.launch">
    <arg name="sim"         value="$(var sim)"/>
    <arg name="launch_rviz" value="$(var launch_rviz)"/>
  </include>

  <include file="$(find-pkg-share webcam_launch)/launch/apriltag.launch.xml">
    <arg name="video_device" value="$(var video_device)"/>
    <arg name="tag_id"       value="$(var tag_id)"/>
    <arg name="tag_size"     value="$(var tag_size)"/>
    <arg name="launch_rviz"  value="false"/>
  </include>

  <node pkg="robot_environment" exec="scene_setup" name="scene_setup" output="screen"/>

  <node pkg="ur_mover" exec="ur_mover" name="ur_mover" output="screen">
    <param name="velocity_scaling" value="$(var velocity_scaling)"/>
  </node>

  <node pkg="robot_teaching" exec="teaching_node" name="teaching_node" output="screen">
    <param name="z_offset" value="$(var z_offset)"/>
  </node>
</launch>
```

```bash
# simulation
ros2 launch welding_bringup welding.launch.xml

# real robot, different tag, larger safety offset
ros2 launch welding_bringup welding.launch.xml sim:=false tag_id:=2 z_offset:=0.08
```

**Edge cases to test before the presentation:**
- Camera unplugged at launch → does the stack fail loudly or hang silently?
- Tag never visible → teaching node warns rather than crashes
- Path taught with a single point
- Path with a point outside the workspace
- Cancel mid-execution → does the arm actually stop?
- Relaunch without restarting the robot driver

---

## Presentation checklist

The brief lists four evaluation criteria. Prepare one concrete demonstration for each.

| Criterion | What to show |
|---|---|
| **Safety features** | RViz with the planning scene populated; deliberately request a motion into the table and show MoveIt refusing to plan. Point out that the nozzle is *attached* to `tool0`, not a world object, and say why. |
| **Robustness** | Change `tag_id:=` on the command line, no rebuild. Move the tag out of frame mid-teach and show the graceful warning. Show an unreachable pose being rejected at capture time. |
| **ROS-like features** | Show the one-line launch, then the same launch with four overridden arguments. Show one launch file including another. This criterion is explicitly about launch arguments — make it unmissable. |
| **Clean code** | Short, readable nodes. One responsibility each. `PoseStamped` rather than bare floats. Parameters instead of constants. The brief says *"You don't need to write hundreds of lines of python"* — that is a hint that concision is being rewarded. |

**Watch the demo video** (`robot-welding-example.mp4`) before you start on Wednesday. It shows the target result, which is the fastest way to align the group on what "done" looks like.

---

## Working method for the two days

**Sequence the work so the risky parts are early.**

| When | Do | Why |
|---|---|---|
| Wed AM | Task 0, 1 in **sim** only. Read `tf2_basics`. Watch the video. | tf is the concept everything else needs |
| Wed PM | Task 2 (camera) + Task 3 (tags). Validate poses numerically. | Perception errors found now are cheap |
| Thu AM | Task 4 (planning scene) in sim. Verify it blocks a bad plan. | Prerequisite for any real-robot work |
| Thu PM | Task 5 (action server) in sim. Test client. | Reuses Tuesday directly |
| Fri AM | Task 6 (teaching). First careful real-robot runs at 0.2 scaling. | Needs everything else working |
| Fri PM | Task 7, edge cases, rehearse the demo. | Leave real time for this |

**Split the group by interface, not by file.** Agree the action definition and the tf frame names on Wednesday morning, then perception and motion can proceed in parallel and integrate on Thursday. This is exactly what interface packages are *for* — `welding_robot_msgs` is the contract that lets two people work at once.

**Use a git repo from hour one.** The brief mentions VSCode; use its git integration. Four people editing launch files on one laptop without version control is a predictable way to lose Thursday.

**Set `ROS_DOMAIN_ID`.** If several groups are on the same network, your `/cmd_vel` can reach their robot. Pick a number per group and put it in every terminal's environment:

```bash
export ROS_DOMAIN_ID=17     # add to ~/.bashrc on the group's laptop
```

**Debug in this order, always:**
1. `ros2 node list` — is it even running?
2. `ros2 topic list` / `ros2 topic echo` — is data flowing?
3. `ros2 topic info -v` — do the QoS profiles match?
4. `ros2 run tf2_tools view_frames` — is the frame tree connected?
5. `rqt_graph` — are the nodes wired the way you think?

Ninety per cent of the problems you will hit are answered by one of those five commands.
