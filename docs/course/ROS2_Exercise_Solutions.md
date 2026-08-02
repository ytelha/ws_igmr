# ROS 2 Course — Worked Exercise Solutions

Every exercise from Monday and Tuesday, solved and explained. Where the official solution has a bug, I give the corrected version and say why. Where the material asks an open question, I answer it.

**Conventions used throughout:** ROS 2 Jazzy, `ament_python` for node packages, `ament_cmake` for interface packages, `.launch.xml` for launch files, `colcon build --symlink-install`.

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

# Monday

## Exercise 01 — Workspace and packages

**Task:** create a colcon workspace `my_colcon_ws`, create a package `my_printer_package` inside it with `rclpy` and `std_msgs` dependencies, then try to find the package before and after building.

### Solution

```bash
# 1 — create the workspace skeleton
cd ~
mkdir -p my_colcon_ws/src
cd ~/my_colcon_ws

# 2 — build the (empty) workspace: this creates build/ install/ log/
colcon build

# 3 — source it
source ~/my_colcon_ws/install/setup.bash

# 4 — create the package IN src/
cd ~/my_colcon_ws/src
ros2 pkg create my_printer_package --build-type ament_python --dependencies rclpy std_msgs

# 5 — try to find it (THIS IS SUPPOSED TO FAIL)
cd ~
ros2 pkg prefix my_printer_package
#   → "Package not found"

# 6 — build and re-source
cd ~/my_colcon_ws
colcon build --symlink-install
source install/setup.bash

# 7 — now it works
ros2 pkg prefix my_printer_package
#   → /home/<user>/my_colcon_ws/install/my_printer_package
```

### Why step 5 fails — the actual point of the exercise

`ros2 pkg prefix` does not search your filesystem. It searches the **ament index**, which is a set of marker files in the *install space*, discovered through the `AMENT_PREFIX_PATH` environment variable. At step 5 the package exists in `src/` but has never been installed, so there is no marker file and nothing to find.

This is the workspace-view vs graph-view distinction from Part I §1.2 in concrete form: **creating a file changes the workspace; only building and sourcing change what ROS can see.** Almost every "ROS can't find my thing" problem for the rest of the week is a variant of this.

Two failure modes, distinguishable:

- `ros2: command not found` → you have not sourced the **underlay** (`/opt/ros/jazzy/setup.bash`).
- `Package not found` → ROS 2 is fine, but the **overlay** is missing or stale (not built, or not sourced in *this* terminal).

### Resulting structure

```
~/my_colcon_ws/
├── build/
├── install/
├── log/
└── src/
    └── my_printer_package/
        ├── my_printer_package/
        │   └── __init__.py          ← your python modules go here
        ├── package.xml              ← manifest + dependencies
        ├── resource/
        │   └── my_printer_package   ← empty marker file for the ament index
        ├── setup.cfg                ← tells setuptools to install scripts to lib/<pkg>
        ├── setup.py                 ← build recipe: entry_points + data_files
        └── test/
            ├── test_copyright.py
            ├── test_flake8.py
            └── test_pep257.py
```

Worth opening `package.xml` and confirming that `--dependencies rclpy std_msgs` produced two `<depend>` tags. That is all the flag does — you can add more by hand any time.

> ⚠️ Deck 02 slide 2 shows `ros2 find prefix <package_name>`. No such command. Use `ros2 pkg prefix`.

---

## Exercise 02 — Nodes and launch files

**Task:** create workspace `course_workspace`, create `my_printer_package`, write a node that logs a message, register it as an executable, run it, then wrap it in a launch file.

### Part A — the node

```bash
mkdir -p ~/course_workspace/src
cd ~/course_workspace/src
ros2 pkg create my_printer_package --build-type ament_python --dependencies rclpy std_msgs
cd my_printer_package/my_printer_package/
gedit printer_node.py
```

`printer_node.py`:

```python
import rclpy
from rclpy.node import Node


def main(args=None):
    rclpy.init(args=args)                 # start ROS 2 comms for this process

    node = Node("my_node_name")           # graph-visible node name

    node.get_logger().info("This is a basic logger: 'Hello there'")

    rclpy.spin(node)                      # block; keep the node alive

    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":                # note: __main__, with underscores
    main()
```

Register the executable in `setup.py`:

```python
entry_points={
    'console_scripts': [
        'my_node = my_printer_package.printer_node:main',
    ],
},
```

Read that as: *"create an executable called `my_node` that imports `printer_node` from the `my_printer_package` python package and calls its `main` function."*

Build, source, run:

```bash
cd ~/course_workspace
colcon build --symlink-install
source install/setup.bash
ros2 run my_printer_package my_node
```

Output:
```
[INFO] [1720000000.123456789] [my_node_name]: This is a basic logger: 'Hello there'
```
then it hangs — correctly. `rclpy.spin()` is blocking, which is what keeps the node alive and visible in the graph.

In a second terminal:

```bash
source ~/course_workspace/install/setup.bash
ros2 node list          # → /my_node_name
ros2 node info /my_node_name
```

Ctrl+C the first terminal, re-run `ros2 node list` → empty. The graph exists only while processes run.

### The three names, again

This exercise is where the naming confusion starts, so pin it down:

| Name | Value here | Set in |
|---|---|---|
| File | `printer_node.py` | filesystem |
| Executable | `my_node` | `setup.py` entry_points |
| Node (graph) | `my_node_name` | `Node("my_node_name")` in code |

`ros2 run` uses the **executable**. `ros2 node list` shows the **node name**. The filename appears nowhere at runtime.

> Note: no `chmod +x` is needed. Deck 03 slide 7 says to make the code executable — that is ROS 1 practice. In ROS 2 `ament_python`, setuptools generates the executable launcher for you.

### Part B — the launch file

```bash
cd ~/course_workspace/src/my_printer_package
mkdir launch && cd launch
gedit my_print_launcher.launch.xml
```

```xml
<launch>
    <node pkg="my_printer_package" exec="my_node" output="screen"/>
</launch>
```

I have added `output="screen"` — without it you may see no log output and conclude the node failed.

Install the launch folder — add to `setup.py`:

```python
import os
from glob import glob

...
data_files=[
    ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    (os.path.join('share', package_name, 'launch'), glob('launch/**')),
],
```

Build, source, launch:

```bash
cd ~/course_workspace
colcon build --symlink-install
source install/setup.bash
ros2 launch my_printer_package my_print_launcher.launch.xml
```

### "Check all running nodes. What is the difference to before?"

**There is no difference.** `ros2 node list` shows `/my_node_name` either way.

That is the intended lesson: a launch file is *only* a process launcher. It starts exactly the same executable that `ros2 run` starts. The resulting graph is identical. Launch files buy you convenience and configuration (many nodes, parameters, remappings, arguments, includes) — not different runtime semantics.

The one visible difference is cosmetic: launch prefixes each line with the process name and PID, e.g. `[my_node-1]`, because it multiplexes several processes' output into one terminal.

### The `--symlink-install` note

The last section of the official solution is the most valuable paragraph in the Monday exercise set. Restated:

`colcon build` **copies** your Python files into `install/`. `ros2 run` executes the copy. So editing the source has no effect until the next build. `colcon build --symlink-install` symlinks instead, so saving the file *is* the deploy step, and the next `ros2 run` picks up your edit with no rebuild.

Still rebuild when you: add a new file, change `setup.py`, or change an interface definition.

---

## Exercise 03 — Topics, messages, publishers

### Part 3.1 — Launch an existing publisher

```bash
cd ~/course_workspace/src/given_topic_pkg
mkdir -p launch && cd launch
gedit simple_publisher.launch.xml
```

```xml
<launch>
    <node pkg="given_topic_pkg" exec="topic_pub" output="screen"/>
</launch>
```

> ⚠️ **The official solution has `exec="topic_sub"` here — that is the *subscriber*.** The task explicitly says to launch `simple_topic_publisher`, and Deck 04 slide 10 correctly shows `exec="topic_pub"`. Use `topic_pub`. (With `topic_sub` you would launch a subscriber, see no `/counter` topic being published, and be baffled by the next four steps.)
>
> Confirm the real executable names for your workspace with:
> ```bash
> ros2 pkg executables given_topic_pkg
> ```

```bash
cd ~/course_workspace && colcon build --symlink-install && source install/setup.bash
ros2 launch given_topic_pkg simple_publisher.launch.xml
```

Then in a second sourced terminal:

```bash
ros2 topic list
#   /counter
#   /parameter_events
#   /rosout

ros2 topic echo /counter
#   data: 1
#   ---
#   data: 2
#   ---

ros2 topic info /counter
#   Type: std_msgs/msg/Int32
#   Publisher count: 1
#   Subscription count: 0
```

### Answering "Does anything happen on the screen? Why not?"

Nothing beyond the startup log line. **Because publishing writes to a topic, not to stdout.** The node is doing its job; you simply are not looking in the right place. `ros2 topic echo` is where the output lives.

This is a small but important reorientation: in ROS, a node's effect on the world is its published messages, not its terminal output. Terminal output is for diagnostics only.

### Sanity check on `ros2 topic info`

`Subscription count: 0` is correct *before* you start `echo`. Run `ros2 topic info /counter` again while `echo` is running and it becomes `1` — because `ros2 topic echo` is itself a subscriber node. Handy consistency check when debugging.

### Part 3.2 — Write your own publisher

```bash
cd ~/course_workspace/src
ros2 pkg create my_pub_package --build-type ament_python --dependencies rclpy std_msgs
```

> ⚠️ The official solution uses `--dependencies std_msgs rospy roscpp message_generation`. Those are **ROS 1 package names**. They will be written into `package.xml` as dependencies that do not exist in ROS 2, and `rosdep install` will fail on the package. Correct ROS 2 equivalents: `rclpy`, `rclcpp`, `rosidl_default_generators`. For this package you only need `rclpy` and `std_msgs`.

`my_pub_package/my_pub_package/my_simple_publisher.py`:

```python
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32


class SimpleTopicPublisherNode(Node):
    def __init__(self):
        super().__init__("my_simple_publisher_node")
        self.get_logger().info("Start publishing ...")
        self.pub = self.create_publisher(Int32, "/checker", 10)
        self.timer = self.create_timer(1.0, self.publish_counter_msg)   # 1.0 s = 1 Hz
        self.counter = 1

    def publish_counter_msg(self):
        msg = Int32()
        msg.data = self.counter
        self.pub.publish(msg)
        self.counter += 2


def main(args=None):
    rclpy.init(args=args)
    node = SimpleTopicPublisherNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
```

> ⚠️ **Rate conflict in the material.** Deck 04 Task 3.2 asks for **1 Hz**, but both the slide-11 code and the exercise `.md` use `create_timer(2.0, ...)`, which is **0.5 Hz**. I have used `1.0` to match the stated task. If your tutor grades against the slide, change it to `2.0` — but know that `create_timer` takes a **period in seconds**, so 1 Hz is `1.0` and 0.5 Hz is `2.0`.

Launch file `launch/my_simple_publisher.launch.xml`:

```xml
<launch>
    <node pkg="my_pub_package" exec="my_simple_pub" output="screen"/>
</launch>
```

`setup.py`:

```python
import os
from glob import glob

...
data_files=[
    ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    (os.path.join('share', package_name, 'launch'), glob('launch/**')),
],
...
entry_points={
    'console_scripts': [
        'my_simple_pub = my_pub_package.my_simple_publisher:main',
    ],
},
```

> ⚠️ Deck 04 slide 12 shows `exec="my_simple_publisher_node"` in the launch file. `my_simple_publisher_node` is the **node name**, not the executable name. `exec` must match the left-hand side of the `entry_points` line — here `my_simple_pub`. The exercise `.md` gets this right; the slide does not.

Verify:

```bash
cd ~/course_workspace && colcon build --symlink-install && source install/setup.bash
ros2 launch my_pub_package my_simple_publisher.launch.xml

# other terminal:
ros2 topic list                 # → /checker
ros2 topic echo /checker        # → data: 1 / data: 3 / data: 5 …
ros2 topic info /checker        # → std_msgs/msg/Int32
ros2 topic hz /checker          # → average rate: 1.000   ← proves the Hz question
ros2 node list                  # → /my_simple_publisher_node
```

`ros2 topic hz` is the objective settlement of the 1 Hz vs 0.5 Hz question. It is not in the course material and is worth adding to your toolkit.

### Part 3.3 — Publishing a complex message

```bash
ros2 run car_pkg vel_cmd_pub

# other terminal:
ros2 topic list                 # → /cmd_vel
ros2 node list                  # → /velocity_command_publisher_node
ros2 topic echo /cmd_vel
ros2 topic info /cmd_vel        # → geometry_msgs/msg/Twist
```

`ros2 topic echo /cmd_vel` prints the nested structure, which is the real content of this task:

```yaml
linear:
  x: 2.0
  y: 0.0
  z: 0.0
angular:
  x: 0.0
  y: 0.0
  z: 0.0
---
```

`Twist` is not a flat message. It contains two `Vector3` sub-messages, `linear` and `angular`, each with `x`, `y`, `z`. That is why the code says `msg.linear.x` and not `msg.x`. Inspect it directly:

```bash
ros2 interface show geometry_msgs/msg/Twist
```

**The modification.** Kill the node, then in `command_velocity_publisher.py` replace

```python
twist.linear.x = 2.0
```
with
```python
twist.linear.y = 2.0
```

Full modified node:

```python
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class VelocityCommandPublisher(Node):
    def __init__(self, node_name):
        super().__init__(node_name)
        self.pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.timer = self.create_timer(2.0, self.publish_vel_cmd)

    def publish_vel_cmd(self):
        twist = Twist()
        twist.linear.y = 2.0          # was: twist.linear.x = 2.0
        self.pub.publish(twist)


def main():
    rclpy.init()
    node = VelocityCommandPublisher("velocity_command_publisher_node")
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
```

With `--symlink-install` you do not need to rebuild — just re-run. `ros2 topic echo /cmd_vel` now shows `y: 2.0`.

> 💡 **Write `2.0`, not `2`.** `Twist.linear.y` is a `float64` field and `rclpy` type-checks on assignment: `twist.linear.y = 2` raises `AssertionError: The 'y' field must be of type 'float'`. This catches people constantly. Any time you assign to a message float field, include the decimal point.

**What `x` vs `y` means physically:** in ROS conventions (REP-103), for a mobile base `x` is forward, `y` is left, `z` is up, and angular `z` is yaw. So the original publishes "drive forward at 2 m/s"; the modification publishes "strafe left at 2 m/s" — which a differential-drive robot physically cannot do and would simply ignore. Not a problem for the exercise, but worth knowing that a valid message is not automatically an executable command.

---

## Exercise 04 — Subscribers (wrap-up)

### Task 1 — Launch a publisher and a subscriber together

```bash
cd ~/course_workspace/src/given_topic_pkg/launch
gedit simple_publisher_subscriber.launch.xml
```

```xml
<launch>
    <node pkg="given_topic_pkg" exec="topic_pub" output="screen"/>
    <node pkg="given_topic_pkg" exec="topic_sub" output="screen"/>
</launch>
```

```bash
ros2 launch given_topic_pkg simple_publisher_subscriber.launch.xml
```

The point: **N node tags inside one `<launch>` tag.** That is the entire scaling story — this is how one command eventually starts your seven-node project.

Note that launch does not guarantee startup order, and it does not need to. The subscriber may start first and simply receive nothing for a moment; DDS discovery connects them as soon as both exist. Order-independence is a property of the pub/sub design, not an accident.

### Task 2 — A node that both subscribes and publishes

```bash
cd ~/course_workspace/src/given_topic_pkg/given_topic_pkg
gedit my_complex_subscriber_publisher.py
```

> ⚠️ The official solution says `cd ~/course_workspace/src/given_topic_pkg/src`. For an `ament_python` package there is no `src/` — the Python modules live in `<pkg>/<pkg>/`. Task 3 of the same document gets this right. Use `given_topic_pkg/given_topic_pkg`.

```python
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, Bool


class ComplexSubscriberPublisher(Node):
    def __init__(self, node_name):
        super().__init__(node_name)
        self.pub = self.create_publisher(Bool, "/checking_values", 10)
        self.sub = self.create_subscription(
            Int32, "/counter", self.subscription_callback, 10)

    def subscription_callback(self, msg):
        value_greater_ten = msg.data > 10
        self.pub.publish(Bool(data=value_greater_ten))


def main():
    rclpy.init()
    node = ComplexSubscriberPublisher("complex_subscriber_publisher_node")
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
```

Add to `setup.py`:

```python
'complex_sub_pub = given_topic_pkg.my_complex_subscriber_publisher:main',
```

Launch file `my_complex_subscriber_publisher.launch.xml`:

```xml
<launch>
    <node pkg="given_topic_pkg" exec="topic_pub"        output="screen"/>
    <node pkg="given_topic_pkg" exec="topic_sub"        output="screen"/>
    <node pkg="given_topic_pkg" exec="complex_sub_pub"  output="screen"/>
</launch>
```

```bash
ros2 launch given_topic_pkg my_complex_subscriber_publisher.launch.xml
ros2 topic echo /checking_values     # false, false, … then true from the 11th message
rqt_graph
```

**⚠️ A contradiction in the task text worth resolving.** Deck 05 Task 2 says: *"It publishes 1 (true) or 0 (false). The message is true, unless the number is greater than 10."*

Read literally, "true **unless** greater than 10" means `data = msg.data <= 10` — true for small numbers. But the official code is `msg.data > 10` — true for large numbers. And Task 3 says the car should move *when the value is true*, which only makes sense as "move once the counter has passed 10". The code and Task 3 agree with each other; the prose in Task 2 is the odd one out. **Use `msg.data > 10`.**

**No timer here.** The node is purely event-driven: one input message in, one output message out, at whatever rate the input arrives. This subscribe→transform→publish shape is the fundamental unit of a ROS pipeline.

**What `rqt_graph` should show:**

```
                      ┌──────────────────────────┐
   [topic_pub] ──/counter──> [complex_sub_pub] ──/checking_values──>
        └────────/counter──> [topic_sub]
```

Two subscribers on `/counter`, and neither publisher nor subscriber knows the other exists. That decoupling is the whole point of Monday.

### Task 3 — The car controller

```bash
cd ~/course_workspace/src/given_topic_pkg/given_topic_pkg
gedit car_controller.py
```

```python
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool


class CarController(Node):
    def __init__(self):
        super().__init__("car_controller_node")
        self.pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.sub = self.create_subscription(
            Bool, "/checking_values", self.callback, 10)

    def callback(self, msg):
        vel = Twist()                 # all fields default to 0.0
        if msg.data:
            vel.linear.x = 0.1        # 0.1 — a float, deliberately
        self.pub.publish(vel)


def main():
    rclpy.init()
    node = CarController()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
```

> ⚠️ **Deck 05 slide 8 shows this node written in ROS 1** — `import rospy`, `rospy.Publisher('/cmd_vel', Twist, queue_size=1)`, `rospy.init_node(...)`, `rospy.spin()`. It will not run under ROS 2. The exercise `.md` has the correct `rclpy` version. Use the code above.
>
> That slide also contains a second, subtler ROS 2 bug: `vel.linear.x = 0` in the `else` branch. `linear.x` is `float64`, so assigning the integer `0` raises `AssertionError`. It must be `0.0`. In the version above I sidestep it entirely by constructing a fresh `Twist()` each call — every field already defaults to `0.0`, so the "otherwise the velocity should be zero" requirement is satisfied by construction. Fewer lines and one fewer way to be wrong.

`setup.py`:

```python
'car_controller = given_topic_pkg.car_controller:main',
```

Final launch file:

```xml
<launch>
    <node pkg="given_topic_pkg" exec="topic_pub"        output="screen"/>
    <node pkg="given_topic_pkg" exec="topic_sub"        output="screen"/>
    <node pkg="given_topic_pkg" exec="complex_sub_pub"  output="screen"/>
    <node pkg="given_topic_pkg" exec="car_controller"   output="screen"/>
</launch>
```

```bash
ros2 launch given_topic_pkg my_complex_subscriber_publisher.launch.xml
ros2 topic list
ros2 topic echo /cmd_vel      # x: 0.0 … then x: 0.1 once the counter exceeds 10
rqt_graph
```

### What you have actually built

```
[topic_pub] ──/counter──> [complex_sub_pub] ──/checking_values──> [car_controller] ──/cmd_vel──>
     │                          Int32→Bool                            Bool→Twist
     └──/counter──> [topic_sub]
```

A four-node processing pipeline where each node does one thing, communicates only through typed topics, and knows nothing about its neighbours. You could replace `car_controller` with a real robot driver — the same `/cmd_vel` message — and the rest of the system would not change. Compare this diagram to Deck 05 slide 3's laser-scanner example: it is the same shape, and it is the shape of your welding project.

---

## Exercise 05 — RViz

There is no solution file for this one; it is a guided exploration. Here is a walkthrough that covers what you were meant to notice.

```bash
ros2 launch given_robot_description given_robot_urdf_launch.launch
```

**1. Understand the panels.** Displays (left), 3D view (centre), Views (right). Left-drag to orbit, middle-drag to pan, scroll to zoom.

**2. Break it deliberately, then fix it.** Set `Global Options → Fixed Frame` to a nonsense value like `foo`. Every display turns red: *"Frame [foo] does not exist"*. Set it back to `world`. You have now seen the single most common RViz failure, in a controlled setting, which means you will recognise it on Thursday when it happens for real.

**3. Add displays by topic, not by type.** `Add → By topic` lists what is actually being published. This is far more reliable than picking a display type and then hunting for the right topic name.

**4. Turn on TF.** `Add → TF` shows the coordinate frames as RGB triads (**x=red, y=green, z=blue** — memorise this). Expand `TF → Frames` to see `world`, `base_link`, `second_link`. Move the `joint_state_publisher_gui` slider and watch the child frame rotate while the parent stays fixed. This makes the parent/child relationship in your URDF visible.

**5. Confirm that RViz is not a simulator.** Kill `robot_state_publisher` (Ctrl+C its terminal, or launch the nodes separately). The robot in RViz freezes in its last pose and then goes red as the tf buffer empties. RViz was never computing anything — it was drawing what `/tf` and `/robot_description` told it. Restart the node and it comes back.

**6. Save a config.** `File → Save Config As` → `config/my_view.rviz`. Then load it from a launch file:

```xml
<node pkg="rviz2" exec="rviz2" name="rviz2"
      args="-d $(find-pkg-share my_pkg)/config/my_view.rviz"/>
```

Remember the matching `data_files` entry:

```python
(os.path.join('share', package_name, 'config'), glob('config/*')),
```

**You need this exact skill for project Task 2**, which asks you to save an RViz configuration and launch with it. Practise it now, while nothing is at stake.

---

## Exercise 06 — URDF

### Part 1 — Launch the given example

```bash
cd ~/course_workspace
ros2 launch given_robot_description given_robot_urdf_launch.launch
```

Play with the `joint_state_publisher_gui` sliders and watch `roll_link` rotate about the x-axis of `base_link`, within the ±0.2 rad limits set in the URDF.

### Part 2 — Write your own

**Task requirements:** links named `base_link` and `second_link`, lengths 0.3 and 0.2, `second_link` placed on top of `base_link`, joint position adjusted accordingly.

```bash
cd ~/course_workspace/src
ros2 pkg create my_robot_description --build-type ament_python --dependencies rclpy
cd my_robot_description
mkdir urdf && cd urdf
gedit my_robot_urdf.urdf
```

> ⚠️ The official solution uses `--dependencies std_msgs rospy message_generation` — ROS 1 names again. A description package needs essentially no code dependencies; `rclpy` alone is fine.

```xml
<?xml version="1.0"?>
<robot name="box_robot">

    <link name="base_link">
        <visual>
            <origin rpy="0 0 0" xyz="0 0 0"/>
            <geometry>
                <cylinder radius="0.06" length="0.3"/>
            </geometry>
        </visual>
    </link>

    <link name="second_link">
        <visual>
            <!-- shift the shape up by L/2 = 0.10 so it sits ON its own link frame -->
            <origin rpy="0 0 0" xyz="0 0 0.1"/>
            <geometry>
                <cylinder radius="0.06" length="0.2"/>
            </geometry>
        </visual>
    </link>

    <joint name="roll_joint" type="revolute">
        <parent link="base_link"/>
        <child  link="second_link"/>
        <!-- put the joint at the TOP FACE of base_link: 0.3/2 = 0.15 -->
        <origin xyz="0 0 0.15" rpy="0 0 0"/>
        <limit lower="-0.2" upper="0.2" effort="0.1" velocity="0.005"/>
        <axis xyz="1 0 0"/>
    </joint>

</robot>
```

### ⚠️ The official solution leaves a 0.15 m gap — here is the arithmetic

The official file uses **joint origin `0 0 0.15`** *and* **`second_link` visual origin `0 0 0.25`**. Those two offsets stack:

```
base_link cylinder, L=0.3, visual origin z=0
    → occupies z ∈ [-0.15, +0.15]  in base_link frame
    → top face at z = +0.15

roll_joint origin z=0.15
    → second_link FRAME is at z = 0.15 in base_link frame   ✓ correct, at the top face

second_link cylinder, L=0.2, visual origin z=0.25 (official)
    → occupies z ∈ [0.25-0.10, 0.25+0.10] = [0.15, 0.35]  in SECOND_LINK frame
    → in base_link frame: [0.15+0.15, 0.15+0.35] = [0.30, 0.50]

    base_link ends at 0.15.  second_link starts at 0.30.
    ⇒ a 0.15 m gap. The upper cylinder floats.
```

There are two self-consistent fixes:

| | joint origin z | second_link visual origin z | Result |
|---|---|---|---|
| **A (recommended)** | `0.15` | `0.10` | second_link spans [0.15, 0.35] ✓ |
| **B** | `0.0` | `0.25` | second_link spans [0.15, 0.35] ✓ |
| Official | `0.15` | `0.25` | spans [0.30, 0.50] ✗ gap |

**Option A is the right engineering choice.** The joint should sit at the physical interface between the two bodies — that is where the real hinge is. Then the child's rotation axis passes through the actual contact point, and the visual offset merely says "this cylinder extends upward from its mounting face". With option B the joint is buried inside `base_link`, so when you drag the slider, `second_link` swings about a point 0.15 m below where the hinge visually appears — the motion looks wrong even though the geometry at zero position looks right.

**Test it:** launch, then drag the `roll_joint` slider. With option A the upper cylinder pivots about its own bottom face. With the official file it pivots about a point 0.15 m below itself and swings through empty space. That is the check that geometry alone will not catch.

### Install the URDF

```python
import os
from glob import glob

...
data_files=[
    ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    (os.path.join('share', package_name, 'urdf'), glob('urdf/*')),
],
```

```bash
cd ~/course_workspace && colcon build --symlink-install && source install/setup.bash
```

### Launching your model

The official instruction:

```bash
cd ~/course_workspace/src/my_robot_description/urdf
ros2 launch given_robot_description given_robot_urdf_launch.launch model:="my_robot_urdf.urdf"
```

This works, but for a fragile reason: the launch file does `open('$(var model)')`, and `open()` with a relative path resolves against the **current working directory**. So it only works from inside that one folder — which is why the exercise adds a special note telling you to `cd` there. That is a smell, not a feature.

**Better — pass an absolute path via the package share directory:**

```bash
ros2 launch given_robot_description given_robot_urdf_launch.launch \
  model:="$(ros2 pkg prefix my_robot_description)/share/my_robot_description/urdf/my_robot_urdf.urdf"
```

**Best — write your own launch file** in `my_robot_description/launch/my_robot_urdf_launch.launch.xml`:

```xml
<launch>
  <arg name="model"
       default="$(find-pkg-share my_robot_description)/urdf/my_robot_urdf.urdf"/>
  <let name="robot_desc" value="$(eval 'open(\'$(var model)\', \'r\').read()')"/>

  <node pkg="robot_state_publisher" exec="robot_state_publisher"
        name="robot_state_publisher" output="screen">
    <param name="robot_description" value="$(var robot_desc)"/>
  </node>

  <node pkg="joint_state_publisher_gui" exec="joint_state_publisher_gui"
        name="joint_state_publisher_gui"/>

  <node pkg="tf2_ros" exec="static_transform_publisher" name="static_tf"
        args="--frame-id world --child-frame-id base_link --x 0 --y 0 --z 0"/>

  <node pkg="rviz2" exec="rviz2" name="rviz2"/>
</launch>
```

Now it launches from anywhere: `ros2 launch my_robot_description my_robot_urdf_launch.launch.xml`. `$(find-pkg-share …)` resolves through the ament index, not the working directory. This is exactly the reusability the project brief grades you on.

### "Open the launch file in `given_robot_description` and try to understand what's happening"

That final instruction is the real assignment. Four nodes, four jobs:

| Node | Job |
|---|---|
| `robot_state_publisher` | Parse the URDF, subscribe `/joint_states`, compute forward kinematics, publish `/tf` + `/tf_static` |
| `joint_state_publisher_gui` | Slider window; **fakes a real robot's encoders** by publishing `/joint_states` |
| `static_transform_publisher` | Publish one fixed transform, `world → base_link`, so RViz's Fixed Frame exists |
| `rviz2` | Render `/robot_description` + `/tf`; `-d` preloads a saved config |

Plus two substitution mechanics:
- `<arg name="model" default="$(find-pkg-share …)/urdf/…"/>` — an overridable default, which is how `model:=…` works from the command line.
- `<let name="robot_desc" value="$(eval 'open(...).read()')"/>` — reads the file's **contents** into a string, because `robot_state_publisher` wants the XML text as a parameter, not a path.

Once you can narrate that launch file line by line, you understand more about ROS 2 launch than the rest of Monday teaches — and Task 1 of the project drops you straight into a much bigger version of the same thing.

---

# Tuesday

## Walkthrough 1 — Custom messages

```bash
mkdir -p ~/ros_course_ws/src && cd ~/ros_course_ws/src
ros2 pkg create my_message --build-type ament_cmake \
    --dependencies std_msgs rosidl_default_generators
cd my_message
rm -r src include                # a pure-interface package needs neither
mkdir msg && cd msg
gedit MyCustomSensor.msg
```

`msg/MyCustomSensor.msg`:

```
string sensor_name
int16  sensor_id
int32  temperature
```

`CMakeLists.txt` — before the final `ament_package()`:

```cmake
rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/MyCustomSensor.msg"
)
ament_export_dependencies(rosidl_default_runtime)
```

`package.xml` — inside `<package>`:

```xml
<member_of_group>rosidl_interface_packages</member_of_group>
```

```bash
cd ~/ros_course_ws && colcon build && source install/setup.bash
ros2 interface show my_message/msg/MyCustomSensor
```

**Test it end to end:**

Terminal 1:
```bash
source ~/ros_course_ws/install/setup.bash
ros2 topic pub /testing_sensor_topic my_message/msg/MyCustomSensor
```
With no message argument, `ros2 topic pub` publishes an all-defaults message — hence the empty string and zeros in the expected output.

Terminal 2:
```bash
source ~/ros_course_ws/install/setup.bash
ros2 topic echo /testing_sensor_topic
```
```yaml
sensor_name: ''
sensor_id: 0
temperature: 0
---
```

Publish real values:
```bash
ros2 topic pub /testing_sensor_topic my_message/msg/MyCustomSensor \
  "{sensor_name: 'thermo_1', sensor_id: 7, temperature: 42}"
```

**Why the two-package split:** everything in this package is a *contract*. Another team can depend on `my_message` to read your sensor data without inheriting your USB driver, your vendor SDK, or your OpenCV version. In the project, `welding_robot_msgs` plays exactly this role.

**Why `ament_cmake` is mandatory here:** `rosidl_generate_interfaces` is a CMake macro. There is no `setup.py` equivalent, so a pure-Python package cannot generate interfaces. Hence: interfaces in `ament_cmake`, nodes in `ament_python`.

> ⚠️ The material writes the type as `my_message/MyCustomSensor`. The canonical form is the three-part `my_message/msg/MyCustomSensor`. The CLI usually accepts both, but the three-part form is unambiguous — use it.

---

## Walkthrough 2 — Services

### Definition package

```bash
cd ~/ros_course_ws/src
ros2 pkg create my_service --build-type ament_cmake \
    --dependencies std_msgs rosidl_default_generators
cd my_service                 # ← DO NOT SKIP THIS
rm -r include src
mkdir srv && cd srv
gedit MultiplyTwoInts.srv
```

> ⚠️ The official solution runs `mkdir srv` **while still in `src/`**, creating `~/ros_course_ws/src/srv` instead of `~/ros_course_ws/src/my_service/srv`. Then `rosidl_generate_interfaces` cannot find the file and the build fails with an unhelpful message. `cd my_service` first.

`srv/MultiplyTwoInts.srv`:

```
int64 int_a
int64 int_b
---
int64 product
```

`CMakeLists.txt`, before `ament_package()`:

```cmake
rosidl_generate_interfaces(${PROJECT_NAME}
  "srv/MultiplyTwoInts.srv"
)
```

`package.xml`:

```xml
<member_of_group>rosidl_interface_packages</member_of_group>
```

```bash
cd ~/ros_course_ws && colcon build && source install/setup.bash
ros2 interface show my_service/srv/MultiplyTwoInts
```

### Server

```bash
cd ~/ros_course_ws/src
ros2 pkg create multiply_ints_service --build-type ament_python --dependencies rclpy my_service
cd multiply_ints_service/multiply_ints_service
gedit multiply_two_ints_server.py
```

```python
import rclpy
from rclpy.node import Node
from my_service.srv import MultiplyTwoInts


class MyServiceServer(Node):
    def __init__(self):
        super().__init__("MyMinimalServerNode")
        self.srv = self.create_service(
            MultiplyTwoInts, 'multiply_two_ints', self.multiply_two_ints)

    def multiply_two_ints(self, request, response):
        self.get_logger().info(
            f"Got a multiply request: {request.int_a} and {request.int_b}")
        response.product = request.int_a * request.int_b
        self.get_logger().info(f"The result is: {response.product}")
        return response                      # ← mandatory


def main(args=None):
    rclpy.init(args=args)
    rclpy.spin(MyServiceServer())
    rclpy.shutdown()


if __name__ == "__main__":
    main()
```

`setup.py`:

```python
entry_points={
    'console_scripts': [
        "multiply_two_ints_server = multiply_ints_service.multiply_two_ints_server:main",
    ],
},
```

> ⚠️ The official text has `cd ~/ros_cours_ws` — a typo, missing the `e` in `course`.

```bash
cd ~/ros_course_ws && colcon build --symlink-install && source install/setup.bash

# terminal 1
ros2 run multiply_ints_service multiply_two_ints_server

# terminal 2
ros2 service list
ros2 service call /multiply_two_ints my_service/srv/MultiplyTwoInts "{int_a: 10, int_b: 20}"
```
```
response:
my_service.srv.MultiplyTwoInts_Response(product=200)
```

**Note `--dependencies rclpy my_service`.** That produces a `<depend>my_service</depend>` in `package.xml`, which is how `colcon` learns to build `my_service` first. Dependency declaration is not paperwork — it is what makes the two-package split work.

### Client

```bash
cd ~/ros_course_ws/src/multiply_ints_service/multiply_ints_service
gedit multiply_two_ints_client.py
```

```python
import rclpy
from rclpy.node import Node
import random, time
from my_service.srv import MultiplyTwoInts


class MyNodeIsAClient(Node):
    def __init__(self):
        super().__init__("test_client")
        self.cli = self.create_client(MultiplyTwoInts, 'multiply_two_ints')
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')

    def call_service(self, int_a, int_b):
        request = MultiplyTwoInts.Request(int_a=int_a, int_b=int_b)
        self.get_logger().info(f"Calling service: {int_a=} {int_b=}")
        future_response = self.cli.call_async(request)
        rclpy.spin_until_future_complete(self, future=future_response)
        product = future_response.result().product
        self.get_logger().info(f"--- Result: {product}")
        return product


def main(args=None):
    rclpy.init(args=args)
    node = MyNodeIsAClient()
    for _ in range(5):
        node.call_service(random.randint(1, 99), random.randint(1, 99))
        time.sleep(2)
    rclpy.shutdown()


if __name__ == "__main__":
    main()
```

`setup.py`:
```python
"multiply_two_ints_client = multiply_ints_service.multiply_two_ints_client:main",
```

### ❓ "What happens if you start the client before the server?"

**Nothing bad — the client waits.** That is the entire purpose of this loop:

```python
while not self.cli.wait_for_service(timeout_sec=1.0):
    self.get_logger().info('service not available, waiting again...')
```

`wait_for_service(timeout_sec=1.0)` blocks up to one second and returns `True` if the service appeared, `False` otherwise. The loop retries indefinitely, logging once per second. The moment you start the server, DDS discovery connects them and the loop exits.

**Delete the loop and start the client first** and `call_async` returns a future that is never fulfilled — `spin_until_future_complete` hangs forever with no error. This is why the wait loop is idiomatic, not defensive padding: **in a distributed system you can never assume the other side is already up.** Node start order is not guaranteed, especially from a launch file. Your project's teaching node will need exactly this pattern when it connects to the mover action server.

Improvement for real code — bound the wait so the node fails loudly rather than hanging:

```python
if not self.cli.wait_for_service(timeout_sec=10.0):
    self.get_logger().error('Service unavailable after 10s, giving up.')
    raise RuntimeError('service not available')
```

### 💡 The `call()` deadlock — the one thing to remember about service clients

```python
# NEVER do this inside a callback:
response = self.cli.call(request)      # synchronous — DEADLOCK
```

`call()` blocks the calling thread until the response arrives. Inside a callback, the calling thread *is* the executor thread — the same thread that must process the incoming response. It cannot, because it is blocked. The node hangs permanently with no error message.

`call_async()` + `spin_until_future_complete()` is safe in `main()` (as above, outside any callback). Inside a callback, use `call_async()` + `future.add_done_callback(...)`, or a `MultiThreadedExecutor` with reentrant callback groups.

---

## Walkthrough 3 — Actions

### Definition package

```bash
mkdir -p ~/ros_course_ws/src && cd ~/ros_course_ws/src
ros2 pkg create fibonacci_interface --build-type ament_cmake \
    --dependencies std_msgs rosidl_default_generators
cd fibonacci_interface
rm -r include src
mkdir action && cd action
gedit Fibonacci.action
```

```
# Request (Goal)
int32 order
---
# Result
int32[] sequence
---
# Feedback
int32[] partial_sequence
```

`CMakeLists.txt`:
```cmake
rosidl_generate_interfaces(${PROJECT_NAME}
  "action/Fibonacci.action"
)
```
`package.xml`:
```xml
<member_of_group>rosidl_interface_packages</member_of_group>
```

```bash
cd ~/ros_course_ws && colcon build && source install/setup.bash
```

> ⚠️ The official text says `source install setup.bash` — missing the slash. It is `source install/setup.bash`.

### Stage 1 — Skeleton server

```bash
cd ~/ros_course_ws/src
ros2 pkg create fibonacci_action_implementation --build-type ament_python \
    --dependencies rclpy fibonacci_interface
cd fibonacci_action_implementation/fibonacci_action_implementation
gedit action_server.py
```

```python
import rclpy
from rclpy.action import ActionServer, GoalResponse
from rclpy.node import Node
import time

from fibonacci_interface.action import Fibonacci


class FibonacciActionServer(Node):
    def __init__(self):
        super().__init__('fibonacci_action_server')
        self._action_server = ActionServer(
            self, Fibonacci, 'fibonacci',
            goal_callback=self.goal_callback,
            execute_callback=self.execute_callback)

    def goal_callback(self, goal):
        if goal.order <= 1:
            self.get_logger().info(f"REJECT goal: order={goal.order}")
            return GoalResponse.REJECT
        self.get_logger().info(f"ACCEPT goal: order={goal.order}")
        return GoalResponse.ACCEPT

    def execute_callback(self, goal_handle):
        order = goal_handle.request.order
        self.get_logger().info(f'Received new goal... order={order}')
        return Fibonacci.Result()          # empty — deliberately incomplete


def main(args=None):
    rclpy.init(args=args)
    server = FibonacciActionServer()
    server.get_logger().info("Starting action server ...")
    rclpy.spin(server)


if __name__ == '__main__':
    main()
```

`setup.py`: `"action_server = fibonacci_action_implementation.action_server:main",`

```bash
cd ~/ros_course_ws && colcon build --symlink-install && source install/setup.bash
ros2 run fibonacci_action_implementation action_server
# other terminal:
ros2 action send_goal /fibonacci fibonacci_interface/action/Fibonacci "{order: 5}"
```

### ❓ Why the warning "Goal state not set, assuming aborted"?

Because `execute_callback` returned a result without ever declaring a terminal state. The action protocol requires the server to end every accepted goal in exactly one of **SUCCEEDED**, **ABORTED**, or **CANCELED**. Returning a result while the goal is still in EXECUTING leaves the state machine dangling, so `rclpy` warns and forces ABORTED to keep the protocol consistent.

You fix it by calling one of `goal_handle.succeed()`, `goal_handle.abort()`, or `goal_handle.canceled()` before returning. This is a genuine difference from services: a service has no state machine, only a request and a response. An action has a lifecycle, and you are responsible for terminating it.

### Stage 2 — Actual computation

```python
    def execute_callback(self, goal_handle):
        order = goal_handle.request.order
        result = Fibonacci.Result()
        self.get_logger().info(f'Start executing goal... order={order}')

        sequence = [0, 1]
        for i in range(1, order - 1):
            sequence = sequence + [sequence[i-1] + sequence[i]]

        goal_handle.succeed()                 # terminal state, at the END
        result.sequence = sequence
        self.get_logger().info(f"Result: sequence length {len(sequence)}")
        return result
```

> The course material calls `goal_handle.succeed()` **before** the loop. It works, but it declares the goal successful while the work is still running, and any feedback published afterwards belongs to an already-terminal goal. Succeed at the end.

**Verifying the loop bounds** — the indexing is subtle enough to be worth checking:

| `order` | `range(1, order-1)` | iterations | final `sequence` | length |
|---|---|---|---|---|
| 2 | `range(1,1)` | 0 | `[0, 1]` | 2 ✓ |
| 3 | `range(1,2)` | 1 | `[0, 1, 1]` | 3 ✓ |
| 5 | `range(1,4)` | 3 | `[0, 1, 1, 2, 3]` | 5 ✓ |
| 10 | `range(1,9)` | 8 | `[0,1,1,2,3,5,8,13,21,34]` | 10 ✓ |

The invariant holds: the result always has exactly `order` elements.

### ❓ "What happens for small orders? Especially 0, 1, 2?"

| `order` | What happens | Why |
|---|---|---|
| **0** | **Rejected** by `goal_callback` | `0 <= 1` → `GoalResponse.REJECT`. `execute_callback` never runs. The CLI prints "Goal was rejected." |
| **1** | **Rejected** | Same branch. |
| **2** | **Accepted**, returns `[0, 1]` instantly | `range(1, 1)` is empty, so zero iterations. The seed list is already the answer. |
| **3** | Accepted, returns `[0, 1, 1]` | One iteration. |

The design point: `goal_callback` is the **admission check**. It runs before any work and is where you reject nonsense cheaply. Here `order <= 1` is rejected because the algorithm seeds with two elements and cannot produce a shorter sequence — the code would otherwise return a list longer than requested. In your project's mover node, this is exactly where an unreachable pose gets rejected before MoveIt wastes time planning.

Note that a **rejected** goal is not a failed goal. The client's `goal_response_callback` sees `accepted == False` and can react sensibly. That distinction does not exist for services.

### ❓ "What happens if you set `{order: 50}` and why?"

Two separate things go wrong, and both are instructive.

**1. It takes about 2.5 minutes.** With `time.sleep(3)` in the loop (Stage 3 below), `order=50` means 48 iterations × 3 s ≈ 144 s. The CLI just sits there. That is not a bug — it is exactly the scenario actions exist for. With a *service* you would be blocked for 144 seconds with no progress and no way out. With an action you get feedback throughout and can cancel.

**2. It crashes with an `int32` overflow — this is the real answer.** The action definition declares `int32[] sequence`. The range of a signed 32-bit integer is −2 147 483 648 … 2 147 483 647. Fibonacci numbers cross that boundary between F(46) and F(47):

```
F(46) = 1 836 311 903   ✓ fits in int32
F(47) = 2 971 215 073   ✗ exceeds 2 147 483 647
```

A sequence of 50 elements runs from F(0) to F(49), so it contains F(47), F(48), and F(49). When `rclpy` assigns that list to the `int32[]` field it validates every element and raises:

```
AssertionError: The 'sequence' field must be an array of integers in [-2147483648, 2147483647]
```

The exception propagates out of `execute_callback`, the goal ends up **ABORTED**, and the client gets no result. With the Stage 3 feedback version it fails earlier — around iteration 46, roughly 138 s in — because `feedback.partial_sequence` is assigned first.

Empirically, the largest order that works is **47** (elements F(0)…F(46), the last still inside int32). From 48 upward it aborts.

**The lesson:** an interface definition is a contract with hard limits, and Python's arbitrary-precision integers hide those limits right up until the message boundary. In the project this is the same class of bug as putting a millimetre value into a field the rest of the system reads as metres. Fixes: use `int64[]`, or `float64[]`, or bound the order in `goal_callback`:

```python
    def goal_callback(self, goal):
        if goal.order <= 1:
            return GoalResponse.REJECT
        if goal.order > 47:                       # F(47) overflows int32
            self.get_logger().warn(f"REJECT: order {goal.order} would overflow int32")
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT
```

That is a small, concrete instance of the "robustness" criterion the project is graded on: validate inputs at the boundary rather than discovering the limit as a crash.

### Stage 3 — Feedback

```python
    def execute_callback(self, goal_handle):
        order = goal_handle.request.order
        result   = Fibonacci.Result()
        feedback = Fibonacci.Feedback()
        self.get_logger().info(f'Start executing goal... order={order}')

        sequence = [0, 1]
        for i in range(1, order - 1):
            time.sleep(3)                                   # simulate slow work
            sequence = sequence + [sequence[i-1] + sequence[i]]
            self.get_logger().info(
                f"Feedback: partial sequence length {len(sequence)}")
            feedback.partial_sequence = sequence
            goal_handle.publish_feedback(feedback)

        goal_handle.succeed()
        result.sequence = sequence
        return result
```

```bash
ros2 action send_goal /fibonacci fibonacci_interface/action/Fibonacci "{order: 5}" --feedback
```

Without `--feedback` the CLI shows only the final result; with it you see each partial sequence as it is produced. **This is the entire justification for actions over services** — a service could compute this, but you would sit blind for 12 seconds and could not abort.

> 💡 **Under `rclpy.spin()` (single-threaded), that `time.sleep(3)` blocks the whole node.** Feedback still publishes (it is a direct call), but a cancel request arriving during the sleep is not processed until the sleep ends. To make cancellation actually responsive you need a `MultiThreadedExecutor` plus a `ReentrantCallbackGroup`, a `cancel_callback` returning `CancelResponse.ACCEPT`, and a `goal_handle.is_cancel_requested` check inside the loop. Worth implementing in your project's mover node — an unstoppable robot arm is a safety issue, not a code-style issue.

### Stage 4 — Action client

```bash
cd ~/ros_course_ws/src/fibonacci_action_implementation/fibonacci_action_implementation
touch action_client.py
```

```python
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rcl_interfaces.msg import ParameterDescriptor

from fibonacci_interface.action import Fibonacci


class FibonacciActionClient(Node):
    def __init__(self):
        super().__init__('fibonacci_action_client')
        self._action_client = ActionClient(self, Fibonacci, 'fibonacci')

        self.param_order = self.declare_parameter(
            'my_order_param', 3,
            ParameterDescriptor(description="Order of fibonacci sequence")).value

        while not self._action_client.server_is_ready():
            self._action_client.wait_for_server(timeout_sec=1)
        self.get_logger().info("Found action server!")

    def send_goal(self):
        goal_msg = Fibonacci.Goal()
        goal_msg.order = self.param_order
        async_request = self._action_client.send_goal_async(
            goal_msg, self.feedback_callback)          # register feedback here
        async_request.add_done_callback(self.goal_response_callback)
        return async_request

    def goal_response_callback(self, future):
        self.goal_handle = future.result()
        if not self.goal_handle.accepted:
            self.get_logger().info('Goal rejected :(')
            rclpy.shutdown()
            return
        self.get_logger().info('Goal accepted :)')
        result_future = self.goal_handle.get_result_async()
        result_future.add_done_callback(self.get_result_callback)

    def feedback_callback(self, feedback_msg):
        partial = list(feedback_msg.feedback.partial_sequence)
        self.get_logger().info(f'Received feedback: {partial}')

    def get_result_callback(self, future):
        sequence = list(future.result().result.sequence)
        self.get_logger().info(f'Result: {sequence}')
        rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    action_client = FibonacciActionClient()
    action_client.send_goal()
    rclpy.spin(action_client)


if __name__ == '__main__':
    main()
```

`setup.py`: `"action_client = fibonacci_action_implementation.action_client:main",`

```bash
colcon build --symlink-install && source install/setup.bash
ros2 run fibonacci_action_implementation action_client --ros-args -p my_order_param:=10
```

Expected output:
```
[INFO] [fibonacci_action_client]: Found action server!
[INFO] [fibonacci_action_client]: Goal accepted :)
[INFO] [fibonacci_action_client]: Received feedback: [0, 1, 1]
[INFO] [fibonacci_action_client]: Received feedback: [0, 1, 1, 2]
...
[INFO] [fibonacci_action_client]: Result: [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
```

**Reading the callback chain.** Nothing blocks; each step registers a continuation:

```
main()
  └─ send_goal()
       └─ send_goal_async()  ──async──> goal_response_callback(future)
                                          │  accepted?  no → shutdown
                                          │             yes ↓
                                          └─ get_result_async() ──async──> get_result_callback(future)
                                                                              └─ log result, shutdown
       feedback_callback(msg)  ← fires repeatedly and independently throughout
```

Two details that trip people:

- **`future.result().result`** in `get_result_callback`. The outer `.result()` unwraps the *future*; the inner `.result` is the action's Result field. Two different meanings of the same word, side by side.
- **`list(...)`** around the sequence. `rclpy` returns `int32[]` as a `numpy.ndarray`, which prints unhelpfully. `list()` makes it readable.

The parameter demonstrates the point of §3.5 in the concept guide: the same executable produces a different order without touching a line of code.

---

# Summary — what the week actually taught

By the end of Tuesday you have used all four ROS 2 communication primitives and the two structural ones:

| Primitive | Exercise | Where it reappears in the project |
|---|---|---|
| **Package / workspace** | Ex 01 | Every task |
| **Node** | Ex 02 | Every task |
| **Launch file** | Ex 02, 03, 04, 06 | Tasks 2, 3, 4, 7 — explicitly graded |
| **Topic + publisher** | Ex 03 | Camera images (Task 2) |
| **Subscriber** | Ex 04 | Image/tf consumption (Tasks 3, 6) |
| **RViz** | Ex 05 | Tasks 1, 2, 3, 4 |
| **URDF + tf** | Ex 06 | Tasks 1, 4, 6 — the whole coordinate story |
| **Custom message** | Tue 1 | `welding_robot_msgs` |
| **Service** | Tue 2 | MoveIt internals; your own config services |
| **Action** | Tue 3 | Task 5 — the mover node, directly |
| **Parameter** | Tue 3 | Tasks 2, 3, 7 — explicitly graded |

The project is not new material. It is these eleven things, assembled, with real hardware attached.
