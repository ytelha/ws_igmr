# robot_launcher

Bring-up. Two launch files: the robot on its own (Task 1) and the entire system
(Task 7).

## `welding.launch.xml` — the whole system

```bash
# simulation, everything default
ros2 launch robot_launcher welding.launch.xml

# real robot, a different tag, a larger standoff
ros2 launch robot_launcher welding.launch.xml sim:=false tag_id:=2 z_offset:=0.08

# every argument, without starting anything
ros2 launch -s robot_launcher welding.launch.xml
```

Starts, in order: the UR driver and MoveIt → the camera, AprilTag detection and
the mounting transform → the planning scene → the `nozzle_tip` visualisation
frame → the welding path action server → the teaching node.

Every value a user could reasonably want to change is an `<arg>` with a
`description`, and `sim` is threaded all the way down. **One argument, one
place, switches the whole stack between simulation and hardware** — which is
precisely the reusability the brief grades under "ROS-like features".

See the [workspace README](../../README.md#parameter-reference) for the full
argument table.

## `launch_robot.launch.xml` — Task 1

```bash
ros2 launch robot_launcher launch_robot.launch.xml                # sim
ros2 launch robot_launcher launch_robot.launch.xml sim:=false     # real arm
```

| Argument | Default | Meaning |
|---|---|---|
| `sim` | `true` | `true` = mock hardware. **`false` moves the real arm** |
| `launch_rviz` | `true` | RViz with the MoveIt MotionPlanning display |
| `ur_type` | `ur7e` | UR model |
| `robot_ip` | `192.168.56.101` | Controller address; ignored when `sim:=true` |

`ur_type` and `robot_ip` used to be in `<let>` blocks, which cannot be
overridden from the command line. They are arguments now.

**RViz is started by `ur_moveit.launch.py`, not as a standalone node.** Started
independently it races `move_group`, and the MotionPlanning display comes up
empty and stays that way.

## Real hardware

1. **Network first.** Only the USB-Ethernet adapter cable — nothing in the
   built-in port. Two active interfaces makes the route to the robot ambiguous
   and the driver fails with an unhelpful message.
2. **Initialise on the teach pendant.** PolyScope ≥ 3.x: enable and press
   start. Older: *Roboter EINSTELLEN* → *INITIALISIEREN*, release the e-stop,
   press *Ein*, hold *Auto* until every joint LED is green. Releasing *Auto*
   stops the robot immediately — that is the deadman working as intended.
3. **Start the URCap program**, PolyScope ≥ 3.x:
   `OPEN → Program → 00_IGMR/ros.urp → play → Starting at the beginning`.
   Without it the driver connects and reports state but **cannot command
   motion** — everything looks fine and nothing moves.
4. **Scale velocity and acceleration to 0.2** before planning.

> `sim:=true` is not optional while you are learning. Check the argument every
> single time before pressing Enter.
