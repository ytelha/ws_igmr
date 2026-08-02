# ROS 2 Course — Map & Resource Index

**Course:** ROS 2 (Jazzy Jalisco), IGMR — Institute for Mechanism Theory, Machine Dynamics and Robotics, RWTH Aachen University
**Archive:** `Heres_all_the_course_material_youll_need-20250707.zip` (32 files, ~35 MB)

---

## 1. What is actually in the archive

### `01-basics/01_Monday/` — Lectures + exercises, day 1

| # | File | Pages | What it covers |
|---|------|-------|----------------|
| 01 | `01_Introduction/01_Introduction.pdf` | 15 | Course structure, Linux primer, "what is ROS 2" live demo (slides 10–15 are screenshots only) |
| 02 | `02_Packages_Workspace/02_packages_workspaces.pdf` + `.pptx` | 6 | Packages, colcon workspace, `colcon build`, sourcing. **Ends with Exercise 01** |
| 03 | `03_Nodes-Parameters-Launchfiles/…pdf` + `.pptx` | 11 | Nodes, `rclpy` skeleton, XML launch files, `setup.py`. **Exercises 2.1–2.3** |
| 04 | `04_topics_messages_publisher/…pdf` + `.pptx` | 13 | Topics, message types, publishers, timers, introspection. **Exercises 3.1–3.3** |
| 05 | `05_subscriber/05_Subscriber.pdf` + `.pptx` | 8 | Subscribers, callbacks, a 3-node laser→distance→cmd_vel scenario. **Exercise 4, Tasks 1–3** |
| 06 | `06_RViz/06_RVIZ.pdf` + `.pptx` | 6 | RViz2 panels and philosophy ("a view of topics, *not* a simulator"). No written exercise |
| 07 | `07_URDF/07_URDF.pdf` + `.pptx` | 14 | URDF links/joints/geometry, the `robot_state_publisher` launch file. **Exercise 6** |
| — | `01_Monday_Exercise0{1,2,3,4,6}_SolutionSteps.{md,pdf}` | — | Official step-by-step solutions. **Note: there is no Exercise 05 file** — slot 5 is the RViz "play around" session |

### `01-basics/02_Tuesday/` — Self-contained written tutorials, day 2

| File | Pages | What it covers |
|------|-------|----------------|
| `01-ROS2-Custom-Messages.{md,pdf}` | 3 | `.msg` files, `ament_cmake` vs `ament_python`, `rosidl_generate_interfaces` |
| `02-ROS2-Services.{md,pdf}` | 8 | `.srv` files, service server, service client, `package.xml`/`CMakeLists.txt`/`setup.py` roles |
| `03-ROS2-Actions.{md,pdf}` | 11 | `.action` files, action server with feedback, action client, node parameters, services-vs-actions summary |

### `02-ros-project/` — The 2-day group project (Wed–Fri)

| File | What it is |
|------|-----------|
| `ros_project.pdf` (14 p) | The full project brief: **Tasks 0–7**, welding application on a UR arm with AprilTag-taught paths |
| `robot-welding-example.mp4` (93 s) | **The only video in the archive.** The target result — what your weld path should look like |
| `ROS Cheat Sheet.pdf` (1 p) | One-page command reference (Keynote export, 1920×1080) |

### What is **not** in the archive

The exercises constantly refer to pre-made packages that live on the lab machines at
`~/materials/course_material/01-basics/01_Monday/src` — **these are not in the zip**:

- `given_printer_pkg` (executable `given_printer`)
- `given_topic_pkg` (executables `topic_pub`, `topic_sub`)
- `car_pkg` (executable `vel_cmd_pub`)
- `given_robot_description` (URDF + `given_robot_urdf_launch.launch` + `config.rviz`)
- Project starter packages: `robot_launcher`, `camera_bringup`, `camera_bag`, `webcam_launch`, `tf2_basics`, `robot_environment`, `ur_mover`, `ur_executor`, `welding_robot_msgs`

➡️ `ROS2_Exercise_Solutions.md` gives complete, runnable code for **everything you were asked to write**. Where an exercise depends on a lab-machine package (`topic_pub`, `topic_sub`, `vel_cmd_pub`, `given_robot_description`), the solution says exactly what that package provides so you can stub it in a few lines if you are working off the lab image. Use `ros2 pkg executables <pkg>` on the lab machine to confirm the real executable names — the slides and the exercise files disagree with each other in two places (errata #7, #8).

---

## 2. Course timetable (from Introduction, slide 3)

| Mon | Tue | Wed | Thu | Fri |
|-----|-----|-----|-----|-----|
| File structure, communication | Actions, services | Project part 1 | Project part 2 | Project completion |
| Lecture-heavy | Lecture-heavy | Exercise-heavy | Exercise-heavy | Exercise-heavy |

The stated design: **theory front-loaded Monday/Tuesday, then it flips to hands-on** for the welding project.

---

## 3. Concept → Resource map

"Lectures" = the archive. "Docs" = official ROS 2 Jazzy documentation (`docs.ros.org/en/jazzy/`). "Book" = external reading, **not included in the archive** — see §4.

| # | Concept | In the archive | Official docs path | Book chapter |
|---|---------|----------------|--------------------|--------------|
| 1 | Linux shell basics (`cd`, `ls`, `pwd`, `mkdir`, `gedit`, `chmod`) | Intro slide 7; Cheat Sheet §"Linux Commands" | — | Martín Rico ch. 1 |
| 2 | What ROS 2 is (middleware, not an OS) | Intro slide 9 | *Concepts → Basic* | Martín Rico ch. 1; Mastering ROS 2 ch. 1 |
| 3 | DDS / discovery / no `roscore` | *not covered* — see Study Guide §1.3 | *Concepts → Internal → About DDS* | Martín Rico ch. 1 |
| 4 | Package | Lecture 02, slides 2, 6 | *Tutorials → Creating a package* | Martín Rico ch. 2 |
| 5 | Colcon workspace, build, source | Lecture 02, slides 3–5 | *Tutorials → Using colcon* | Martín Rico ch. 2 |
| 6 | `package.xml` / `setup.py` / `CMakeLists.txt` | Tuesday doc 2 (`02-ROS2-Services.md`) §"Excurse package files"; Lecture 03 slide 11 | *Tutorials → Creating a package* | Mastering ROS 2 ch. 2 |
| 7 | Build types `ament_python` / `ament_cmake` | Tuesday doc 1 (`01-ROS2-Custom-Messages.md`) §"Excurse package build types" | *Concepts → Build system* | — |
| 8 | Node | Lecture 03, slides 2–3, 9 | *Concepts → Nodes*; *Tutorials → Writing a simple publisher (Py)* | Martín Rico ch. 3 |
| 9 | `rclpy` lifecycle (`init`/`spin`/`shutdown`) | Lecture 03, slides 2, 9 | *rclpy API docs* | Martín Rico ch. 3 |
| 10 | Launch files (XML) | Lecture 03, slides 4, 10; Ex. 02 | *Tutorials → Launch → Creating launch files*; *→ Using XML* | Martín Rico ch. 4 |
| 11 | Node parameters | Tuesday doc 3 (`03-ROS2-Actions.md`) §"Excurse ROS2 Node Parameters" | *Tutorials → Using parameters* | Martín Rico ch. 4 |
| 12 | Topics | Lecture 04, slide 2 | *Concepts → Topics* | Martín Rico ch. 3 |
| 13 | Publisher + timer | Lecture 04, slides 3, 11 | *Tutorials → Writing a simple publisher* | Martín Rico ch. 3 |
| 14 | Subscriber + callback | Lecture 05, slide 2 | *Tutorials → Writing a simple subscriber* | Martín Rico ch. 3 |
| 15 | Message types, `std_msgs`, `geometry_msgs/Twist` | Lecture 04, slides 4–6 | *Concepts → Interfaces* | Martín Rico ch. 3 |
| 16 | QoS (the "`10`" argument) | *not covered* — see Study Guide §1.4 | *Concepts → About QoS settings* | Mastering ROS 2 ch. 3 |
| 17 | Introspection (`ros2 topic/node info`, `rqt_graph`) | Lecture 04 slides 2, 5–6; Lecture 05 slide 4 | *Tutorials → Understanding topics* | Martín Rico ch. 3 |
| 18 | Custom messages (`.msg`) | Tuesday doc 1 (`01-ROS2-Custom-Messages.md`), whole file | *Tutorials → Custom interfaces* | Martín Rico ch. 5 |
| 19 | Services (`.srv`, server, client) | Tuesday doc 2 (`02-ROS2-Services.md`), whole file | *Tutorials → Writing a service and client (Py)* | Martín Rico ch. 5 |
| 20 | Actions (`.action`, goal/result/feedback) | Tuesday doc 3 (`03-ROS2-Actions.md`), whole file | *Tutorials → Creating an action*; *→ Writing an action server/client* | Martín Rico ch. 6 |
| 21 | URDF (links, joints, geometry) | Lecture 07, slides 3, 5–9 | *Tutorials → URDF → Building a visual robot model* | Martín Rico ch. 7; Mastering ROS 2 ch. 4 |
| 22 | `robot_state_publisher`, `/tf`, TF2 | Lecture 07, slides 10–11 (launch file); project Task 3/6 hints | *Concepts → TF2*; *Tutorials → tf2* | Martín Rico ch. 7 |
| 23 | RViz2 | Lecture 06, whole deck | *Tutorials → RViz* | Mastering ROS 2 ch. 4 |
| 24 | Installing packages (`apt` vs `git clone`) | Project Task 0 | *Installation*; *Tutorials → Creating a workspace* | — |
| 25 | MoveIt / MoveItPy planning + execution | Project Tasks 1, 5 | `moveit.picknik.ai` → *Concepts*, *MoveItPy tutorial* | Mastering ROS 2 ch. 10 |
| 26 | Planning scene / collision objects | Project Task 4 | MoveIt → *Planning Scene Monitor* | Mastering ROS 2 ch. 10 |
| 27 | Camera driver (`usb_cam`), calibration | Project Task 2 | `usb_cam` README; *image_pipeline* docs | Mastering ROS 2 ch. 8 |
| 28 | AprilTag pose estimation (`apriltag_ros`) | Project Task 3 | `apriltag_ros` README | — |

---

## 4. External resources (not in the archive)

The archive has **no book chapters and no lecture videos** — only the 93-second welding demo clip. If you want a book to sit alongside these slides:

**Primary recommendation — matches this course's distro exactly:**
*Mastering ROS 2 for Robotics Programming*, 4th ed., Lentin Joseph & Jonathan Cacace (Packt, 2025). Updated specifically for **ROS 2 Jazzy** — the version on your laptops. Practical and project-shaped: fundamentals, URDF/simulation, MoveIt 2 manipulation, ROS 2 Control. Covers both halves of your week.

**Best conceptual companion:**
*A Concise Introduction to Robot Programming with ROS 2*, 2nd ed., Francisco Martín Rico (Chapman & Hall/CRC, 2025). Stronger on architecture and reasoning. Two chapters are worth the price on their own:
- **ch. 4, The TF Subsystem** — the clearest treatment of tf2 in print; directly fixes Exercise 06 and project Tasks 3/4/6
- **ch. 7, Deep ROS 2** — executors, callback groups, QoS, real-time; i.e. every gap in the slide decks

(The 1st edition, 2022, is also fine — chapter numbering differs slightly.)

**Use with caution:**
- *Programming Robots with ROS* (Quigley, Gerkey, Smart — O'Reilly) is excellent prose on topics/services/actions/TF, but it is **ROS 1 only**. Given that your course material already contains ROS 1 leftovers (see the errata file), mixing in more ROS 1 sources is a bad trade.

**Free and authoritative — use these over any book for API details:**
- `docs.ros.org/en/jazzy/` — the tutorials are the reference implementation of everything in lectures 02–05.
- `docs.ros.org/en/jazzy/Concepts.html` — the conceptual pages fill the gaps this course skips (DDS, QoS, executors).
- `moveit.picknik.ai` — required for project Tasks 1, 4, 5.

**Video:** Josh Newans' *Articulated Robotics* series and The Construct's channel are the two most-used free video courses for exactly this material (URDF → TF → RViz → control). Neither is part of your course package.

> ⚠️ **Distro note.** Your course is on **Jazzy Jalisco**, released May 2024 and supported until **May 2029**, so it is still current. Newer releases exist (Kilted Kaiju, May 2025; Lyrical Luth, May 2026), but stay on Jazzy — the project laptops, drivers and `ros-jazzy-*` packages are pinned to it. Some slides link to *Humble* documentation; those pages are nearly identical for the topics covered, but prefer the Jazzy URLs.

---

## 5. Suggested study order

If you want to consolidate the week in roughly six focused hours:

1. **Study Guide, Part I (Foundations)** — the layer the decks assume but never teach: what ROS 2 is, computation graph vs workspace, DDS, QoS, sourcing. Do not skip; ~80 % of beginner errors live here.
2. **Exercise 01 and 02**, redone from memory without the solution files. The muscle memory of *create → build → source → run* is worth more than any reading.
3. **Study Guide §§2.7–2.10** (topics, messages, pub/sub) → **Exercises 03 and 04**.
4. **Study Guide §§3.1–3.5** (interfaces, services, actions, parameters) → **Tuesday walkthroughs**.
5. **Study Guide §2.12 + Articulated Robotics' URDF/tf videos** → **Exercise 06** with the corrected geometry. tf is the concept that makes or breaks the project.
6. **Martín Rico ch. 7** for executors and QoS — the two things that will otherwise cost you a silent afternoon.
7. **Project Guide, Tasks 0–3** + the `tf2_basics` package from the project material.
8. **MoveIt concepts page** at `moveit.picknik.ai` → **Project Guide, Tasks 4–7**.

Keep the **errata file** open throughout. The slides contain roughly two dozen real bugs, and knowing which ones will waste your afternoon is worth more than any tutorial.

---

## 6. Files in this study pack

| File | Purpose |
|------|---------|
| `00_Course_Map_and_Resource_Index.md` | This file — archive inventory, timetable, concept→resource map, reading order |
| `ROS2_Course_Study_Guide.md` | Every concept from first principles, in dependency order, cross-referenced to the slide decks. **Start here.** |
| `ROS2_Exercise_Solutions.md` | Complete worked solutions to Exercises 01–06 and the three Tuesday walkthroughs, plus answers to every open question the material poses |
| `ROS2_Welding_Project_Guide.md` | Project Tasks 0–7: MoveIt 2, camera calibration, AprilTags, planning scene, action server, teaching node, plus a two-day work plan and presentation checklist |
| `ROS2_Errata_and_Reference.md` | ~23 bugs in the course material with fixes, expanded command reference, full external resource map |
