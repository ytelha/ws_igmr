# welding_common

Shared support library. **No nodes, no executables** — just code that more
than one package needs.

It exists because the MoveIt configuration dictionary was previously
copy-pasted, verbatim and at ~60 lines, into both `ur_mover` and
`robot_environment`, and the two copies had started to drift. Shared code goes
in a library package.

## `moveit_config.py`

```python
from welding_common.moveit_config import build_ur_moveit_config

config = build_ur_moveit_config(ur_type="ur7e", velocity_scaling=0.2)
moveit = MoveItPy(node_name="my_node_moveit", config_dict=config)
```

`MoveItPy` does not read the running `move_group`'s parameters — it builds its
own MoveIt stack — so every process that instantiates it must be handed a
complete configuration.

Two planning pipelines are configured on purpose:

| Pipeline | What it is | When it is used |
|---|---|---|
| `pilz_ind` | Deterministic `PTP` / `LIN` / `CIRC` primitives | Always, for welding. A weld needs a straight predictable line. |
| `ompl` | Sampling-based | Opt-in fallback only (`allow_ompl_fallback`). Finds *some* collision-free path; its shape is not guaranteed. |

The Pilz pipeline deliberately omits `AddTimeOptimalParameterization` from its
response adapters: Pilz already emits a fully time-parameterised trajectory
that respects the requested Cartesian primitive, and re-parameterising it
would discard the constant-velocity profile a weld needs.

Building the config **inside a function** rather than at import time is
deliberate — it runs `xacro` and touches the filesystem, so at module scope a
missing `ur_moveit_config` becomes an `ImportError` pointing at the wrong line.

## `geometry.py`

| Function | Purpose |
|---|---|
| `quaternion_from_rpy(r, p, y)` | Fixed-axis RPY → `(x, y, z, w)`, ZYX convention — the same one `tf_transformations` and `static_transform_publisher` use |
| `quaternion_msg(r, p, y)` | The same, as a `geometry_msgs/Quaternion` |
| `quaternion_slerp(q0, q1, t)` | Spherical interpolation, for the orientation-interpolation bonus task |
| `make_pose(x, y, z, r, p, y)` | A `Pose` with every field an explicit `float` |
| `distance(a, b)` | Euclidean distance between two `Point` messages |
| `TOOL_POINTING_DOWN` | `(1, 0, 0, 0)` — the welding orientation, precomputed |

Two notes worth internalising:

**Why not `tf_transformations`.** It is an optional apt package that depends on
`transforms3d`; a missing wheel is a confusing `ImportError` in the middle of a
demo. The arithmetic needed here is a dozen lines.

**Why `make_pose` exists.** `rclpy` type-checks message assignment: a Python
`int` or a `numpy.float32` in a `float64` field raises `AssertionError` at
publish time, a long way from the line that caused it. Funnelling pose
construction through one helper makes that whole class of bug impossible.

**Why SLERP and not lerp.** Component-wise linear interpolation of quaternions
gives non-uniform angular velocity and unnormalised quaternions. It looks like
it works until it doesn't.

## `mesh_loader.py`

```python
from welding_common.mesh_loader import load_mesh
mesh = load_mesh("/path/welding_nozzle.stl", scale=0.01)   # cm → m
```

Parses STL directly — binary and ASCII, auto-detected by checking the header's
triangle count against the file length — and de-duplicates vertices (6900 → 1142
for the project's nozzle, which matters because every planning query
collision-checks against the result). `pyassimp` is used only as a fallback for
non-STL formats, so the planning scene works on a clean install with no extra
apt packages.

`scale` is almost never 1.0: CAD tools export STL in millimetres or
centimetres, ROS works in metres. The project's `welding_nozzle.stl` is in
centimetres — roughly 6.3 × 9.9 × 6.3 units for a 99 mm long, 63 mm diameter
nozzle — hence `0.01`.
