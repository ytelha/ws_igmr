# robot_environment

Task 4: populate the MoveIt planning scene, so that MoveIt collision-checks
against the parts of the cell that are not in the URDF.

```bash
ros2 launch robot_environment scene_setup.launch.xml     # scene only
ros2 launch robot_environment safety.launch.xml          # robot + camera + tags + scene
ros2 run    robot_environment scene_setup
```

## The concept

MoveIt only avoids what it knows about. Out of the box it knows the robot's own
links (URDF) and which pairs may touch (SRDF). It knows nothing about the plate
the robot stands on, the camera rig, or the **welding nozzle bolted to the
flange** — and the nozzle is the part that will hit something first.

**Until this node has run, collision avoidance in this cell is largely
fictional.**

Two kinds of object, and the difference is the whole point of the task:

| | Collision object | Attached collision object |
|---|---|---|
| Frame | fixed in the world | attached to a robot link |
| Moves with the arm? | no | **yes** |
| Use for | table, walls, fixtures | **the welding nozzle**, grippers, carried parts |

The nozzle is *attached* to `tool0`. An attached object travels with the link
and is excluded from colliding with the links named in `touch_links` — which is
exactly right, since the nozzle is bolted to the flange and touching it is not
a collision.

## Verify it — do not skip this

```bash
ros2 launch robot_launcher launch_robot.launch.xml sim:=true
ros2 launch robot_environment scene_setup.launch.xml
```

In RViz's MotionPlanning display, enable **Scene Geometry**. The plate and the
nozzle should appear. Then deliberately drag the interactive marker into the
plate and press Plan.

**MoveIt must fail to find a plan.** If it happily plans straight through, your
object was never applied — and you have just learned that in simulation on
Thursday rather than with a real arm on Friday.

## Parameters

| Parameter | Default | Meaning |
|---|---|---|
| `ur_type` | `ur7e` | UR model |
| `tool_link` | `tool0` | Link the nozzle is attached to |
| `nozzle_mesh` | `welding_nozzle.stl` | File in `meshes/` |
| `nozzle_mesh_scale` | `0.01` | The STL is in centimetres |
| `attach_nozzle` | `true` | |
| `add_ground_plate` | `true` | |
| `ground_frame` | `base_link` | Frame the plate is placed in |
| `ground_size` | `[1.5, 1.5, 0.02]` | x, y, thickness — metres |
| `ground_position` | `[0.0, 0.0, -0.011]` | Centre. Chosen so the top surface sits 1 mm **below** the robot base |

> The ground plate defaults are a sensible guess, not a measurement of your
> bench. If the top surface ends up above z = 0 the robot base is inside it and
> **every plan fails** — the node logs a warning when that happens, but measure
> your cell and set the parameters properly.

## The mesh

`welding_nozzle.stl` is 2300 triangles, modelled in centimetres, extending
99 mm along +y from its origin with a 63 mm diameter. It is rotated +90° about
x when attached, so it points down the tool's +z approach axis, and offset by
1 mm for the mounting face.

Loading goes through `welding_common.mesh_loader`, which parses STL directly
(no `pyassimp` needed) and de-duplicates vertices — 6900 → 1142 here, which
matters because every planning query collision-checks against the result.

If the mesh cannot be loaded the node logs an error and **continues without the
nozzle**, saying clearly that collision checking around the tool is now
incomplete. Failing loudly but continuing is the right trade-off: you still get
the plate, and you know exactly what you are missing.

## Cleanup

On shutdown the node detaches the nozzle and removes both objects, so a
relaunch starts from a clean scene. Note that an attached object must be
`DETACH`ed before it can be removed — `remove_world_object()` does not touch
attached objects at all.
