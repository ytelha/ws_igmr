# welding_robot_msgs

The interface contract for the welding project. This package contains no
code — only message and action definitions — and that is the point: it is what
lets the perception half and the motion half of the team work in parallel.
Agree it on Wednesday morning and neither side has to wait for the other.

## `WeldingPath.action`

Plan and execute a whole taught path in one goal.

```
# Goal
geometry_msgs/PoseStamped[] waypoints          # tool goal poses, in order
TrajectoryType[]            segment_types      # empty ⇒ every segment LINEAR
geometry_msgs/PoseStamped[] auxiliary_poses    # arc centre / interim point
float64 velocity_scaling 0.2
float64 acceleration_scaling 0.2
---
# Result
bool    success
string  message                 # always populated on failure
int32   waypoints_completed
---
# Feedback
int32   current_waypoint        # 1-based
int32   total_waypoints
string  status                  # "planning" | "executing" | "reached"
```

### Why an action

Straight from the Tuesday summary table:

- Arm motion takes **seconds to minutes** → not a service, the client would block.
- You want **progress feedback** → not a service, not a topic.
- You **must be able to cancel** a moving arm → only actions have this built in.

### Why the whole path in one goal

Feedback and cancellation only mean something at path scale. One goal per
waypoint would give you a cancel that stops one segment and then starts the
next, which is not what "stop" means when an arm is moving.

### Why `PoseStamped` and not bare floats

The `header.frame_id` travels with the data, so a pose can never be silently
interpreted in the wrong frame. The server rejects a waypoint with an empty
`frame_id` rather than guessing.

### Optional arrays

`segment_types` and `auxiliary_poses` are each either **empty** or **exactly
the same length as `waypoints`**. Anything else is rejected by the goal
callback with a message saying which length it got and which it expected.

## `TrajectoryType.msg`

```
uint8 POINT_TO_POINT = 0        # Pilz "PTP"  - joint space, fastest
uint8 LINEAR = 1                # Pilz "LIN"  - straight Cartesian line
uint8 CIRCLE_WITH_CENTER = 2    # Pilz "CIRC" - auxiliary pose is the centre
uint8 CIRCLE_WITH_INTERIM = 3   # Pilz "CIRC" - auxiliary pose lies on the arc
uint8 HOME = 4                  # SRDF named state; the waypoint pose is ignored

uint8 value
```

The values map onto Pilz Industrial Motion Planner command names, which is why
"arcs between taught points" is a planner configuration choice here rather
than a custom interpolation algorithm.

`POINT_TO_POINT` is deliberately **0**, so a zero-initialised (unset)
`TrajectoryType` is a safe, always-plannable motion rather than an invalid
value. The original numbered them from 1, which made the default invalid.

## Using it

```bash
ros2 interface show welding_robot_msgs/action/WeldingPath
ros2 action info /welding_path -t
```

```python
from welding_robot_msgs.action import WeldingPath
from welding_robot_msgs.msg import TrajectoryType

goal = WeldingPath.Goal()
goal.waypoints = [pose_a, pose_b]
goal.segment_types = [
    TrajectoryType(value=TrajectoryType.POINT_TO_POINT),   # approach
    TrajectoryType(value=TrajectoryType.LINEAR),           # weld
]
goal.velocity_scaling = 0.2
```

> **Rebuild after changing anything here.** `--symlink-install` does not help
> with generated interfaces. If you changed a field, `rm -rf build install log`
> first — a stale generated type is a confusing source of "field does not
> exist" errors.
