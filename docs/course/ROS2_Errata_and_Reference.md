# ROS 2 Course — Errata, Command Reference, and Resource Map

Three things in one file:

1. **[Errata](#1-errata)** — every bug and inconsistency I found in the course material, with fixes
2. **[Command reference](#2-command-reference)** — an expanded version of the course cheat sheet
3. **[Resource map](#3-resource-map)** — every concept mapped to course files, book chapters, videos, and official docs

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

# 1. Errata

The course material was ported from an older ROS 1 version of the course and carries visible leftovers. None of these are your fault when they cost you an hour. Sorted by severity.

## 🔴 Will not run at all

| # | Where | Problem | Fix |
|---|---|---|---|
| 1 | **Deck 05** (`05_subscriber/05_Subscriber.pdf`), slide 8 — `Car_controller.py` | The entire node is **ROS 1**: `import rospy`, `rospy.init_node()`, `rospy.Publisher(..., queue_size=1)`, `rospy.Subscriber()`, `rospy.spin()`. `ImportError` on line 2. | Use the `rclpy` version from `01_Monday_Exercise04_SolutionSteps.md`, or the version in the solutions file. |
| 2 | **Deck 05** (`05_Subscriber.pdf`), slide 8 | `vel.linear.x = 0` — integer assigned to a `float64` field. `AssertionError`. | `0.0`. Better: construct a fresh `Twist()`; all fields already default to `0.0`. |
| 3 | **Deck 05** (`05_Subscriber.pdf`), slide 2 | `if (msg % 2) == 0` — modulo on a message object, not a number. `TypeError`. | `if msg.data % 2 == 0` |
| 4 | **Tuesday doc 2** (`02_Tuesday/02-ROS2-Services.md`), service package creation | `ros2 pkg create my_service …` then `mkdir srv` while still in `src/`. Creates `~/ros_course_ws/src/srv`, outside the package. `rosidl_generate_interfaces` then cannot find the `.srv`. | `cd my_service` before `mkdir srv`. |
| 5 | **Tuesday doc 3** (`02_Tuesday/03-ROS2-Actions.md`) | `source install setup.bash` — missing slash. | `source install/setup.bash` |
| 6 | **Tuesday doc 2** (`02-ROS2-Services.md`) | `cd ~/ros_cours_ws` — typo, missing `e`. | `cd ~/ros_course_ws` |

## 🟠 Runs, but does the wrong thing

| # | Where | Problem | Fix |
|---|---|---|---|
| 7 | **`01_Monday/01_Monday_Exercise03_SolutionSteps.md`**, Part 3.1 | Launch file uses `exec="topic_sub"` but the task is to launch the **publisher**. You then see no `/counter` topic and the next five verification steps all fail. Deck 04 slide 10 has it right. | `exec="topic_pub"` |
| 8 | **Deck 04** (`04_topics_messages_publisher/04_Topics-Messages-Publisher.pdf`), slide 12 | Launch file uses `exec="my_simple_publisher_node"` — that is the **node name**, not the executable name. `ros2 launch` fails with "executable not found". | `exec` must match the left side of the `entry_points` line, e.g. `my_simple_pub`. |
| 9 | **`01_Monday/01_Monday_Exercise06_SolutionSteps.md`** | Joint origin `z=0.15` **and** `second_link` visual origin `z=0.25` stack, leaving a 0.15 m gap. The two cylinders float apart. | Joint `z=0.15`, visual `z=0.10`. Arithmetic in the solutions file. |
| 10 | **Deck 02** (`02_Packages_Workspace/02_packages_workspaces.pdf`), slide 2 | `ros2 find prefix <package_name>` — no such command. | `ros2 pkg prefix <package_name>` |
| 11 | **Deck 03** (`03_Nodes-Parameters-Launchfiles/03_Nodes-Parameters-LaunchFiles.pdf`), slide 5 | `. ~/course_workspace/devel/setup.bash` — `devel/` is ROS 1 catkin. ROS 2 has no `devel` space. | `. ~/course_workspace/install/setup.bash` |
| 12 | **Deck 03** (`03_Nodes-Parameters-LaunchFiles.pdf`), slides 5 & 7 | `ros2 run given_printer_package given_printer.py` — runs a *filename*. ROS 2 runs the console entry point, without `.py`. | `ros2 run <pkg> <entry_point_name>` |
| 13 | **Deck 03** (`03_Nodes-Parameters-LaunchFiles.pdf`), slide 9 | `if __name__ == "main":` — should be `"__main__"`. Harmless under `ros2 run` (which calls `main()` directly), silently does nothing under `python3 file.py`. | `if __name__ == "__main__":` |

## 🟡 Misleading or inconsistent

| # | Where | Problem | Fix |
|---|---|---|---|
| 14 | **`01_Monday_Exercise03/06_SolutionSteps.md`** | `--dependencies std_msgs rospy roscpp message_generation` — all **ROS 1** package names, written into `package.xml`. Builds anyway (the deps are never checked locally) but `rosdep install` fails and a teammate's clean machine will not build it. | `rclpy`, `rclcpp`, `rosidl_default_generators` |
| 15 | **Deck 04** (`04_Topics-Messages-Publisher.pdf`), Task 3.2 vs slide 11 / `.md` | Task text says **1 Hz**; code uses `create_timer(2.0, …)` = **0.5 Hz**. | `create_timer` takes a **period**. 1 Hz → `1.0`. Verify with `ros2 topic hz`. |
| 16 | **Deck 05** (`05_Subscriber.pdf`), Task 2 | *"The message is true, unless the number is greater than 10"* contradicts the code `msg.data > 10`, and contradicts Task 3 (car moves when true). | Code and Task 3 agree; the prose is wrong. Use `msg.data > 10`. |
| 17 | **`01_Monday/01_Monday_Exercise04_SolutionSteps.md`**, Task 2 | `cd .../given_topic_pkg/src` — an `ament_python` package has no `src/`. Task 3 of the same file gets it right. | `cd .../given_topic_pkg/given_topic_pkg` |
| 18 | **Deck 03** (`03_Nodes-Parameters-LaunchFiles.pdf`), slide 7 | *"make sure you made the code executable"* + `chmod +x` — ROS 1 practice. | Not needed. setuptools generates the launcher script. |
| 19 | **Tuesday doc 3** (`03-ROS2-Actions.md`) | `goal_handle.succeed()` is called **before** the computation loop, so feedback is published on a goal already in a terminal state. | Call `succeed()` immediately before returning the result. |
| 20 | **Tuesday doc 1** (`02_Tuesday/01-ROS2-Custom-Messages.md`) | Type written as `my_message/MyCustomSensor` (two-part). CLI usually accepts it, but it is not canonical. | `my_message/msg/MyCustomSensor` |
| 21 | **Throughout** | Launch files named `*.launch`. Works only because `ros2 launch` falls back to trying every parser. | `*.launch.xml` — canonical, better errors, editor syntax highlighting. |
| 22 | **Deck 03** (`03_Nodes-Parameters-LaunchFiles.pdf`), slide 6 | `cp /materials/course_material/… ~/course_workspace/` — copying a directory without `-r`, and an absolute path that contradicts the `~/materials/…` path given two lines above. | `cp -r ~/materials/course_material/01-basics/01_Monday/src ~/course_workspace/` |
| 23 | **Deck 02** (`02_packages_workspaces.pdf`), slide 6 | Refers to *"that catkin workspace"*. ROS 1 terminology. | colcon workspace |

## 🔵 Things the material never mentions but you need

| Topic | Why it matters | Covered in |
|---|---|---|
| **QoS compatibility** | Silent connection failure. A BEST_EFFORT publisher and a RELIABLE subscriber never connect, with no error anywhere. Bites you the moment you subscribe to camera images. | Study Guide §1.4 |
| **`ROS_DOMAIN_ID`** | Without it, your nodes see every other group's nodes on the lab network — including their `/cmd_vel`. | Study Guide §1.3, Project Guide |
| **Executors and blocking callbacks** | `time.sleep()` in a callback freezes the whole node. Directly explains why action cancellation appears not to work. | Study Guide §2.3, §3.4 |
| **The `cli.call()` deadlock** | Synchronous service call inside a callback = permanent hang, no error. The most notorious `rclpy` footgun. | Solutions, Tuesday walkthrough 2 |
| **`rclpy` message field type checking** | `twist.linear.x = 2` raises `AssertionError`; must be `2.0`. Also the answer to the material's own `order: 50` question. | Study Guide §2.8, Solutions |
| **`rosdep`** | How `package.xml` dependencies actually become installed software. Makes errata #14 matter. | Project Guide, Task 0 |
| **`ros2 interface proto`** | Generates a YAML skeleton for any message — makes `ros2 topic pub` painless. | Command reference below |
| **`ros2 topic hz` / `-v`** | Settles rate questions and QoS mismatches objectively. | Command reference below |

---

# 2. Command reference

An expanded version of `ROS Cheat Sheet.pdf`. Commands marked ★ are not in the course material and are worth knowing.

## Environment

```bash
source /opt/ros/jazzy/setup.bash              # underlay — the ROS 2 install
source ~/ws/install/setup.bash                # overlay — your workspace
. ~/ws/install/setup.bash                     # same thing, shorter

export ROS_DOMAIN_ID=17                     ★ # isolate from other groups' nodes
printenv | grep -i ROS                      ★ # what is actually set right now
```

## Workspace and build

```bash
mkdir -p ~/ws/src && cd ~/ws
colcon build
colcon build --symlink-install                # python edits apply without rebuild
colcon build --packages-select my_pkg       ★ # rebuild one package
colcon build --packages-up-to my_pkg        ★ # that package + its dependencies
colcon build --continue-on-error            ★
rm -rf build install log                      # nuclear reset; safe, src/ untouched

rosdep install --from-paths src --ignore-src -r -y   ★ # install declared deps
```

## Packages

```bash
ros2 pkg create <name> --build-type ament_python --dependencies rclpy std_msgs
ros2 pkg create <name> --build-type ament_cmake  --dependencies rosidl_default_generators

ros2 pkg list                                 # all visible packages
ros2 pkg prefix <name>                        # install path (NOT "ros2 find prefix")
ros2 pkg executables <name>                 ★ # what can I `ros2 run` from this package?
ros2 pkg xml <name>                         ★ # dump its package.xml
```

`ros2 pkg executables` is the fastest cure for "what is the `exec` name?" confusion.

## Running

```bash
ros2 run <pkg> <executable>
ros2 run <pkg> <exe> --ros-args -p speed:=0.5
ros2 run <pkg> <exe> --ros-args -r /old_topic:=/new_topic     ★ remapping
ros2 run <pkg> <exe> --ros-args -r __ns:=/robot1              ★ namespace

ros2 launch <pkg> <launch_file>
ros2 launch <pkg> <launch_file> sim:=false tag_id:=2
ros2 launch <pkg> <launch_file> --show-args                 ★ list available arguments
```

`--show-args` prints every `<arg>` with its default — invaluable when using someone else's launch file.

## Nodes

```bash
ros2 node list
ros2 node info /node_name                     # all its pubs, subs, services, actions
```

## Topics

```bash
ros2 topic list
ros2 topic list -t                          ★ # with message types
ros2 topic echo /topic
ros2 topic echo /topic --once               ★ # one message and exit
ros2 topic info /topic
ros2 topic info /topic -v                   ★ # + QoS of every endpoint  ← QoS debugging
ros2 topic hz /topic                        ★ # measured rate
ros2 topic bw /topic                        ★ # bandwidth
ros2 topic pub /counter std_msgs/msg/Int32 "{data: 4}"
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.1}}"   ★
ros2 topic find std_msgs/msg/Int32          ★ # which topics use this type?
```

## Interfaces

```bash
ros2 interface list
ros2 interface show geometry_msgs/msg/Twist
ros2 interface proto geometry_msgs/msg/Twist  ★ # YAML skeleton — paste into topic pub
ros2 interface packages                     ★
```

## Services

```bash
ros2 service list
ros2 service list -t                        ★
ros2 service type /srv_name                 ★
ros2 service call /multiply_two_ints my_service/srv/MultiplyTwoInts "{int_a: 10, int_b: 20}"
```

## Actions

```bash
ros2 action list
ros2 action info /fibonacci
ros2 action send_goal /fibonacci fibonacci_interface/action/Fibonacci "{order: 5}"
ros2 action send_goal ... "{order: 5}" --feedback
```

## Parameters

```bash
ros2 param list
ros2 param get /node param_name
ros2 param set /node param_name 0.5
ros2 param dump /node                       ★ # snapshot to YAML
ros2 param describe /node param_name        ★
```

## tf2

```bash
ros2 run tf2_tools view_frames              ★ # writes frames.pdf — the whole tree
ros2 run tf2_ros tf2_echo <target> <source> ★ # live numeric transform
ros2 run tf2_ros static_transform_publisher --frame-id world --child-frame-id cam \
    --x 0.5 --y 0 --z 0.8 --roll 0 --pitch 1.57 --yaw 0    ★
```

`view_frames` is the single most useful debugging command in the project week.

## Recording and playback

```bash
ros2 bag record -a                          ★ # everything
ros2 bag record /image_raw /camera_info     ★
ros2 bag play <bag_dir>                     ★
ros2 bag info <bag_dir>                     ★
```

Record a camera session on Wednesday and you can develop Tasks 4–6 without the hardware.

## GUI tools

```bash
rqt_graph                                     # node/topic graph
rqt                                         ★ # plugin host: plots, param editor, logs
rqt_console                                 ★ # filterable log viewer
rviz2
ros2 run rqt_reconfigure rqt_reconfigure    ★ # live parameter tuning
```

## Diagnostic order — memorise this

```
1. ros2 node list                  is it running at all?
2. ros2 topic list / echo          is data flowing?
3. ros2 topic info -v              do the QoS profiles match?
4. ros2 run tf2_tools view_frames  is the frame tree connected?
5. rqt_graph                       is it wired the way I think?
```

Ninety per cent of this course's problems are answered by one of those five.

---

# 3. Resource map

You asked for concepts mapped to videos, lectures, and book chapters. The archive contains lectures and exactly one video (`robot-welding-example.mp4`) and no books — so the table below covers the course material *and* the external sources that fill the gaps.

## 3.1 Concept → course material

| Concept | Where in the archive | File | Exercise | Guide § |
|---|---|---|---|---|
| What ROS 2 is | Intro, slides 8–9 | `01_Monday/01_Introduction/01_Introduction.pdf` | — | SG §1.1 |
| Linux basics | Intro, slides 6–7 + Cheat Sheet | `01_Introduction.pdf` · `02-ros-project/ROS Cheat Sheet.pdf` | — | SG §1.6 |
| Packages | Deck 02, slides 1–2 | `01_Monday/02_Packages_Workspace/02_packages_workspaces.pdf` | Ex 01 | SG §2.1 |
| Workspaces, colcon | Deck 02, slides 3–5 | `02_packages_workspaces.pdf` | Ex 01, 02 | SG §2.2 |
| Sourcing, overlay/underlay | Deck 02, slide 5 | `02_packages_workspaces.pdf` | Ex 01 | SG §1.5 |
| Nodes | Deck 03, slides 2–3, 9 | `01_Monday/03_Nodes-Parameters-Launchfiles/03_Nodes-Parameters-LaunchFiles.pdf` | Ex 02 | SG §2.3 |
| Timers | Deck 04, slide 3 (line 7) | `01_Monday/04_topics_messages_publisher/04_Topics-Messages-Publisher.pdf` | Ex 03 | SG §2.4 |
| Launch files | Deck 03 slides 4, 10; Deck 07 slides 10–13 | `03_Nodes-Parameters-LaunchFiles.pdf` · `07_URDF.pdf` | Ex 02, 03, 04, 06 | SG §2.5 |
| `setup.py` | Deck 03, slide 11 | `03_Nodes-Parameters-LaunchFiles.pdf` | Ex 02+ | SG §2.6 |
| Topics | Deck 04, slide 2 | `04_Topics-Messages-Publisher.pdf` | Ex 03 | SG §2.7 |
| Messages / interfaces | Deck 04, slides 4–6 | `04_Topics-Messages-Publisher.pdf` | Ex 03 | SG §2.8 |
| Publishers | Deck 04, slides 3, 11, 13 | `04_Topics-Messages-Publisher.pdf` | Ex 03 | SG §2.9 |
| Subscribers | Deck 05, slides 2–3, 6 | `01_Monday/05_subscriber/05_Subscriber.pdf` | Ex 04 | SG §2.10 |
| `rqt_graph` | Deck 05, slide 4 | `05_Subscriber.pdf` | Ex 04 | SG §2.10 |
| RViz | Deck 06, all 6 slides | `01_Monday/06_RViz/06_RVIZ.pdf` | Ex 05 | SG §2.11 |
| URDF links/joints | Deck 07, slides 5–9 | `01_Monday/07_URDF/07_URDF.pdf` | Ex 06 | SG §2.12 |
| `robot_state_publisher`, tf | Deck 07, slides 10–13 | `07_URDF.pdf` | Ex 06 | SG §2.12 |
| Custom messages | Tuesday doc 1, whole file | `01-basics/02_Tuesday/01-ROS2-Custom-Messages.md` | Tue 1 | SG §3.2 |
| Build types | Tuesday doc 1, "Excurse package build types" | `01-ROS2-Custom-Messages.md` | Tue 1 | SG §3.2 |
| Services | Tuesday doc 2, whole file | `01-basics/02_Tuesday/02-ROS2-Services.md` | Tue 2 | SG §3.3 |
| `package.xml` / `CMakeLists.txt` | Tuesday doc 2, "Excurse package files" | `02-ROS2-Services.md` | Tue 2 | SG §2.1, §3.2 |
| Actions | Tuesday doc 3, whole file | `01-basics/02_Tuesday/03-ROS2-Actions.md` | Tue 3 | SG §3.4 |
| Parameters | Tuesday doc 3, "Excurse ROS2 Node Parameters" | `03-ROS2-Actions.md` | Tue 3 | SG §3.5 |
| Topic vs service vs action | Tuesday doc 3, "Summary" | `03-ROS2-Actions.md` | — | SG §3.1 |
| **QoS** | *not covered anywhere* | — | — | SG §1.4 |
| **DDS / discovery** | *not covered anywhere* | — | — | SG §1.3 |
| **Executors** | *not covered anywhere* | — | — | SG §2.3 |
| MoveIt 2 | Project brief, Tasks 1, 4, 5 | `02-ros-project/ros_project.pdf` | Project | PG Task 1 |
| Camera calibration | Project brief, Task 2 | `ros_project.pdf` | Project | PG Task 2 |
| AprilTags | Project brief, Task 3 | `ros_project.pdf` | Project | PG Task 3 |
| Planning scene | Project brief, Task 4 | `ros_project.pdf` | Project | PG Task 4 |
| tf2 in practice | `tf2_basics` package (on the lab machines, not in the zip) | — | Project | SG §2.12, PG Tasks 3, 6 |
| Target result | 93-second demo video | `02-ros-project/robot-welding-example.mp4` | Project | PG presentation |

All Monday paths are relative to `01-basics/`. Every deck exists as both `.pdf` and `.pptx`.

SG = Study Guide · PG = Project Guide

## 3.2 Concept → book chapters

Two books are worth owning. Both are current for ROS 2.

**📕 *Mastering ROS 2 for Robotics Programming*, 4th ed. — Lentin Joseph & Jonathan Cacace (Packt, 2025).**
Updated specifically for **ROS 2 Jazzy**, the exact distro of your course. Practical and project-oriented; the closest match to this course's style. Covers ROS 2 fundamentals, URDF/simulation, MoveIt 2 manipulation, and ROS 2 Control — i.e. both your Monday material and your project.
→ Best fit for: **the whole course**, and especially the manipulator/MoveIt chapters for the project.

**📗 *A Concise Introduction to Robot Programming with ROS 2*, 2nd ed. — Francisco Martín Rico (Chapman & Hall/CRC, 2025).**
More conceptual and better written on architecture. Its chapter structure:

| Chapter | Maps to |
|---|---|
| 1. Introduction | SG §1.1–1.2 — the Community / Computation Graph / Workspace framing this guide borrows |
| 2. First Steps with ROS 2 | Monday: packages, workspaces, nodes, topics (Ex 01–04) |
| 3. First Behavior: Avoiding Obstacles with FSMs | Ex 04's pipeline, generalised |
| **4. The TF Subsystem** | **Ex 06 + project Tasks 3, 4, 6 — the best single treatment of tf2 in print** |
| 5. Reactive Behaviors | Subscriber-driven design, Deck 05 sl. 3 |
| 6. Behavior Trees | Beyond this course; useful for the teaching-node state machine |
| **7. Deep ROS 2** | **Executors, callback groups, QoS, real-time — everything the decks omit (SG §1.3, §1.4, §2.3)** |
| 8. Contributing to ROS 2 | — |

→ Best fit for: **chapters 4 and 7**, which cover the two biggest gaps in your course material.

**Also worth knowing:** *Programming Robots with ROS* (Quigley, Gerkey, Smart — O'Reilly) is excellent but **ROS 1 only**. Useful for concepts, misleading for syntax. Given errata #1–#23 above, avoid mixing ROS 1 sources into this course.

## 3.3 Concept → official documentation

The ROS 2 docs are genuinely good and version-pinned. Always append `/en/jazzy/` — Humble examples differ subtly.

| Topic | URL |
|---|---|
| Jazzy tutorials index | `https://docs.ros.org/en/jazzy/Tutorials.html` |
| Creating a workspace | `.../Tutorials/Beginner-Client-Libraries/Creating-A-Workspace/Creating-A-Workspace.html` |
| Creating a package | `.../Tutorials/Beginner-Client-Libraries/Creating-Your-First-ROS2-Package.html` |
| Publisher/subscriber (Python) | `.../Writing-A-Simple-Py-Publisher-And-Subscriber.html` |
| Service/client (Python) | `.../Writing-A-Simple-Py-Service-And-Client.html` |
| Custom interfaces | `.../Custom-ROS2-Interfaces.html` |
| Creating an action | `.../Tutorials/Intermediate/Creating-an-Action.html` |
| **XML launch files** | `.../Tutorials/Intermediate/Launch/Using-Substitutions.html` and the launch file docs — **the format your course uses, but most online examples use Python** |
| **QoS settings** | `.../Concepts/Intermediate/About-Quality-of-Service-Settings.html` |
| **Executors** | `.../Concepts/Intermediate/About-Executors.html` |
| URDF tutorials | `.../Tutorials/Intermediate/URDF/URDF-Main.html` |
| tf2 tutorials | `.../Tutorials/Intermediate/Tf2/Tf2-Main.html` |
| `rclpy` API | `https://docs.ros.org/en/jazzy/p/rclpy/` |
| MoveIt 2 docs | `https://moveit.picknik.ai/` (concepts, how-to guides, tutorials) |
| `moveit_py` API | `https://docs.ros.org/en/jazzy/p/moveit_py/` |
| Package index | `https://index.ros.org` — filter by distro before getting excited |
| REP-103 (units & frames) | `https://ros.org/reps/rep-0103.html` — why x is forward, z is up, angles in radians |
| REP-105 (frame naming) | `https://ros.org/reps/rep-0105.html` — `map`, `odom`, `base_link` conventions |

> ⚠️ **The single biggest documentation trap in this course:** almost every launch-file example online is written in **Python** (`.launch.py`), while your course uses **XML**. They are not interchangeable syntax. Search specifically for "ROS 2 XML launch" and use the substitutions page linked above.

## 3.4 Videos

The archive contains one video: `02-ros-project/robot-welding-example.mp4` (9 MB) — the target result of the project. **Watch it on Wednesday morning**; it is the fastest way for the group to agree on what "finished" looks like.

For everything else, external video:

| Channel / series | Best for | Note |
|---|---|---|
| **Articulated Robotics** (Josh Newans) | **URDF, tf2, robot_state_publisher, RViz** — the clearest visual explanation of link/joint/frame relationships anywhere. Directly targets Exercise 06's confusion. | Free YouTube series, ROS 2 |
| **Robotics Back-End** (Edouard Renard) | Nodes, topics, services, actions, parameters — matches the Monday/Tuesday sequence closely | YouTube + paid Udemy course, Jazzy-current |
| **Automatic Addison** (written + video) | MoveIt 2 with ROS 2 Jazzy, robot arm configuration | Directly relevant to project Task 1 |
| **ROSCon talks** (`roscon.ros.org`, all on YouTube) | Architecture and design rationale; MoveIt and tf2 deep dives | Free, high quality |
| **MoveIt tutorials** | Planning scene, MoveItPy | Written, at `moveit.picknik.ai` |

## 3.5 A reading order

If you want to consolidate the week in about six focused hours:

1. **Study Guide Part I** (foundations) — the layer the decks assume but never teach.
2. **Redo Exercise 02 and 03 from memory**, without the solution files. The muscle memory of workspace → package → node → entry point → build → source → run is worth more than any reading.
3. **Study Guide §2.12 + Articulated Robotics' URDF/tf videos**, then redo Exercise 06 with the corrected geometry. tf is the concept that makes or breaks the project.
4. **Martín Rico ch. 7 ("Deep ROS 2")** for executors and QoS — the two things that will otherwise cost you a silent afternoon.
5. **Project Guide, Tasks 0–3**, plus the `tf2_basics` package in your project material.
6. **MoveIt concepts page** at `moveit.picknik.ai`, then Project Guide Tasks 4–7.

---

## Closing note on the material

The errata list is long, but the course design underneath it is sound: the Monday–Tuesday sequence introduces exactly the eleven primitives the project needs, in the order the project needs them, and the project is a genuine integration exercise rather than a toy. The bugs are almost all ROS 1 residue from a port, and now that you can recognise the pattern — `rospy`, `devel/`, `chmod +x`, `catkin`, running `.py` files directly — you can spot the rest on sight.
