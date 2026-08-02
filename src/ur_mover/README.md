# ur_mover

The motion half of the project: the action server that moves the arm (Task 5)
and the teaching node that decides where to move it (Task 6).

```bash
ros2 run ur_mover welding_path_server
ros2 run ur_mover teaching_node
```

---

## `welding_path_server` — Task 5

Accepts a whole taught path as one `WeldingPath` goal, plans each segment with
the requested motion primitive, validates the plan, and only then executes it.

### The three things that make it correct

**Plan before you move.** Every segment is planned and the result inspected
before anything reaches the controller. A failed plan aborts the goal with a
message naming the waypoint. This is the software counterpart of the brief's
"always check the planned path in RViz before executing".

**`MultiThreadedExecutor` + `ReentrantCallbackGroup`.** Under the default
single-threaded executor the execute callback owns the only thread, so a cancel
request is not processed until execution has already finished — cancellation
silently does nothing. The reentrant group lets `cancel_callback` run on a
second thread and call `stop_execution()` while `execute()` is still blocked.

**Ordered teardown.** `MoveItPy` owns C++ objects with their own threads. They
must be stopped *before* the rclpy context goes away:
`stop_execution()` → `moveit.shutdown()` → `destroy_node()` → `rclpy.shutdown()`.
Reversing any two brings back the `[ros2run]: Segmentation fault` this code
used to exit with.

### Goal validation

Rejected immediately, with a specific reason, when: the path is empty or longer
than `max_waypoints`; scaling is outside `(0, 1]`; `segment_types` or
`auxiliary_poses` is present but the wrong length; a `TrajectoryType` value is
unknown; a non-`HOME` waypoint has an empty `frame_id`; or an arc segment has
no auxiliary pose.

Rejecting is much better than aborting: the client gets an immediate reason and
the arm never moves.

### Parameters

| Parameter | Default | Meaning |
|---|---|---|
| `action_name` | `welding_path` | Action name to advertise |
| `planning_group` | `ur_manipulator` | SRDF planning group |
| `tool_link` | `tool0` | Link the Cartesian goals apply to. **Must exist in the URDF** — a tf-only frame cannot be planned for |
| `home_state` | `home` | SRDF named state used by `HOME` segments |
| `ur_type` | `ur7e` | UR model |
| `velocity_scaling` | `0.2` | Default joint velocity scaling |
| `acceleration_scaling` | `0.2` | Default joint acceleration scaling |
| `planning_time` | `5.0` | Per-attempt planning budget, seconds |
| `planning_attempts` | `3` | Attempts per segment |
| `allow_ompl_fallback` | `false` | Retry a failed `LIN`/`CIRC` with OMPL. **The path will not be straight** — leave off for real welds |
| `max_waypoints` | `200` | Admission limit |

### Arcs (`CIRC`)

Pilz distinguishes the two arc definitions purely by the **name** of the path
constraint — `"center"` or `"interim"` — with the auxiliary point carried in a
`PositionConstraint`. There is no dedicated API for it; the constraint name is
the switch. That is why `CIRCLE_WITH_CENTER` and `CIRCLE_WITH_INTERIM` exist as
separate enum values rather than as one `CIRC` with a flag.

Not verified on hardware. `MoveItPy`'s exposure of `set_path_constraints()`
varies between MoveIt 2 releases; the server checks for it and raises a message
naming the alternative if it is missing.

---

## `teaching_node` — Task 6

Turns AprilTag detections into validated tool goal poses and sends them to the
server.

```bash
ros2 service call /teaching_node/capture std_srvs/srv/Trigger   # store a point
ros2 service call /teaching_node/undo    std_srvs/srv/Trigger   # drop the last
ros2 service call /teaching_node/list    std_srvs/srv/Trigger   # review, with path length
ros2 service call /teaching_node/clear   std_srvs/srv/Trigger   # start over
ros2 service call /teaching_node/execute std_srvs/srv/Trigger   # weld it
ros2 service call /teaching_node/home    std_srvs/srv/Trigger   # back to the SRDF home state
```

Services rather than `input()` because they compose with everything else, work
over the network, need no TTY, and demo well. `use_keyboard:=true` adds a
prompt in the node's own terminal as well.

### The transformation chain, stated precisely

`apriltag_ros` publishes `camera_holder → marker_pose`. tf composes that with
the camera mounting transform, so a single
`lookup_transform("base_link", "marker_pose")` does all the matrix algebra.

Then three separate corrections — conflating them is the usual failure:

1. **Position from perception.** The tag's translation, averaged over
   `samples` frames.
2. **Orientation from the process, not the tag.** The brief requires the
   nozzle to stay orthogonal to the XY-plane, so the orientation is
   *constructed* (`roll = π`, tool z-axis down), never copied. This is also
   much more robust: a small tag's estimated orientation is far noisier than
   its estimated position.
3. **Two independent z offsets.** `z_offset` is the process standoff of the
   nozzle **tip** above the plate. `nozzle_length` is the tool geometry —
   `tool0` to the tip. They are kept separate because they change for
   different reasons.

### Why `nozzle_length` instead of a `nozzle_tip` link

MoveIt can only plan for links in the URDF/SRDF. `nozzle_tip` is published by
the bringup launch as a plain tf frame — useful for looking at the tip in RViz
and for `tf2_echo` checks, invisible to the planner. So goals are commanded for
`tool0` and the nozzle length is added here. Because the orientation is pinned
tool-down, that reduces to a single addition on z.

If you ever add a real `nozzle_tip` link to a URDF wrapper: set `tool_link` to
it and `nozzle_length` to `0.0`. Nothing else changes.

### A capture can be refused — that is the feature

| Situation | What happens |
|---|---|
| Tag not visible | `lookup_transform` raises → warn, capture ignored. **Never stores a stale or default pose.** |
| Detection older than `max_transform_age` | Rejected. tf buffers ~10 s, so "a transform exists" is not "the tag is visible now" |
| Nozzle tip would sit below `min_z` | Rejected — it would hit the plate |
| Outside `min_reach` / `max_reach` | Rejected before IK is even asked |
| No IK solution | Rejected at capture time, while you can still move the tag |
| `/compute_ik` unavailable | Warns that the check was **skipped**, then accepts. Never silently pretends it passed |
| Tag id changed | It is a launch argument. No code change, no rebuild |

### Parameters

| Parameter | Default | Meaning |
|---|---|---|
| `base_frame` | `base_link` | Frame the goals are expressed in |
| `marker_frame` | `marker_pose` | tf frame published by `apriltag_ros` |
| `tool_link` | `tool0` | Link the goals apply to |
| `action_name` | `welding_path` | Server to send to |
| `planning_group` | `ur_manipulator` | Used for the IK query |
| `nozzle_length` | `0.10` | `tool0` → tip, metres (measured: 99 mm + 1 mm mount) |
| `z_offset` | `0.05` | Standoff of the **tip** above the taught plane |
| `min_z` | `0.005` | Reject a tip below this |
| `min_reach` / `max_reach` | `0.15` / `0.90` | Workspace envelope, metres from the base |
| `samples` | `5` | Positions averaged per capture |
| `sample_interval` | `0.1` | Seconds between samples |
| `max_transform_age` | `1.0` | Reject detections older than this |
| `lookup_timeout` | `0.5` | Per-sample tf timeout |
| `check_reachability` | `true` | Query `/compute_ik` at capture time |
| `ik_timeout` | `2.0` | IK service timeout |
| `approach_with_ptp` | `true` | First segment is `PTP` — much more likely to plan than forcing a straight line from wherever the arm is parked |
| `segment_type` | `linear` | Primitive for the weld segments: `linear` or `ptp` |
| `velocity_scaling` / `acceleration_scaling` | `0.2` | Sent with the goal |
| `use_keyboard` | `false` | Also offer an `input()` prompt |

---

## Testing without hardware

```bash
ros2 action list
ros2 action info /welding_path -t
ros2 action send_goal /welding_path welding_robot_msgs/action/WeldingPath \
  "{waypoints: [{header: {frame_id: 'base_link'},
                 pose: {position: {x: 0.4, y: 0.1, z: 0.3},
                        orientation: {x: 1.0, y: 0.0, z: 0.0, w: 0.0}}}],
    velocity_scaling: 0.1}" --feedback
```

Test in simulation until it is boring. Then, and only then, on the real robot
at 0.2 scaling.
