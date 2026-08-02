# ROS 2 Course — Complete Study Guide

**Course:** ROS 2 (Jazzy Jalisco) — Institute for Mechanism Theory, Machine Dynamics and Robotics (IGMR), RWTH Aachen University
**Target platform:** Ubuntu 24.04 + ROS 2 Jazzy, Python (`rclpy`)
**Scope:** Monday (file structure & communication) · Tuesday (interfaces, services, actions) · Wed–Fri (welding project)

This guide comes in four parts:

| File | Contents |
|---|---|
| **ROS2_Course_Study_Guide.md** (this file) | Foundations, every concept explained in depth, mapped to the slide decks |
| **ROS2_Exercise_Solutions.md** | Every exercise solved and explained, including the open questions |
| **ROS2_Welding_Project_Guide.md** | Project Tasks 0–7: MoveIt, camera calibration, AprilTags, tf2 in practice |
| **ROS2_Errata_and_Reference.md** | Bugs in the course material, command cheat sheet, external resource map |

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

## 0. Map of the course material

Your archive contains 32 files. Here is what each one is and what concept it carries.

### `01-basics/01_Monday/` — lectures + exercise solutions

| File | Format | Concepts |
|---|---|---|
| `01_Introduction/01_Introduction.pdf` | 15 slides | Course structure, Linux basics, what ROS 2 is (middleware, not an OS) |
| `02_Packages_Workspace/02_packages_workspaces.pptx/.pdf` | 6 slides | Packages, colcon workspace, `colcon build`, sourcing |
| `03_Nodes-Parameters-Launchfiles/…pptx/.pdf` | 11 slides | Nodes, `rclpy` node lifecycle, launch files, `setup.py` |
| `04_topics_messages_publisher/…pptx/.pdf` | 13 slides | Topics, message types, publishers, timers, introspection |
| `05_subscriber/05_Subscriber.pptx/.pdf` | 8 slides | Subscribers, callbacks, node graphs, `rqt_graph` |
| `06_RViz/06_RVIZ.pptx/.pdf` | 6 slides | RViz panels; "RViz is not a simulator" |
| `07_URDF/07_URDF.pptx/.pdf` | 14 slides | URDF links/joints, `robot_state_publisher`, tf, launch composition |
| `01_Monday_Exercise01…06_SolutionSteps.md/.pdf` | 5 files | Official solution steps for exercises 1, 2, 3, 4, 6 |

Note: there is **no** solution file for Exercise 05 — that is the RViz exploration exercise, which has no fixed answer. I have written one anyway (see the solutions file).

### `01-basics/02_Tuesday/` — self-study documents

| File | Concepts |
|---|---|
| `01-ROS2-Custom-Messages.md/.pdf` | `.msg` files, `rosidl`, `ament_cmake` vs `ament_python` build types |
| `02-ROS2-Services.md/.pdf` | `.srv` files, service server, service client, `package.xml`/`CMakeLists.txt`/`setup.py` roles |
| `03-ROS2-Actions.md/.pdf` | `.action` files, action server, goal/result/feedback, action client, node parameters |

### `02-ros-project/` — the Wed–Fri project

| File | Contents |
|---|---|
| `ros_project.pdf` | 14 pages, Tasks 0–7: UR5 welding application with AprilTag-guided path teaching |
| `ROS Cheat Sheet.pdf` | One-page command reference |
| `robot-welding-example.mp4` | 9 MB demo video of the target result — **this is the only video in the course** |

There are **no book chapters in the archive**. I have mapped every concept to published books and official documentation in `ROS2_Errata_and_Reference.md` so the "book chapter" column you were expecting actually exists.

### The week at a glance

```
Monday          Tuesday          Wednesday      Thursday       Friday
──────────────  ───────────────  ─────────────  ─────────────  ──────────────
File structure  Actions          Project        Project        Project
Communication   Services         Part 1         Part 2         Completion
                                                               + presentation
```

---

# Part I — Foundations

Everything on Monday assumes these ideas. If the week felt like memorising commands, this part is the reason why: the commands only make sense once you see the machine underneath them.

## 1.1 What ROS 2 actually is

The introduction deck says it in negative form — *not a program, not an OS, not a programming language* — and then gives the positive form: **ROS 2 is middleware**.

Concretely, ROS 2 is three things bundled together:

1. **A communication standard.** A wire protocol and a set of conventions so that a program written by a Japanese camera manufacturer and a program written by you can exchange a point cloud without either party knowing the other exists.
2. **A set of client libraries.** `rclpy` (Python) and `rclcpp` (C++) let you use that communication standard in a few lines instead of writing socket code.
3. **A build/packaging convention plus an enormous ecosystem.** `ros-jazzy-<something>` packages you install with `apt` and immediately use. In the project you use exactly this: `usb_cam`, `apriltag_ros`, the UR driver, MoveIt 2. You write glue, not drivers.

The pitch that makes this worth learning: a robot application is naturally many concurrent processes — one reading a camera at 30 Hz, one doing inverse kinematics, one talking to a motor bus at 1 kHz. Writing that as one program means every component must be recompiled and restarted together, and a crash in the vision code kills the motor loop. ROS 2 makes each of those a separate OS process (a **node**) with a standard way to talk. You can kill one, restart it, replace it with a simulator, or run it on a different computer — and nothing else notices.

**Why this matters for your grade:** the project brief explicitly evaluates "Using ROS-like features like launch file with arguments: You want to implement some arguments in your launch file for reusability." That criterion is testing whether you understood this decomposition or just wrote one big script.

> 📍 **In the material:** `01_Introduction.pdf` slides 8–9 (the "not a program / not an OS / not a programming language" slide).

## 1.2 Two views of a ROS 2 system

This is the single most useful mental model, and the course material presents it implicitly across decks 02 and 03 without ever naming it. Martín Rico's book names it explicitly and it is worth adopting.

**The Computation Graph — the system at runtime.** Nodes (processes) connected by topics, services, and actions. This is what `ros2 node list`, `ros2 topic list`, and `rqt_graph` show you. It exists only while things are running. It is dynamic: start a node and the graph grows; Ctrl+C and it shrinks.

**The Workspace — the system at rest.** Directories, packages, source files, `package.xml`, `setup.py`, the `build/`, `install/`, and `log/` folders. This is what `ls` and `colcon build` operate on. It exists on disk whether or not anything is running.

Almost every beginner confusion is a confusion between these two views:

- *"I created the node file but `ros2 run` can't find it"* → you changed the workspace but did not build, so the install space (which is what `ros2 run` searches) is stale.
- *"`ros2 node list` shows nothing"* → you are looking at the computation graph, but you never started anything.
- *"The node name in `ros2 node list` isn't the filename"* → filename is workspace-view; node name is graph-view; they are set in completely different places and need not match. More on this in §2.6.

Hold these apart and the whole week clicks into place.

## 1.3 The layer that actually moves bytes: DDS and the RMW

The decks never open this box. You need it, because two of the most common "nothing happens and there is no error message" failures live here.

Under `rclpy`/`rclcpp` sits **`rcl`** (a C library with the common logic), and under that sits the **RMW** (ROS MiddleWare interface), a thin abstraction over an actual **DDS** implementation. Jazzy defaults to **Fast DDS** (`rmw_fastrtps_cpp`); Cyclone DDS is the common alternative.

```
your Python node
      │
   rclpy            ← Python client library
      │
    rcl             ← common C client library
      │
    rmw             ← middleware abstraction interface
      │
   Fast DDS / Cyclone DDS   ← actual pub/sub implementation
      │
   UDP on the network
```

Two consequences that will bite you:

**Discovery is peer-to-peer and automatic.** ROS 1 had a central `roscore`/master; ROS 2 has none. Nodes multicast "here I am, I publish `/counter` as `Int32`" and everyone who cares connects directly. That is why you never start a master in this course, why nodes on two laptops on the same LAN find each other with zero configuration — and why, in a shared lab, *your* `/cmd_vel` can reach *someone else's* robot. The fix is `export ROS_DOMAIN_ID=<0..101>`; nodes only see nodes with the same domain ID. **Set this before the project days if you are working in a room with other groups.**

**QoS mismatches fail silently.** See next section.

## 1.4 QoS — the "10" you have been typing without knowing what it is

Every publisher and subscription in the course code ends with a number:

```python
self.pub = self.create_publisher(Int32, "/counter", 10)
self.sub = self.create_subscription(Int32, "/counter", self.callback, 10)
```

That `10` is shorthand for a **Quality of Service profile** with `depth=10`, i.e. "keep the last 10 messages in the queue." The full profile has several more knobs; the ones that matter:

| Policy | Options | Default (that `10`) | Meaning |
|---|---|---|---|
| **History** | KEEP_LAST(n) / KEEP_ALL | KEEP_LAST(10) | How many old messages to buffer |
| **Reliability** | RELIABLE / BEST_EFFORT | RELIABLE | Retransmit until delivered, or fire and forget |
| **Durability** | VOLATILE / TRANSIENT_LOCAL | VOLATILE | Do late-joining subscribers get the last message? |
| **Liveliness / Deadline** | — | permissive | Failure detection; rarely touched in this course |

**The rule that causes silent failures: a subscription only connects to a publisher if their QoS profiles are *compatible*.** Compatibility is one-directional — the subscriber's demand must be no stricter than the publisher's offer.

- Publisher BEST_EFFORT + subscriber RELIABLE → **no connection, no error**. `ros2 topic list` shows the topic, `ros2 topic echo` shows nothing, and you lose an hour.
- Publisher RELIABLE + subscriber BEST_EFFORT → fine.

Where this appears in your project: camera drivers publish images with the **sensor data** profile (BEST_EFFORT, depth 5) because dropping a frame beats stalling a pipeline. If you write a subscriber to `/image_raw` with plain `10`, you will receive nothing. Use:

```python
from rclpy.qos import qos_profile_sensor_data
self.sub = self.create_subscription(Image, "/image_raw", self.cb, qos_profile_sensor_data)
```

Diagnose with `ros2 topic info /image_raw --verbose`, which prints both endpoints' QoS.

`TRANSIENT_LOCAL` is the "latched topic" from ROS 1: the publisher keeps the last message and hands it to anyone who subscribes later. `/robot_description` (URDF) and `/tf_static` use it — which is why RViz can start *after* `robot_state_publisher` and still get the model.

> 📍 **In the material:** Deck 04 slide 3 line 6, Deck 05 slide 2 line 5 — the argument is shown but never explained.

## 1.5 The environment: underlay, overlay, and why you keep typing `source`

This is the second-biggest source of lost time in the course, and Deck 02 slide 5 covers only the mechanics.

ROS 2 finds things through **environment variables**, chiefly `AMENT_PREFIX_PATH`, `PYTHONPATH`, `PATH`, and `LD_LIBRARY_PATH`. A `setup.bash` script is nothing more than a program that prepends paths to those variables in *the current shell*.

Two layers:

```bash
source /opt/ros/jazzy/setup.bash                 # UNDERLAY: the ROS 2 installation itself
source ~/course_workspace/install/setup.bash     # OVERLAY: your workspace, layered on top
```

Rules that follow directly from "it's just environment variables":

1. **Per-terminal.** Environment variables do not cross process boundaries. Every new terminal starts fresh. This is why exercises keep saying "in a new terminal, source the workspace."
2. **Order matters, and the overlay wins.** If your workspace contains a package with the same name as an installed one, the overlay shadows it. Useful (patch a system package by cloning it into `src/`) and dangerous (stale copy silently overrides the good one).
3. **`install/setup.bash` chains; `install/local_setup.bash` does not.** The full `setup.bash` records which underlay was active at build time and sources it for you. So `source install/setup.bash` alone is usually enough.
4. **Sourcing an overlay built against a *different* underlay is undefined behaviour.** Build the workspace in a terminal where only `/opt/ros/jazzy` is sourced. "It worked yesterday and today it doesn't" is almost always this.
5. **Never `source` a workspace and then `colcon build` it in the same terminal** if you can avoid it — the overlay can shadow packages it is currently rebuilding. Build in a clean terminal; source in the working terminals.

The convenience move — put `source /opt/ros/jazzy/setup.bash` in your `~/.bashrc` but **not** your workspace, so you consciously choose which workspace each terminal belongs to.

> 📍 **In the material:** Deck 02 slide 5; `ROS Cheat Sheet.pdf`, "ROS Workspace" block.

## 1.6 Linux and terminal essentials

The introduction deck gives six commands. Here is the set you actually need for the week:

```bash
pwd                     # where am I
ls / ls -la             # what's here (-la: all, long)
cd <path> / cd .. / cd ~ # move; .. = parent, ~ = home
mkdir <d> / mkdir -p a/b/c  # create dir; -p creates parents
cp -r <src> <dst>       # copy; -r for directories
rm -rf <d>              # delete recursively — no undo, check twice
gedit <file> &          # GUI editor; & = don't block the terminal
code .                  # open VSCode in this folder (project days)
tree -L 3               # visualise structure (sudo apt install tree)
[Tab]                   # autocomplete — works on ros2 subcommands too
[Ctrl+C]                # stop the foreground process (how you kill nodes)
[Ctrl+Shift+T]          # new terminal tab
```

Two habits worth forming now:

- **Terminator** (mentioned in the project brief) splits one window into a grid — with `Ctrl+Shift+O` / `Ctrl+Shift+E`. You will routinely need 4–6 simultaneous terminals during the project. Learn it Monday, not Wednesday.
- **Tab completion works on ROS 2 too**: `ros2 run my_p<Tab>` completes package names, and completes executable names after that. If completion *fails*, that is diagnostic information — you have not sourced, or not built.

> 📍 **In the material:** `01_Introduction.pdf` slides 6–7; `ROS Cheat Sheet.pdf`, "Linux Commands".

## 1.7 ROS 1 vs ROS 2 — read this before you copy any code from the slides

**The course material contains ROS 1 code and ROS 1 commands in several places.** These are leftovers from the older version of the course. If you copy them, they will not run. Full list in the errata file; here is the translation table so you can recognise them on sight:

| ROS 1 (do not use) | ROS 2 (correct) |
|---|---|
| `import rospy` | `import rclpy` |
| `rospy.init_node("name")` | `rclpy.init()` + `Node("name")` |
| `rospy.Publisher(topic, T, queue_size=1)` | `node.create_publisher(T, topic, 10)` |
| `rospy.Subscriber(topic, T, cb)` | `node.create_subscription(T, topic, cb, 10)` |
| `rospy.spin()` | `rclpy.spin(node)` |
| `devel/setup.bash` | `install/setup.bash` |
| `catkin_make` / `catkin build` | `colcon build` |
| `rosrun pkg node.py` | `ros2 run pkg <entry_point_name>` |
| `roslaunch pkg file.launch` | `ros2 launch pkg file.launch.xml` |
| deps `roscpp`, `rospy`, `message_generation` | `rclcpp`, `rclpy`, `rosidl_default_generators` |
| central `roscore` master | no master; DDS discovery |

Structural differences that matter this week:

- **No master.** Nothing to start first; nodes discover each other.
- **Executable ≠ file.** In ROS 1 you ran a `.py` file directly and needed `chmod +x`. In ROS 2 (`ament_python`) you run a **console entry point** declared in `setup.py`. `chmod +x` is not needed and the `.py` extension is not part of the command.
- **Interfaces are generated by `ament_cmake` only.** `.msg`, `.srv`, `.action` files cannot be built by a pure-Python package. This is why Tuesday always uses two packages.
- **Actions are first class.** In ROS 1 actions were a library on top of topics; in ROS 2 they are a built-in primitive with `ros2 action` CLI support.

---

# Part II — Monday: file structure and communication

## 2.1 Packages

**Definition.** A package is the unit of ROS 2 software: the smallest thing that can be built, installed, and depended upon. Every ROS 2 program lives in some package.

A package is a directory containing, at minimum, a `package.xml`. What else it contains depends on its **build type**:

```
ament_python                        ament_cmake
────────────────                    ───────────────
my_pkg/                             my_pkg/
├── package.xml   ← manifest        ├── package.xml    ← manifest
├── setup.py      ← build config    ├── CMakeLists.txt ← build config
├── setup.cfg     ← install paths   ├── include/
├── resource/my_pkg  ← marker file  ├── src/
├── my_pkg/          ← python module└── msg/ srv/ action/
│   └── __init__.py
└── test/
```

**`package.xml`** is the manifest: name, version, maintainer, licence, and — the part that does real work — dependencies. `colcon` reads every `package.xml` in the workspace to compute a build order, and `rosdep` reads them to install system dependencies. If a dependency is missing here, things may still build on your laptop (because the package is installed globally) and then fail on a teammate's machine. Keeping it honest is not bureaucracy.

**`setup.py`** (Python) / **`CMakeLists.txt`** (CMake) is the build recipe: what gets installed and where.

**Creating one:**

```bash
ros2 pkg create <name> --build-type ament_python --dependencies rclpy std_msgs
ros2 pkg create <name> --build-type ament_cmake  --dependencies rclcpp std_msgs
```

`--dependencies` only pre-fills `package.xml`; you can always edit it later by hand, and you must when you add a dependency mid-project.

**Finding one:** `ros2 pkg prefix <name>` prints the install prefix; `ros2 pkg list` lists everything visible. If `prefix` says "Package not found", you either did not build or did not source — that is precisely the point Exercise 01 is making.

> ⚠️ Deck 02 slide 2 shows `ros2 find prefix <package_name>`. That command does not exist. It is `ros2 pkg prefix <package_name>`.

**Naming convention worth following:** packages that only hold interface definitions end in `_msgs` or `_interfaces` (`welding_robot_msgs` in your project); packages that hold a robot model end in `_description` (`given_robot_description`, `my_robot_description`). Deck 07 slide 3 points this out.

> 📍 **In the material:** Deck 02 = `01-basics/01_Monday/02_Packages_Workspace/02_packages_workspaces.pdf`, slides 1–2; Exercise 01.

## 2.2 Workspaces and colcon

**Definition.** A workspace is a directory whose `src/` subfolder contains packages you want to build together.

```
course_workspace/
├── src/       ← YOU create this and put packages here. The only folder you edit.
├── build/     ← colcon scratch space (intermediate objects)
├── install/   ← the result: what ros2 run/launch actually executes
└── log/       ← build and run logs
```

Only `src/` is precious. `build/`, `install/`, and `log/` are generated and can always be deleted — `rm -rf build install log` is the standard "turn it off and on again" for ROS 2, and it fixes a surprising number of problems.

**The build:**

```bash
cd ~/course_workspace   # must be the workspace root, NOT src/
colcon build
```

What `colcon build` does, in order:
1. Scans `src/` recursively for packages (anything with a `package.xml`).
2. Reads the dependency tags to compute a **topological build order** — if `multiply_ints_service` depends on `my_service`, the interface package builds first. This is why Tuesday's two-package split works without you doing anything.
3. Builds each package with its own build type's tooling.
4. Installs the results into `install/`.

Options you will actually use:

```bash
colcon build --symlink-install        # symlink instead of copy — see below
colcon build --packages-select my_pkg # rebuild one package only (fast)
colcon build --packages-up-to my_pkg  # that package and its dependencies
colcon build --continue-on-error      # keep going after a failure
```

**`--symlink-install` is the single most useful flag in this course.** Normally `colcon build` *copies* your Python files into `install/`. Since `ros2 run` executes the copy, editing the source has no effect until you rebuild. With `--symlink-install`, `install/` contains symlinks to your source files, so saving the file *is* the deploy step. Python edits take effect on the next `ros2 run` with no rebuild at all.

Caveats that catch people: you still must rebuild when you **add a new file**, **change `setup.py`** (new entry point, new data_files), or **change an interface definition**. And do not mix — if a workspace was built without symlinks, `rm -rf build install log` before switching.

> 📍 **In the material:** Deck 02 slides 3–5; the note at the end of `01_Monday_Exercise02_SolutionSteps.md` — which is the best paragraph in the whole exercise set and easy to miss.

## 2.3 Nodes

**Definition.** A node is a process that participates in the ROS 2 graph. Deck 03 puts it bluntly: "ROS 2 nodes are basically just executables."

The design intent is one node = one responsibility. Deck 05 slide 3 gives the canonical example, and it is worth reading carefully because it is the shape of your entire project:

```
Laser Scanner ──/scan──> [Node 1] ──/distance──> [Node 2] ──/cmd_vel──> Motor Control
                          converts raw           decides velocity
                          scan to distances      from distance
```

Three nodes, three jobs. Swap the laser for a simulator and Nodes 1–3 do not change. Swap the velocity policy and the perception is untouched. That is the whole argument for ROS.

Your project graph has the same shape:

```
usb_cam ──/image_raw──> apriltag_ros ──/tf──> teaching_node ──action──> ur_mover ──> MoveIt/robot
```

**Minimal node (Deck 03 slide 9):**

```python
import rclpy
from rclpy.node import Node

def main(args=None):
    rclpy.init(args=args)                 # start ROS 2 communications for this process
    node = Node("uniqueNodeName")         # the graph-visible name
    node.get_logger().info("Hello World!")# log once
    rclpy.spin(node)                      # hand control to the executor; blocks
    node.destroy_node()                   # optional; releases resources
    rclpy.shutdown()                      # tear down communications

if __name__ == "__main__":
    main()
```

**The class-based form** (used from Deck 04 onward, and the one you should always use) inherits from `Node`, which gives `self.create_publisher`, `self.create_timer`, `self.get_logger()`, and friends:

```python
class MyNode(Node):
    def __init__(self):
        super().__init__("my_node_name")   # <- graph name set here
        # create publishers/subscriptions/timers/services here
```

**Why `rclpy.spin()` exists.** Without it `main()` returns and the process exits — subscriptions and timers never fire. `spin()` runs an **executor**: a loop that waits for work (a message arrived, a timer expired, a service was called) and dispatches it to your callback. Everything reactive in ROS 2 happens inside `spin`.

**The single-threaded executor is the default, and it has teeth.** `rclpy.spin(node)` runs one callback at a time to completion. If a callback blocks — `time.sleep(3)`, a slow `cv2` call, a `while` loop — *nothing else in that node runs*: no other subscriptions, no timers, no service responses. You will meet this in the Fibonacci action exercise and again in the project. The escape hatch:

```python
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import ReentrantCallbackGroup

executor = MultiThreadedExecutor()
executor.add_node(node)
executor.spin()
```
combined with passing `callback_group=ReentrantCallbackGroup()` to the callbacks that must run concurrently. Default callback groups are *mutually exclusive*, so a `ReentrantCallbackGroup` is what actually permits overlap.

**Introspection:**

```bash
ros2 node list                 # names of all running nodes
ros2 node info /my_node_name   # its publishers, subscriptions, services, actions
```

The point of `ros2 node info` is that you can understand a stranger's node — every interface it exposes — without reading a line of its source. That is a genuinely powerful property of the architecture, and it is how you will handle `usb_cam` and `apriltag_ros` in the project.

> 📍 **In the material:** Deck 03 slides 2–3, 9; Exercise 02.

## 2.4 Timers and periodic work

```python
self.timer = self.create_timer(1.0, self.publish_counter_msg)
```

First argument is the **period in seconds**, not a frequency. So:

- `create_timer(1.0, cb)` → 1 Hz
- `create_timer(2.0, cb)` → 0.5 Hz
- `create_timer(0.1, cb)` → 10 Hz

> ⚠️ Deck 04 Task 3.2 asks for a publisher at **1 Hz** but the model solution (Deck 04 slide 11 and the exercise `.md`) uses `create_timer(2.0, ...)`, which is 0.5 Hz. Both cannot be right. See the solutions file.

Assign the timer to `self.` — a timer that is only a local variable can be garbage-collected and will stop firing. Same for publishers and subscriptions. This is a real and confusing bug class in `rclpy`.

Timers are driven by the executor, so a timer callback that takes longer than its period will not "catch up" — it just runs late.

## 2.5 Launch files

**The problem.** Your project ends with roughly seven nodes. Starting them by hand means seven terminals, in the right order, with the right parameters, every time. Launch files reduce that to one command.

**A launch file does much more than "start nodes":** it sets parameters, remaps names, applies namespaces, includes other launch files, and takes arguments. The last two are what make a launch file *reusable* — and the project brief grades you on it explicitly.

ROS 2 supports three launch formats: **Python** (`.launch.py`, most powerful), **XML** (`.launch.xml`), and **YAML**. **This course uses XML throughout.**

**Minimal (Deck 03 slide 10):**

```xml
<launch>
  <node pkg="my_printer_package" exec="my_node"/>
</launch>
```

**`exec` is the trap.** It is neither the filename nor the node name — it is the **console entry point name declared in `setup.py`**. Three different names are in play and beginners assume they are one:

| Name | Where it is set | Example |
|---|---|---|
| **File name** | filesystem | `printer_node.py` |
| **Executable name** (`exec`) | `setup.py` → `entry_points` | `my_node` |
| **Node name** (graph) | `super().__init__("...")` in code | `my_node_name` |

`ros2 run <pkg> <exec>` and `<node exec="...">` both use the middle one. `ros2 node list` shows the right-hand one. Make them consistent in your own code — the course material does not, and that is a large part of why the exercises feel confusing.

**Full node tag:**

```xml
<launch>
  <node pkg="pkg_name" exec="entry_point" name="override_node_name"
        namespace="/robot1" output="screen">
    <param name="my_param" value="42"/>
    <remap from="/cmd_vel" to="/robot1/cmd_vel"/>
  </node>
</launch>
```

- `output="screen"` — **add this always.** Without it, `get_logger()` output may not appear in your terminal, and you will think the node is dead when it is fine.
- `name=` overrides the node name from code — the mechanism that lets you run the same executable twice without a name collision.
- `namespace=` prefixes every topic/service the node uses. Two identical robots, zero code changes.
- `<remap>` rewires a topic name from outside the code. Your project uses this in Task 3: `apriltag_node` listens on `image_rect`, your camera publishes `image_raw`, so you remap rather than patch someone else's package.

**Arguments and includes — the graded part:**

```xml
<launch>
  <arg name="sim" default="true"/>
  <arg name="launch_rviz" default="true"/>
  <arg name="camera_id" default="/dev/video0"/>

  <include file="$(find-pkg-share my_camera_pkg)/launch/camera.launch.xml">
    <arg name="video_device" value="$(var camera_id)"/>
  </include>

  <node pkg="rviz2" exec="rviz2" name="rviz2"
        args="-d $(find-pkg-share my_pkg)/config/my.rviz"
        if="$(var launch_rviz)"/>
</launch>
```

Substitutions: `$(var name)` reads an argument, `$(find-pkg-share pkg)` resolves to a package's installed `share/` directory, `$(eval '...')` evaluates Python. `if=` / `unless=` conditionally include an element. That set is enough for the entire project.

**Getting launch files installed.** A launch file in your source tree is invisible to `ros2 launch` until it is copied into the install space. That is what this `setup.py` line does:

```python
data_files=[
    ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    (os.path.join('share', package_name, 'launch'), glob('launch/**')),   # ← this one
],
```

Each tuple is `(destination_relative_to_install_prefix, [list_of_source_files])`. `glob('launch/**')` expands to every file in `launch/`. Forgetting this line — or forgetting to rebuild after adding it — produces "launch file not found" while the file is plainly sitting there. It is the number-one launch file error in this course.

**File naming.** The material uses `.launch`. The canonical ROS 2 name is `.launch.xml`. Plain `.launch` happens to work because `ros2 launch` falls back to trying every registered parser when the extension is unknown, but `.launch.xml` gives you correct syntax highlighting and much better error messages. Use the canonical form in the project.

> 📍 **In the material:** Deck 03 slides 4, 10, 11; Deck 07 slides 10–13 (a genuinely instructive real launch file); project Tasks 2, 3, 4, 7.

## 2.6 `setup.py` dissected

Two blocks matter, and both are edited in nearly every exercise.

```python
from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'my_printer_package'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        # 1. marker so the ament index can find this package
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        # 2. the manifest
        ('share/' + package_name, ['package.xml']),
        # 3. YOUR non-python files: launch, urdf, config, meshes, rviz
        (os.path.join('share', package_name, 'launch'), glob('launch/**')),
        (os.path.join('share', package_name, 'urdf'),   glob('urdf/*')),
        (os.path.join('share', package_name, 'config'), glob('config/*')),
    ],
    install_requires=['setuptools'],
    entry_points={
        'console_scripts': [
            'my_node = my_printer_package.printer_node:main',
        ],
    },
)
```

**`entry_points` → `console_scripts`** has the form:

```
'<executable_name> = <python_package>.<module>:<function>'
```

setuptools generates a small launcher script named `<executable_name>` that imports `<module>` and calls `<function>`. `setup.cfg` directs it into `install/<pkg>/lib/<pkg>/`, which is exactly where `ros2 run` looks. That is the entire mechanism — no magic, no `chmod`, no shebang line needed.

Note the consequence: because the generated script calls `main()` **directly**, the `if __name__ == "__main__":` guard at the bottom of your file is never used by `ros2 run`. It only matters if you execute the file with `python3 my_file.py`. (Deck 03 slide 9 has a typo here — `"main"` instead of `"__main__"` — which is harmless under `ros2 run` for exactly this reason, and would silently do nothing under `python3`.)

**`data_files`** is the "copy these into the install space" list. Anything not a `.py` module — launch, URDF, RViz configs, YAML, meshes — needs an entry here or it will not exist at runtime.

> 📍 **In the material:** Deck 03 slide 11; every exercise `.md` from 02 onwards.

## 2.7 Topics

**Definition.** A topic is a named, typed, many-to-many, asynchronous message bus. Deck 04's newsletter metaphor is good: publishers write to it, subscribers read from it, and neither knows the other exists.

The four properties, each doing real work:

- **Named** — `/counter`, `/cmd_vel`, `/scan`. A string. Connection is by name, so remapping at launch time is enough to rewire a system.
- **Typed** — a topic carries exactly one message type. Everyone agrees on the structure before any byte moves.
- **Many-to-many** — N publishers, M subscribers, all decoupled. Add a logger to `/cmd_vel` without touching anything.
- **Asynchronous, fire-and-forget** — `publish()` returns immediately. There is no reply, no confirmation, and no knowledge of whether anyone listened. This is exactly why services and actions exist.

**Naming.** `/counter` (leading slash) is **absolute** — always that exact name. `counter` is **relative** — resolved against the node's namespace, so in namespace `/robot1` it becomes `/robot1/counter`. Relative names make your node reusable in a multi-robot system; absolute names pin it. The course uses absolute names throughout, which is fine for a course and less fine for production.

**Introspection — the toolset for reverse-engineering a running system:**

```bash
ros2 topic list                 # all topics
ros2 topic list -t              # ... with their types
ros2 topic echo /counter        # print messages as they arrive
ros2 topic info /counter        # type + publisher/subscriber counts
ros2 topic info /counter -v     # ... plus each endpoint's QoS
ros2 topic hz /counter          # measured publish rate
ros2 topic bw /counter          # bandwidth
ros2 topic pub /counter std_msgs/msg/Int32 "{data: 4}"   # publish from CLI
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.1}}"
```

`ros2 topic pub` and `ros2 topic echo` together let you **test half a system before the other half exists**. Write a subscriber, drive it from the command line, verify it, then write the real publisher. Use this in the project — it will save you hours.

**Interpreting `ros2 topic info`:**
```
Type: std_msgs/msg/Int32
Publisher count: 1
Subscription count: 0
```
`Subscription count: 0` while `ros2 topic echo` is running would be a contradiction — `echo` *is* a subscriber. That is your consistency check.

> 📍 **In the material:** Deck 04 slide 2; Exercise 03 throughout.

## 2.8 Messages and interfaces

**Definition.** A message is a language-neutral data structure defined in a `.msg` file. At build time, `rosidl` generates a Python class, a C++ struct, and the serialisation code from it.

**Primitive field types:** `bool`, `byte`, `char`, `float32`, `float64`, `int8`, `uint8`, `int16`, `uint16`, `int32`, `uint32`, `int64`, `uint64`, `string`. Arrays: `int32[]` (unbounded), `int32[5]` (fixed), `int32[<=5]` (bounded).

**Composition is the important part.** Messages nest, and the standard library is built out of that nesting:

```
geometry_msgs/msg/Twist
├── linear:  geometry_msgs/msg/Vector3   → float64 x, y, z
└── angular: geometry_msgs/msg/Vector3   → float64 x, y, z
```

which in Python is:

```python
from geometry_msgs.msg import Twist
twist = Twist()
twist.linear.x = 2.0     # note: 2.0, NOT 2 — see below
twist.angular.z = 0.5
```

`nav_msgs/msg/Odometry` (Deck 04 slides 5–6) nests three levels: `msg.header`, `msg.pose.pose.position.x`, `msg.twist.twist.linear.x`. The doubled `pose.pose` trips everyone: the outer is `PoseWithCovariance`, the inner is the actual `Pose`.

> ⚠️ **`rclpy` type-checks message fields at assignment.** The generated Python classes assert types and ranges. `twist.linear.x = 2` raises `AssertionError` because the field is `float64` and `2` is an `int`. You must write `2.0`. Similarly, an `int32` field rejects values outside ±2³¹. This is a genuinely common wall for beginners and — as you will see in the Fibonacci exercise — it is the answer to one of the course's own questions.

**Standard packages to know:**

| Package | Contents |
|---|---|
| `std_msgs` | `Bool`, `Int32`, `Float64`, `String`, `Header` — primitives only |
| `geometry_msgs` | `Point`, `Quaternion`, `Pose`, `PoseStamped`, `Transform`, `Twist`, `Wrench` |
| `sensor_msgs` | `Image`, `CameraInfo`, `LaserScan`, `PointCloud2`, `JointState`, `Imu` |
| `nav_msgs` | `Odometry`, `Path`, `OccupancyGrid` |
| `visualization_msgs` | `Marker`, `MarkerArray` — the RViz drawing API |
| `tf2_msgs` | `TFMessage` — what `/tf` carries |

**A note on `std_msgs`.** It is deliberately minimal and, for anything beyond a debug value, discouraged: `Float64` alone tells you nothing about units, frame, or timestamp. Real systems use `*Stamped` types that carry a `Header` (timestamp + `frame_id`). For your welding path you want `geometry_msgs/PoseStamped`, never a bare array of floats.

**Discovering an unknown message — the workflow from Deck 04 slides 5–6:**

```bash
ros2 topic info /odom                       # → nav_msgs/msg/Odometry
ros2 interface show nav_msgs/msg/Odometry   # → full field listing
ros2 interface list                         # everything available
ros2 interface proto nav_msgs/msg/Odometry  # a YAML prototype you can paste into topic pub
```

`ros2 interface proto` is not in the material and is very handy for constructing `ros2 topic pub` commands.

> 📍 **In the material:** Deck 04 slides 4–6; Tuesday `01-ROS2-Custom-Messages.md`.

## 2.9 Publishers

```python
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32                        # 1

class SimpleTopicPublisherNode(Node):                 # 2
    def __init__(self):
        super().__init__("simple_topic_publisher_node")# 3,4
        self.get_logger().info("Start publisher node")# 5
        self.pub = self.create_publisher(Int32, "/counter", 10)   # 6
        self.timer = self.create_timer(1.0, self.publish_counter_msg)  # 7
        self.counter = 0                              # 8

    def publish_counter_msg(self):                    # 9
        msg = Int32()                                 # 10
        msg.data = self.counter                       # 11
        self.pub.publish(msg)                         # 12
        self.counter += 1                             # 13

def main(args=None):
    rclpy.init(args=args)
    node = SimpleTopicPublisherNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == "__main__":
    main()
```

Line by line, with the reasoning the slides compress:

1. **Import the message class.** The type is a compile/import-time contract, not a runtime string.
2. **Inherit from `Node`.** Publishers belong to nodes; there is no free-floating publisher.
3–4. **`super().__init__(name)`** registers the node in the graph under that name. Skipping it is a hard error.
5. A log line at startup. Cheap and enormously useful — you can see instantly whether the node reached `__init__`.
6. **`create_publisher(msg_type, topic_name, qos)`.** Order matters: type first, then name. (`rospy` had it the other way round, which is a common slip.)
7. **A timer, not a `while` loop.** This is the idiomatic ROS 2 way to do periodic work. A `while True` loop with `sleep` inside a node blocks the executor and starves every other callback.
8. State lives on the instance.
9–13. The callback: construct → populate → publish → update state. Note `msg.data = self.counter` — you cannot publish a bare Python `int`, only a properly typed message object.

**Why nothing prints when you run it.** Exercise 03 Task 3.1 asks "Does anything happen on the screen? Why not?" — because publishing writes to a topic, not to stdout. The node is working perfectly; you observe it with `ros2 topic echo`, not by watching the terminal. This distinction (side effects go into the graph, not the console) is worth internalising early.

> 📍 **In the material:** Deck 04 slides 3, 11, 13; Exercise 03.

## 2.10 Subscribers

```python
class SimpleTopicSubscriberNode(Node):
    def __init__(self):
        super().__init__("simple_topic_subscriber_node")
        self.sub = self.create_subscription(Int32, "/counter", self.callback, 10)

    def callback(self, msg):
        if msg.data % 2 == 0:
            self.get_logger().info("warning: number is even")
```

`create_subscription(msg_type, topic_name, callback, qos)`. The callback receives the **message object**, so you access `msg.data`, not `msg`.

> ⚠️ Deck 05 slide 2 writes `if (msg % 2) == 0`, which raises `TypeError` — an `Int32` object has no modulo. It must be `msg.data % 2`. The same slide also subscribes to `/checking_values` while the accompanying diagram shows `/counter`. Corrected version above.

**Callbacks are not threads.** With `rclpy.spin()`, one callback runs at a time, invoked by the executor. So a subscriber callback must be *fast*. Anything slow (planning, image processing, sleeping) either needs a multi-threaded executor or belongs in an action server. This is a design lesson that pays off directly in the project — it is why the movement node in Task 5 is an action server and not a subscriber.

**The publish-and-subscribe node** is the fundamental building block of a ROS pipeline: subscribe, transform, publish.

```python
class ComplexSubscriberPublisher(Node):
    def __init__(self, node_name):
        super().__init__(node_name)
        self.pub = self.create_publisher(Bool, "/checking_values", 10)
        self.sub = self.create_subscription(Int32, "/counter",
                                            self.subscription_callback, 10)

    def subscription_callback(self, msg):
        boolMsg = Bool(data=(msg.data > 10))
        self.pub.publish(boolMsg)
```

Note the pattern: **the callback drives the publish.** No timer — the node is purely reactive, publishing exactly once per input message, at whatever rate the input arrives. That is usually what you want in a processing chain. `Bool(data=x)` is the keyword-constructor shorthand for `m = Bool(); m.data = x`.

**Visualising the graph:**

```bash
rqt_graph
```

Nodes as ellipses, topics as rectangles, arrows for data flow. Turn off "Dead sinks" and "Leaf topics" filters to see everything. When Exercise 04 asks "how does the node structure look?", it is checking that you can see the chain

```
[topic_pub] ──/counter──> [complex_sub_pub] ──/checking_values──> [car_controller] ──/cmd_vel──>
                    └────> [topic_sub]
```

and recognise it as a pipeline you assembled without any node knowing about any other. That is the payoff of the whole day.

> 📍 **In the material:** Deck 05 slides 2–8; Exercise 04.

## 2.11 RViz

**What it is:** a 3D visualiser for ROS data. **What it is not:** a simulator. Deck 06 repeats that sentence on every slide because the confusion is universal.

The distinction: **Gazebo** simulates physics and *generates* data — it is a source. **RViz** *renders* data that already exists on topics — it is a sink. If a topic is empty, RViz shows nothing, and that is not an RViz problem.

**The four panels:**

- **Central 3D panel** — the scene. Left-drag rotates, middle-drag pans, scroll zooms.
- **Displays panel (left)** — the list of things being rendered. Each display subscribes to a topic or reads a parameter.
- **Add button** — add a display. Two tabs: "By display type" and "By topic" — the second is far easier, since it lists what is actually being published.
- **Views panel (right)** — the camera. Use it when navigation gets stuck; switching to `Orbit` and setting Focal Point to `0,0,0` recovers a lost view.

**Global Options → Fixed Frame** is the setting that breaks everything when wrong. Every visualised item has a `frame_id`; RViz transforms them into the Fixed Frame using tf. If the Fixed Frame does not exist in the tf tree, **every display goes red** with "Frame [x] does not exist". The fix is almost never in RViz — it is a missing transform publisher.

**Displays you will use:**

| Display | Topic / source | Used in |
|---|---|---|
| RobotModel | `/robot_description` + tf | Exercise 06, project Task 1 |
| TF | `/tf`, `/tf_static` | Exercise 06, project Tasks 3–6 |
| Image / Camera | `/image_raw` | Project Task 2 |
| Marker / MarkerArray | `/…/markers` | Project Task 3 (AprilTags) |
| MotionPlanning | MoveIt | Project Tasks 1, 4, 5 |
| Trajectory | MoveIt | Project Task 1 |

**Saving a configuration matters for your grade.** RViz state (which displays, which topics, camera pose) saves to a `.rviz` file: `File → Save Config As` into your package's `config/`. Then launch it pre-configured:

```xml
<node pkg="rviz2" exec="rviz2" name="rviz2"
      args="-d $(find-pkg-share my_pkg)/config/my_view.rviz"/>
```

Project Task 2 asks for exactly this. Do not forget the matching `data_files` entry for `config/`.

> 📍 **In the material:** Deck 06 (all 6 slides); Exercise 05 (no solution file — see the solutions doc).

## 2.12 URDF — describing a robot

**Definition.** URDF (Unified Robot Description Format) is an XML description of a robot's kinematic and dynamic structure. A URDF is a **tree**: rigid bodies (**links**) connected by **joints**, with exactly one root and no loops.

```xml
<?xml version="1.0"?>
<robot name="box_robot">
  <link name="base_link">
    <visual>
      <origin rpy="0 0 0" xyz="0 0 0"/>
      <geometry><cylinder radius="0.06" length="0.3"/></geometry>
    </visual>
  </link>

  <link name="second_link">
    <visual>
      <origin rpy="0 0 0" xyz="0 0 0.1"/>
      <geometry><cylinder radius="0.06" length="0.2"/></geometry>
    </visual>
  </link>

  <joint name="roll_joint" type="revolute">
    <parent link="base_link"/>
    <child  link="second_link"/>
    <origin xyz="0 0 0.15" rpy="0 0 0"/>
    <limit lower="-0.2" upper="0.2" effort="0.1" velocity="0.005"/>
    <axis xyz="1 0 0"/>
  </joint>
</robot>
```

### Links

A link is a rigid body with up to three sub-elements:

- **`<visual>`** — what you see. Ignored by physics.
- **`<collision>`** — what collides. Usually a simplified shape (a box around a complicated mesh) because collision checking against 50 000 triangles is slow. **Relevant to project Task 4:** MoveIt collision-checks against `<collision>`, not `<visual>`.
- **`<inertial>`** — mass and inertia tensor. Needed by Gazebo and by dynamics; not needed for RViz.

Geometry primitives: `<box size="x y z"/>`, `<cylinder radius="r" length="l"/>`, `<sphere radius="r"/>`, plus `<mesh filename="package://pkg/meshes/thing.stl"/>` for CAD. Your welding nozzle STL is a mesh.

### The three coordinate frames that confuse everyone

This is the crux of Exercise 06, so slow down here.

1. **The link frame.** Every link has an origin. It is *implicit* — you never declare it. It is defined by the joint that attaches the link to its parent.
2. **The `<visual><origin>`.** The pose of the *shape* relative to **its own link frame**. Primitives are centred on their own origin, so a cylinder of length L with `origin xyz="0 0 0"` spans z ∈ [−L/2, +L/2] — half of it is *below* the link frame. To make a cylinder sit *on top of* its link frame, offset it by `+L/2`.
3. **The `<joint><origin>`.** The pose of the **child link's frame** relative to the **parent link's frame**. This is the one that positions links relative to each other.

The arithmetic for the exercise, done explicitly:

```
base_link:      cylinder L=0.3, visual origin z=0
                → spans z ∈ [-0.15, +0.15] in base_link frame
                → its top face is at z = +0.15

roll_joint:     origin xyz="0 0 0.15"
                → second_link's FRAME sits at z=0.15 in base_link frame
                → i.e. exactly on base_link's top face ✓

second_link:    cylinder L=0.2, needs to sit ON TOP of its own frame
                → visual origin z = L/2 = 0.10
                → spans [0, 0.2] in second_link frame
                → spans [0.15, 0.35] in base_link frame ✓  contiguous
```

> ⚠️ The official solution uses joint origin `0 0 0.15` **and** visual origin `0 0 0.25`. Those stack: 0.15 + 0.25 − 0.10 = 0.30, so `second_link` starts 0.15 m above where `base_link` ends and the robot floats apart. Either `(joint 0.15, visual 0.10)` — better, joint at the physical interface — or `(joint 0, visual 0.25)` is correct. Details in the solutions file.

### Joints

```xml
<joint name="roll_joint" type="revolute">
  <parent link="base_link"/>
  <child  link="second_link"/>
  <origin xyz="0 0 0.15" rpy="0 0 0"/>
  <limit lower="-0.2" upper="0.2" effort="0.1" velocity="0.005"/>
  <axis xyz="1 0 0"/>
</joint>
```

| Type | DoF | Meaning |
|---|---|---|
| `fixed` | 0 | Rigid weld. Sensor mounts, tool flanges — most joints in practice |
| `revolute` | 1 | Rotation about `<axis>`, bounded by `<limit>` |
| `continuous` | 1 | Rotation, unbounded (wheels) |
| `prismatic` | 1 | Translation along `<axis>`, bounded |
| `floating` | 6 | Unconstrained |
| `planar` | 3 | Motion in a plane |

- **`<axis xyz="1 0 0">`** — the rotation/translation axis, a unit vector **in the joint frame** (which coincides with the child link frame at zero position). `1 0 0` = roll about x, `0 1 0` = pitch about y, `0 0 1` = yaw about z.
- **`<limit>`** — `lower`/`upper` in **radians** (revolute) or metres (prismatic), `effort` in N·m or N, `velocity` in rad/s or m/s. Required for `revolute` and `prismatic`. These become the slider ranges in `joint_state_publisher_gui`, and MoveIt refuses to plan outside them.
- **`rpy`** — roll-pitch-yaw in radians, applied **Z-Y-X extrinsic** (i.e. roll about x, then pitch about y, then yaw about z, in the fixed frame).

**Units are always SI: metres and radians.** A robot that appears 1000× too large in RViz is a millimetre CAD export.

### How a URDF becomes a picture: the tf pipeline

Deck 07 slides 10–13 show the launch file. It runs four nodes, and understanding why each exists is the real content of the URDF lecture:

```xml
<launch>
  <arg name="model" default="$(find-pkg-share given_robot_description)/urdf/given_robot_urdf.urdf"/>
  <let name="robot_desc" value="$(eval 'open(\'$(var model)\', \'r\').read()')"/>

  <node pkg="robot_state_publisher" exec="robot_state_publisher" name="robot_state_publisher">
    <param name="robot_description" value="$(var robot_desc)"/>
  </node>

  <node pkg="rviz2" exec="rviz2" name="rviz2"
        args="-d $(find-pkg-share given_robot_description)/config/config.rviz"/>

  <node pkg="joint_state_publisher_gui" exec="joint_state_publisher_gui"
        name="joint_state_publisher_gui"/>

  <node pkg="tf2_ros" exec="static_transform_publisher" name="static_transform_publisher"
        args="--frame-id world --child-frame-id base_link --x 1 --y 1 --z 1"/>
</launch>
```

The data flow:

```
   URDF file
      │  <let> + $(eval open().read())  — read file contents into a string
      ▼
  robot_description  (a parameter, a string containing the whole XML)
      │
      ▼
 ┌────────────────────┐        /joint_states        ┌─────────────────────────┐
 │ robot_state_       │ <───────────────────────────│ joint_state_publisher   │
 │ publisher          │   {roll_joint: 0.12 rad}    │ _gui   (slider window)  │
 │                    │                             └─────────────────────────┘
 │ URDF + joint angles│
 │ → forward kinematics│
 └────────┬───────────┘
          │ /tf  (dynamic: base_link → second_link)
          │ /tf_static (fixed joints)
          ▼
      ┌────────┐        /tf_static (world → base_link)   ┌──────────────────────────┐
      │ RViz   │ <──────────────────────────────────────│ static_transform_publisher│
      └────────┘                                         └──────────────────────────┘
```

- **`robot_state_publisher`** is the workhorse. It parses the URDF, subscribes to `/joint_states`, computes **forward kinematics**, and publishes the resulting link poses to `/tf`. Fixed joints go to `/tf_static` once (they never change).
- **`joint_state_publisher_gui`** is a *stand-in for a real robot*. It gives you a slider per non-fixed joint and publishes `sensor_msgs/JointState`. On a real robot the driver publishes `/joint_states` from encoders and this node is not used. Recognising that is the conceptual point of the exercise.
- **`static_transform_publisher`** injects one fixed transform, here `world → base_link` at (1,1,1). Without it, `world` is not in the tree, and if RViz's Fixed Frame is `world` everything goes red.
- **`<let>` + `$(eval ...)`** reads the URDF file into a string, because `robot_state_publisher` wants the XML *contents*, not a path.

### tf2 in one page

**tf2** is ROS 2's transform library: it maintains a time-stamped tree of coordinate frames and answers "where is frame A relative to frame B, at time t?"

- Frames form a **tree** — one parent per frame, no cycles.
- Transforms are **time-stamped and buffered** (10 s by default), so you can ask about the past. Essential when a camera image is 100 ms old by the time you process it.
- `/tf` carries changing transforms; `/tf_static` carries permanent ones with TRANSIENT_LOCAL durability so late joiners get them.

```bash
ros2 run tf2_tools view_frames      # writes frames.pdf — the whole tree, use this constantly
ros2 run tf2_ros tf2_echo world base_link   # live numeric transform
```

In Python:

```python
from tf2_ros import Buffer, TransformListener
import rclpy
from rclpy.duration import Duration

self.tf_buffer = Buffer()
self.tf_listener = TransformListener(self.tf_buffer, self)

t = self.tf_buffer.lookup_transform(
        'base_link',        # target frame — "expressed in"
        'marker_pose',       # source frame — "the pose of"
        rclpy.time.Time(),   # Time() = latest available
        timeout=Duration(seconds=1.0))
```

Read `lookup_transform(target, source, ...)` as "**give me the pose of `source` expressed in `target`**". Getting this backwards is the classic tf bug, and it produces plausible-looking wrong numbers rather than an error.

This is the machinery your project runs on: `apriltag_ros` publishes `camera → marker_pose`, you have `world → camera` from calibration, the UR driver publishes `base_link → tool0`, and tf composes the chain so you can ask "where is the marker in robot base coordinates?" The `tf2_basics` package in your project material is a worked tutorial for exactly this — read it Wednesday morning, not Thursday night.

> 📍 **In the material:** Deck 07 (all 14 slides); Exercise 06; project `tf2_basics` package, Tasks 3, 4, 6.

---

# Part III — Tuesday: interfaces, services, and actions

## 3.1 The three communication patterns

Everything on Tuesday hangs on one decision: **which pattern fits this interaction?**

| | **Topic** | **Service** | **Action** |
|---|---|---|---|
| Shape | broadcast, N↔M | request→response, 1↔1 | goal→feedback*→result, 1↔1 |
| Timing | asynchronous | synchronous (blocking) | asynchronous |
| Duration | continuous stream | milliseconds | seconds to minutes |
| Feedback | — | none | continuous |
| Cancellable | — | no | **yes** |
| Definition file | `.msg` | `.srv` | `.action` |
| Typical use | sensor data, commands | "what is X?", "set Y" | "move there", "grasp that" |

The decision rule:

- **Continuous data with no reply?** → topic. Camera frames, joint states, velocity commands.
- **Quick question or configuration change, need an answer?** → service. "Multiply these numbers", "reset the odometry", "turn off the camera".
- **Long task, want progress, might need to abort?** → action. "Move the arm to this pose", "navigate to the kitchen", "weld this path".

The costly mistake is a service for a long task. The client **blocks** until the response arrives; if that is 30 seconds of arm motion, your client is frozen, cannot cancel, and gets no progress. That is precisely the mistake the project avoids by making the mover an action server (Task 5).

Internally, **services and actions are built out of topics.** An action is three services (goal, result, cancel) plus two topics (feedback, status). You never see that layering, but it explains why interface generation is the same for all three.

> 📍 **In the material:** `02-ROS2-Services.md` intro; `03-ROS2-Actions.md` "Summary" section (the clearest comparison in the whole course).

## 3.2 Custom messages and the build-type split

### Why a separate package

The Tuesday material states the rule and the reason: **put interface definitions in their own package.** If your sensor driver depends on OpenCV, a serial library, and a vendor SDK, anyone who merely wants to *read* your messages should not inherit that. Split the definition from the implementation and the dependency graph stays clean. This is why the project ships `welding_robot_msgs` separately from `ur_executor`.

### Why interface packages must be `ament_cmake`

Interface generation is done by `rosidl`, which is exposed through CMake macros. There is no `setup.py` equivalent. So:

- **Interface packages** (`.msg`/`.srv`/`.action`) → `ament_cmake`, always.
- **Python node packages** → `ament_python`, which depend on the interface package.

That produces the two-package pattern used consistently throughout Tuesday:

```
my_message  (ament_cmake)  ─── defines MyCustomSensor.msg
     ↑ depends
some_node   (ament_python) ─── from my_message.msg import MyCustomSensor
```

### Creating one

```bash
cd ~/ros_course_ws/src
ros2 pkg create my_message --build-type ament_cmake \
    --dependencies std_msgs rosidl_default_generators
cd my_message
rm -r src include          # not needed for a pure-interface package
mkdir msg
```

`msg/MyCustomSensor.msg`:

```
string sensor_name
int16  sensor_id
int32  temperature
```

`CMakeLists.txt`, before `ament_package()`:

```cmake
rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/MyCustomSensor.msg"
)
ament_export_dependencies(rosidl_default_runtime)
```

`package.xml`:

```xml
<member_of_group>rosidl_interface_packages</member_of_group>
```

Then `colcon build`. Verify with `ros2 interface show my_message/msg/MyCustomSensor`.

**What the build produces:** for each `.msg`, `rosidl` generates a Python class, a C++ header, and the type support / serialisation code. The C++ node and the Python node then interoperate byte-for-byte — this is *why* interfaces are declared in a neutral language instead of just writing a Python class.

**Naming rules:** interface files use `PascalCase` (`MyCustomSensor.msg`), packages use `snake_case`. The generated Python module is `my_message.msg`, so `from my_message.msg import MyCustomSensor`.

**Full type strings** have three parts: `my_message/msg/MyCustomSensor`. The CLI often accepts the two-part `my_message/MyCustomSensor`, but the three-part form is canonical and never ambiguous — use it.

> 📍 **In the material:** `01-ROS2-Custom-Messages.md`; "Excurse package build types".

## 3.3 Services

### Definition file

`.srv` files have two sections separated by `---`:

```
int64 int_a      # ┐
int64 int_b      # ┴ REQUEST — what the client sends
---
int64 product    # RESPONSE — what the server sends back
```

Building an `.srv` generates three classes: `MultiplyTwoInts`, `MultiplyTwoInts.Request`, `MultiplyTwoInts.Response`.

### Server

```python
import rclpy
from rclpy.node import Node
from my_service.srv import MultiplyTwoInts

class MyServiceServer(Node):
    def __init__(self):
        super().__init__("MyMinimalServerNode")
        self.srv = self.create_service(
            MultiplyTwoInts,        # type
            'multiply_two_ints',    # service NAME (how clients find it)
            self.multiply_two_ints) # callback

    def multiply_two_ints(self, request, response):
        self.get_logger().info(f"Got a multiply request: {request.int_a} and {request.int_b}")
        response.product = request.int_a * request.int_b
        return response             # ← returning the response is mandatory

def main(args=None):
    rclpy.init(args=args)
    rclpy.spin(MyServiceServer())
    rclpy.shutdown()
```

Two things to notice:

- The callback signature is `(self, request, response)`. ROS **hands you a pre-constructed empty response** — you fill it and return it. Constructing your own works but the given one is idiomatic.
- **The callback must return the response.** Forgetting `return response` is a silent failure: the client hangs forever, with no error on either side.
- The service callback runs on the executor, so the same blocking rule applies: a slow service callback freezes the node. Another reason long tasks are actions.

### Testing from the CLI

```bash
ros2 service list                                  # what services exist
ros2 service type /multiply_two_ints               # its type
ros2 service call /multiply_two_ints my_service/srv/MultiplyTwoInts "{int_a: 10, int_b: 20}"
```

Response:
```
response:
my_service.srv.MultiplyTwoInts_Response(product=200)
```

Being able to exercise a server from the shell before writing a client is the fastest debugging loop you have.

### Client

```python
import rclpy, random, time
from rclpy.node import Node
from my_service.srv import MultiplyTwoInts

class MyNodeIsAClient(Node):
    def __init__(self):
        super().__init__("test_client")
        self.cli = self.create_client(MultiplyTwoInts, 'multiply_two_ints')
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')

    def call_service(self, int_a, int_b):
        request = MultiplyTwoInts.Request(int_a=int_a, int_b=int_b)
        future_response = self.cli.call_async(request)
        rclpy.spin_until_future_complete(self, future=future_response)
        return future_response.result().product
```

Three ideas worth extracting:

**1. `wait_for_service` is not optional.** Discovery takes time and the server may not be running yet. Without the wait loop, the first call fails. The exercise asks "What happens if you start the client before the server?" — this loop is the answer.

**2. The async/future pattern.** `call_async()` returns a `Future` immediately, then `spin_until_future_complete()` spins the node until it is filled. So the call *looks* synchronous while the node stays responsive. Use `.result()` only after the future completes.

**3. Never use `cli.call()` inside a callback.** The synchronous `call()` blocks the thread. If you are inside a callback, the executor is that thread, so the future can never be filled — **instant deadlock**. This is the most notorious `rclpy` footgun. Use `call_async` + a done-callback, or a `MultiThreadedExecutor` with reentrant callback groups.

> 📍 **In the material:** `02-ROS2-Services.md`; "Excurse package files".

## 3.4 Actions

### Definition file

`.action` files have **three** sections:

```
# Goal — what the client requests
int32 order
---
# Result — the final answer, sent once
int32[] sequence
---
# Feedback — progress, sent repeatedly during execution
int32[] partial_sequence
```

Generated: `Fibonacci.Goal`, `Fibonacci.Result`, `Fibonacci.Feedback`.

### The action protocol

Richer than a service, and worth having in your head:

```
CLIENT                                        SERVER
  │                                              │
  ├── send_goal_async(goal) ────────────────────>│
  │                                              ├── goal_callback(goal)
  │<─────────────── ACCEPT or REJECT ────────────┤     decide: is this sensible?
  │                                              │
  │        (if accepted)                         ├── execute_callback(goal_handle)
  │<─────────────── feedback ────────────────────┤     …working…
  │<─────────────── feedback ────────────────────┤     …working…
  │                                              │
  ├── cancel_goal_async()  [optional] ──────────>│  ← the thing services cannot do
  │                                              │
  │<─────────────── result + status ─────────────┤  SUCCEEDED / ABORTED / CANCELED
```

The **goal callback** is the admission check — the server's chance to say "that request is invalid" cheaply, before committing resources. For the project this is where you reject an unreachable pose.

### Server

```python
import rclpy, time
from rclpy.action import ActionServer, GoalResponse
from rclpy.node import Node
from fibonacci_interface.action import Fibonacci

class FibonacciActionServer(Node):
    def __init__(self):
        super().__init__('fibonacci_action_server')
        self._action_server = ActionServer(
            self,                            # the node
            Fibonacci,                       # action type
            'fibonacci',                     # action name
            goal_callback=self.goal_callback,
            execute_callback=self.execute_callback)

    def goal_callback(self, goal):
        if goal.order <= 1:
            self.get_logger().info(f"REJECT goal: order={goal.order}")
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    def execute_callback(self, goal_handle):
        order = goal_handle.request.order
        result   = Fibonacci.Result()
        feedback = Fibonacci.Feedback()

        sequence = [0, 1]
        for i in range(1, order - 1):
            time.sleep(3)                                  # simulate a slow task
            sequence = sequence + [sequence[i-1] + sequence[i]]
            feedback.partial_sequence = sequence
            goal_handle.publish_feedback(feedback)

        goal_handle.succeed()                              # terminal state
        result.sequence = sequence
        return result
```

Points the material glosses over:

- **`goal_handle.succeed()` belongs at the end**, just before returning the result. The course document calls it *before* the loop, which sets the terminal state while work is still ongoing — feedback published afterwards is being sent on a goal that already reported success. It happens to work; it is not correct. If the server needs to fail, use `goal_handle.abort()` and return an empty result.
- **Terminal state is mandatory.** If you return without calling `succeed()`, `abort()`, or `canceled()`, you get the warning the material mentions: *"Goal state not set, assuming aborted"*.
- **A blocking `execute_callback` blocks the node** under a single-threaded executor. `time.sleep(3)` there means no other callback in that node runs for 3 seconds — including cancel requests, which is why cancellation appears not to work. For real concurrency: `MultiThreadedExecutor` + `ReentrantCallbackGroup`.
- **Handling cancellation** requires a `cancel_callback` returning `CancelResponse.ACCEPT` plus a `goal_handle.is_cancel_requested` check inside your loop. The Fibonacci example omits both; your project's mover node should have them.

### Client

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

    def send_goal(self):
        goal_msg = Fibonacci.Goal()
        goal_msg.order = self.param_order
        fut = self._action_client.send_goal_async(goal_msg, self.feedback_callback)
        fut.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        self.goal_handle = future.result()
        if not self.goal_handle.accepted:
            self.get_logger().info('Goal rejected :(')
            rclpy.shutdown(); return
        self.goal_handle.get_result_async().add_done_callback(self.get_result_callback)

    def feedback_callback(self, feedback_msg):
        self.get_logger().info(f'Feedback: {list(feedback_msg.feedback.partial_sequence)}')

    def get_result_callback(self, future):
        self.get_logger().info(f'Result: {list(future.result().result.sequence)}')
        rclpy.shutdown()
```

The **callback chain** is the thing to understand, because it is unfamiliar if you have only written straight-line code:

```
send_goal()  ──async──>  goal_response_callback  ──async──>  get_result_callback
                              (accepted?)                      (final answer)
                    ↕
              feedback_callback  (fires repeatedly, independently)
```

Nothing blocks. Each step registers "call me when this completes." The node stays responsive throughout — it could be servicing other topics the entire time. Note `future.result().result` in the result callback: the outer `.result()` unwraps the future, the inner `.result` is the action's Result field.

### CLI

```bash
ros2 action list
ros2 action info /fibonacci
ros2 action send_goal /fibonacci fibonacci_interface/action/Fibonacci "{order: 5}"
ros2 action send_goal /fibonacci fibonacci_interface/action/Fibonacci "{order: 5}" --feedback
```

> 📍 **In the material:** `03-ROS2-Actions.md`; project Task 5.

## 3.5 Parameters

**Definition.** Parameters are named, typed, per-node configuration values, settable at launch time and (optionally) changeable at runtime.

The motivation from the material is exactly right: two robots running the same code at different speeds. Hard-code `speed = 0.9` and you need two copies of the file. Make it a parameter and you need one file and two launch configurations.

**Declare and read:**

```python
from rcl_interfaces.msg import ParameterDescriptor

self.param_order = self.declare_parameter(
    'my_order_param', 3,
    ParameterDescriptor(description="Order of fibonacci sequence")).value
```

`declare_parameter(name, default, descriptor)` returns a `Parameter` object; `.value` extracts the Python value. The type is inferred from the default — so `declare_parameter('speed', 1)` creates an **integer** parameter and passing `0.5` later fails. Write `declare_parameter('speed', 1.0)`.

**Set at launch:**

```bash
ros2 run pkg node --ros-args -p my_order_param:=10
ros2 run pkg node --ros-args -p speed:=0.5 -p frame:=base_link
```

```xml
<node pkg="pkg" exec="node">
  <param name="my_order_param" value="10"/>
</node>
```

Or from a YAML file for many parameters — the pattern for the camera in project Task 2:

```yaml
/my_camera_node:
  ros__parameters:
    video_device: "/dev/video0"
    camera_name: "my_cam"
    frame_id: "camera_link"
    camera_info_url: "package://my_pkg/config/camera_calibration.yaml"
```

```xml
<node pkg="usb_cam" exec="usb_cam_node_exe" name="my_camera_node">
  <param from="$(find-pkg-share my_pkg)/config/cam_params.yaml"/>
</node>
```

**Inspect and change at runtime:**

```bash
ros2 param list
ros2 param get /fibonacci_action_client my_order_param
ros2 param set /some_node speed 0.5
ros2 param dump /some_node          # snapshot all params to YAML
```

**Nested parameters** use dotted names — needed for `apriltag_ros` in project Task 3, where `tag.ids` and `tag.frames` are nested under `tag`.

**The rule for your project grade:** anything a user might reasonably want to change — camera device, tag ID, tag size, z-offset, sim vs real, whether to launch RViz — is a launch argument that feeds a parameter. The brief says so explicitly: *"Make sure that common parameters like id of the apriltag etc. are not hardcoded."*

> 📍 **In the material:** `03-ROS2-Actions.md` → "Excurse ROS2 Node Parameters"; Deck 03 title; project Tasks 2, 3, 7.

---

Continue with **ROS2_Exercise_Solutions.md** for the worked exercises, **ROS2_Welding_Project_Guide.md** for Wednesday–Friday, and **ROS2_Errata_and_Reference.md** for the bug list, command reference, and external resource map.
