"""Welding path action server (project Task 5).

Accepts a whole taught path as one ``WeldingPath`` goal, plans each segment
with the requested motion primitive, validates the plan, and only then
executes it. Streams per-waypoint feedback and honours cancellation while the
arm is moving.

Design notes
------------
**Plan before you move.** Every segment is planned and the result inspected
before anything is sent to the controller. A failed plan aborts the goal with
a message naming the waypoint; it never executes a partially valid path.

**MultiThreadedExecutor + ReentrantCallbackGroup.** Under the default
single-threaded executor the execute callback owns the only thread, so a
cancel request is not processed until execution has already finished - i.e.
cancellation silently does nothing, which is the worst possible behaviour for
a moving arm. The reentrant callback group lets the cancel callback run on a
second thread and call ``stop_execution()`` on the trajectory execution
manager while ``execute()`` is still blocked.

**Shutdown order.** ``MoveItPy`` owns C++ objects with their own executor
threads. Those must be torn down *before* the rclpy context goes away,
otherwise the destructors touch a freed context and the process dies with
``[ros2run]: Segmentation fault`` - which is exactly what the original code
did, because it destroyed nothing and called ``rclpy.try_shutdown()`` while
MoveItPy was still alive.
"""

from __future__ import annotations

import sys
import threading
from typing import Optional

import rclpy
from geometry_msgs.msg import PoseStamped
from moveit.planning import MoveItPy, PlanningComponent, PlanRequestParameters
from moveit_msgs.msg import Constraints, PositionConstraint
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from shape_msgs.msg import SolidPrimitive
from welding_common.moveit_config import (
    DEFAULT_ACCELERATION_SCALING,
    DEFAULT_PLANNING_GROUP,
    DEFAULT_TOOL_LINK,
    DEFAULT_UR_TYPE,
    DEFAULT_VELOCITY_SCALING,
    OMPL_PIPELINE,
    PILZ_PIPELINE,
    build_ur_moveit_config,
)
from welding_robot_msgs.action import WeldingPath
from welding_robot_msgs.msg import TrajectoryType

#: TrajectoryType.value -> Pilz planner id.
PLANNER_ID = {
    TrajectoryType.POINT_TO_POINT: "PTP",
    TrajectoryType.LINEAR: "LIN",
    TrajectoryType.CIRCLE_WITH_CENTER: "CIRC",
    TrajectoryType.CIRCLE_WITH_INTERIM: "CIRC",
    TrajectoryType.HOME: "PTP",
}

#: TrajectoryType.value -> the name Pilz expects on the CIRC path constraint.
#: Pilz distinguishes the two arc definitions purely by this constraint name.
CIRC_CONSTRAINT_NAME = {
    TrajectoryType.CIRCLE_WITH_CENTER: "center",
    TrajectoryType.CIRCLE_WITH_INTERIM: "interim",
}

#: Segment types that need an entry in ``goal.auxiliary_poses``.
ARC_TYPES = frozenset(CIRC_CONSTRAINT_NAME)

#: Human-readable names, used in log messages and the result string.
TYPE_NAME = {
    TrajectoryType.POINT_TO_POINT: "PTP",
    TrajectoryType.LINEAR: "LIN",
    TrajectoryType.CIRCLE_WITH_CENTER: "CIRC(center)",
    TrajectoryType.CIRCLE_WITH_INTERIM: "CIRC(interim)",
    TrajectoryType.HOME: "HOME",
}


class WeldingPathServer(Node):
    """Action server that plans and executes a taught welding path."""

    def __init__(self) -> None:
        super().__init__("welding_path_server")

        # -- Parameters ----------------------------------------------------
        # Everything a user might want to change is a parameter, so the same
        # binary works for simulation, the real cell and a different UR model
        # without a rebuild.
        self.declare_parameter("action_name", "welding_path")
        self.declare_parameter("planning_group", DEFAULT_PLANNING_GROUP)
        self.declare_parameter("tool_link", DEFAULT_TOOL_LINK)
        self.declare_parameter("home_state", "home")
        self.declare_parameter("ur_type", DEFAULT_UR_TYPE)
        self.declare_parameter("velocity_scaling", DEFAULT_VELOCITY_SCALING)
        self.declare_parameter("acceleration_scaling", DEFAULT_ACCELERATION_SCALING)
        self.declare_parameter("planning_time", 5.0)
        self.declare_parameter("planning_attempts", 3)
        self.declare_parameter("allow_ompl_fallback", False)
        self.declare_parameter("max_waypoints", 200)

        self._action_name: str = self.get_parameter("action_name").value
        self._planning_group: str = self.get_parameter("planning_group").value
        self._tool_link: str = self.get_parameter("tool_link").value
        self._home_state: str = self.get_parameter("home_state").value
        self._ur_type: str = self.get_parameter("ur_type").value
        self._default_velocity: float = self.get_parameter("velocity_scaling").value
        self._default_acceleration: float = self.get_parameter(
            "acceleration_scaling"
        ).value
        self._planning_time: float = self.get_parameter("planning_time").value
        self._planning_attempts: int = self.get_parameter("planning_attempts").value
        self._allow_ompl_fallback: bool = self.get_parameter(
            "allow_ompl_fallback"
        ).value
        self._max_waypoints: int = self.get_parameter("max_waypoints").value

        # -- MoveIt --------------------------------------------------------
        self.get_logger().info(
            f"Starting MoveItPy for a {self._ur_type} "
            f"(group '{self._planning_group}', tool link '{self._tool_link}')"
        )
        config = build_ur_moveit_config(
            ur_type=self._ur_type,
            velocity_scaling=self._default_velocity,
            acceleration_scaling=self._default_acceleration,
            planning_time=self._planning_time,
        )
        self._moveit = MoveItPy(node_name="welding_path_server_moveit", config_dict=config)
        self._arm: PlanningComponent = self._moveit.get_planning_component(
            self._planning_group
        )
        self._trajectory_execution = self._moveit.get_trajectory_execution_manager()

        # Serialises planning + execution. MoveItPy is not thread safe, and the
        # reentrant callback group means two goals could otherwise overlap.
        self._motion_lock = threading.Lock()
        self._cancel_requested = threading.Event()

        # -- Action server -------------------------------------------------
        self._action_server = ActionServer(
            self,
            WeldingPath,
            self._action_name,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            execute_callback=self.execute_callback,
            callback_group=ReentrantCallbackGroup(),
        )
        self.get_logger().info(f"Welding path server ready on '{self._action_name}'")

    # ---------------------------------------------------------------- goals

    def goal_callback(self, goal: WeldingPath.Goal) -> GoalResponse:
        """Cheap admission check, run before committing to anything.

        Rejecting here is far better than aborting later: the client gets an
        immediate, specific reason and the arm never moves.
        """
        reason = self._validate(goal)
        if reason is not None:
            self.get_logger().warn(f"REJECT: {reason}")
            return GoalResponse.REJECT

        self.get_logger().info(f"ACCEPT: path with {len(goal.waypoints)} waypoint(s)")
        return GoalResponse.ACCEPT

    def _validate(self, goal: WeldingPath.Goal) -> Optional[str]:
        """Return ``None`` if the goal is executable, else the reason it is not."""
        count = len(goal.waypoints)
        if count == 0:
            return "empty path"
        if count > self._max_waypoints:
            return f"{count} waypoints exceeds max_waypoints={self._max_waypoints}"

        if not 0.0 < goal.velocity_scaling <= 1.0:
            return f"velocity_scaling={goal.velocity_scaling} is not in (0, 1]"
        if not 0.0 < goal.acceleration_scaling <= 1.0:
            return f"acceleration_scaling={goal.acceleration_scaling} is not in (0, 1]"

        if goal.segment_types and len(goal.segment_types) != count:
            return (
                f"segment_types has {len(goal.segment_types)} entries but there "
                f"are {count} waypoints (send either 0 or exactly {count})"
            )
        if goal.auxiliary_poses and len(goal.auxiliary_poses) != count:
            return (
                f"auxiliary_poses has {len(goal.auxiliary_poses)} entries but "
                f"there are {count} waypoints (send either 0 or exactly {count})"
            )

        for index, pose in enumerate(goal.waypoints):
            segment_type = self._segment_type(goal, index)
            if segment_type not in PLANNER_ID:
                return f"waypoint {index}: unknown TrajectoryType value {segment_type}"
            # HOME ignores the pose entirely, so an empty frame_id is fine there.
            if segment_type != TrajectoryType.HOME and not pose.header.frame_id:
                return (
                    f"waypoint {index}: empty header.frame_id. A pose without a "
                    f"frame cannot be interpreted - set it to the planning frame."
                )
            if segment_type in ARC_TYPES and not goal.auxiliary_poses:
                return (
                    f"waypoint {index}: {TYPE_NAME[segment_type]} needs an entry "
                    f"in auxiliary_poses, but auxiliary_poses is empty"
                )
        return None

    @staticmethod
    def _segment_type(goal: WeldingPath.Goal, index: int) -> int:
        """Motion primitive for ``waypoints[index]``; LINEAR when unspecified."""
        if not goal.segment_types:
            return TrajectoryType.LINEAR
        return goal.segment_types[index].value

    def cancel_callback(self, goal_handle) -> CancelResponse:
        """Accept the cancel and actively stop the arm.

        Setting the flag alone is not enough: ``MoveItPy.execute()`` blocks
        until the controller reports done, so the running motion has to be
        stopped through the trajectory execution manager. This callback only
        gets a thread to run on because of the reentrant callback group.
        """
        self.get_logger().warn("Cancel requested - stopping trajectory execution")
        self._cancel_requested.set()
        try:
            self._trajectory_execution.stop_execution()
        except Exception as exc:  # noqa: BLE001 - never let a cancel raise
            self.get_logger().error(f"stop_execution() failed: {exc}")
        return CancelResponse.ACCEPT

    # ------------------------------------------------------------ execution

    def execute_callback(self, goal_handle) -> WeldingPath.Result:
        """Plan and execute every segment in order."""
        goal: WeldingPath.Goal = goal_handle.request
        result = WeldingPath.Result()
        feedback = WeldingPath.Feedback()
        feedback.total_waypoints = len(goal.waypoints)

        self._cancel_requested.clear()

        # Only one goal may touch MoveIt at a time.
        if not self._motion_lock.acquire(blocking=False):
            goal_handle.abort()
            result.success = False
            result.message = "another path is already executing"
            self.get_logger().error(result.message)
            return result

        try:
            for index, waypoint in enumerate(goal.waypoints):
                if self._should_stop(goal_handle):
                    goal_handle.canceled()
                    result.success = False
                    result.waypoints_completed = index
                    result.message = f"cancelled before waypoint {index + 1}"
                    self.get_logger().warn(result.message)
                    return result

                segment_type = self._segment_type(goal, index)
                label = f"waypoint {index + 1}/{len(goal.waypoints)} " \
                        f"[{TYPE_NAME[segment_type]}]"

                feedback.current_waypoint = index + 1
                feedback.status = "planning"
                goal_handle.publish_feedback(feedback)

                plan = self._plan_segment(goal, index, segment_type, waypoint)
                if plan is None:
                    goal_handle.abort()
                    result.success = False
                    result.waypoints_completed = index
                    result.message = (
                        f"planning failed at {label} - unreachable, in collision, "
                        f"or no {TYPE_NAME[segment_type]} motion exists from the "
                        f"current state"
                    )
                    self.get_logger().error(result.message)
                    return result

                feedback.status = "executing"
                goal_handle.publish_feedback(feedback)

                if not self._execute(plan.trajectory):
                    # A cancel makes execute() return unsuccessfully too; tell
                    # those two cases apart so the client gets the truth.
                    if self._should_stop(goal_handle):
                        goal_handle.canceled()
                        result.message = f"cancelled during {label}"
                    else:
                        goal_handle.abort()
                        result.message = f"execution failed at {label}"
                    result.success = False
                    result.waypoints_completed = index
                    self.get_logger().warn(result.message)
                    return result

                feedback.status = "reached"
                goal_handle.publish_feedback(feedback)
                self.get_logger().info(f"Reached {label}")

            goal_handle.succeed()
            result.success = True
            result.waypoints_completed = len(goal.waypoints)
            result.message = f"executed {len(goal.waypoints)} waypoint(s)"
            self.get_logger().info(result.message)
            return result

        except Exception as exc:  # noqa: BLE001 - an action server must not die
            goal_handle.abort()
            result.success = False
            result.message = f"unhandled error: {exc}"
            self.get_logger().error(result.message, exc_info=True)
            return result
        finally:
            self._motion_lock.release()

    def _should_stop(self, goal_handle) -> bool:
        return goal_handle.is_cancel_requested or self._cancel_requested.is_set()

    def _plan_segment(
        self,
        goal: WeldingPath.Goal,
        index: int,
        segment_type: int,
        waypoint: PoseStamped,
    ):
        """Plan one segment, optionally retrying with OMPL. ``None`` on failure."""
        # Always re-read the real robot state. Chaining plans from the previous
        # goal state drifts away from reality as soon as one execution is
        # imperfect, and the drift is silent.
        self._arm.set_start_state_to_current_state()
        # A CIRC segment leaves a path constraint behind. Clearing it here
        # stops the next straight segment from silently inheriting an arc
        # constraint and failing to plan for no visible reason.
        if hasattr(self._arm, "unset_path_constraints"):
            self._arm.unset_path_constraints()

        if segment_type == TrajectoryType.HOME:
            self._arm.set_goal_state(configuration_name=self._home_state)
        else:
            self._arm.set_goal_state(
                pose_stamped_msg=waypoint, pose_link=self._tool_link
            )

        if segment_type in ARC_TYPES:
            self._apply_arc_constraint(goal, index, segment_type)

        params = self._plan_parameters(
            pipeline=PILZ_PIPELINE,
            planner_id=PLANNER_ID[segment_type],
            velocity=goal.velocity_scaling,
            acceleration=goal.acceleration_scaling,
        )
        plan = self._arm.plan(single_plan_parameters=params)
        if plan and plan.trajectory is not None:
            return plan

        # LIN and CIRC are strict: they fail rather than deviate from the
        # commanded Cartesian path. That is the behaviour a weld wants, so the
        # fallback is opt-in and never applies to a welding segment the user
        # asked to be straight unless they explicitly allowed it.
        if self._allow_ompl_fallback and segment_type != TrajectoryType.HOME:
            self.get_logger().warn(
                f"waypoint {index + 1}: {TYPE_NAME[segment_type]} plan failed, "
                f"retrying with OMPL - the Cartesian path will NOT be straight"
            )
            self._arm.set_start_state_to_current_state()
            if hasattr(self._arm, "unset_path_constraints"):
                self._arm.unset_path_constraints()
            self._arm.set_goal_state(
                pose_stamped_msg=waypoint, pose_link=self._tool_link
            )
            params = self._plan_parameters(
                pipeline=OMPL_PIPELINE,
                planner_id="RRTConnectkConfigDefault",
                velocity=goal.velocity_scaling,
                acceleration=goal.acceleration_scaling,
            )
            plan = self._arm.plan(single_plan_parameters=params)
            if plan and plan.trajectory is not None:
                return plan

        return None

    def _apply_arc_constraint(
        self, goal: WeldingPath.Goal, index: int, segment_type: int
    ) -> None:
        """Attach the Pilz CIRC auxiliary point as a path constraint.

        Pilz takes the arc's centre or interim point as a ``PositionConstraint``
        whose ``Constraints.name`` is literally ``"center"`` or ``"interim"``.
        There is no dedicated API for it - the constraint name is the switch.
        """
        if not hasattr(self._arm, "set_path_constraints"):
            raise RuntimeError(
                "This MoveIt build's Python bindings do not expose "
                "PlanningComponent.set_path_constraints(), so CIRC segments "
                "cannot be planned through MoveItPy. Use LINEAR segments, or "
                "send the arc through the /sequence_move_group action instead."
            )

        auxiliary = goal.auxiliary_poses[index]

        constraint = PositionConstraint()
        constraint.header.frame_id = (
            auxiliary.header.frame_id or goal.waypoints[index].header.frame_id
        )
        constraint.link_name = self._tool_link
        constraint.weight = 1.0
        # Pilz reads only the position out of constraint_region; the primitive
        # is required by the message definition but its size is ignored.
        region = SolidPrimitive()
        region.type = SolidPrimitive.SPHERE
        region.dimensions = [0.001]
        constraint.constraint_region.primitives.append(region)
        constraint.constraint_region.primitive_poses.append(auxiliary.pose)

        constraints = Constraints()
        constraints.name = CIRC_CONSTRAINT_NAME[segment_type]
        constraints.position_constraints.append(constraint)
        self._arm.set_path_constraints(constraints)

    def _plan_parameters(
        self, pipeline: str, planner_id: str, velocity: float, acceleration: float
    ) -> PlanRequestParameters:
        """Build plan parameters for one segment.

        An empty namespace loads the ``plan_request_params`` block from the
        config dictionary as the baseline; the fields below then override it
        per segment.
        """
        params = PlanRequestParameters(self._moveit, "")
        params.planning_pipeline = pipeline
        params.planner_id = planner_id
        params.planning_time = self._planning_time
        params.planning_attempts = self._planning_attempts
        params.max_velocity_scaling_factor = velocity
        params.max_acceleration_scaling_factor = acceleration
        return params

    def _execute(self, trajectory) -> bool:
        """Hand a validated trajectory to the controllers. ``True`` if it finished."""
        try:
            # `controllers=[]` means "let MoveIt pick". The keyword is present
            # in current MoveIt 2 releases but was positional in older ones.
            try:
                outcome = self._moveit.execute(trajectory, controllers=[])
            except TypeError:
                outcome = self._moveit.execute(trajectory)
        except Exception as exc:  # noqa: BLE001
            self.get_logger().error(f"execute() raised: {exc}")
            return False

        # Some releases return None on success, others a status object.
        if outcome is None:
            return not self._cancel_requested.is_set()
        return bool(outcome)

    # ------------------------------------------------------------- shutdown

    def shutdown(self) -> None:
        """Tear MoveIt down before the rclpy context disappears."""
        try:
            self._trajectory_execution.stop_execution()
        except Exception:  # noqa: BLE001
            pass
        try:
            self._moveit.shutdown()
        except Exception:  # noqa: BLE001
            pass


def main(args=None) -> int:
    """Entry point. Returns a shell exit status."""
    rclpy.init(args=args)
    server = None
    executor = MultiThreadedExecutor()
    try:
        server = WeldingPathServer()
        executor.add_node(server)
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception as exc:  # noqa: BLE001
        print(f"welding_path_server failed to start: {exc}", file=sys.stderr)
        return 1
    finally:
        # Strict teardown order. Reversing any two of these is how the original
        # earned its segmentation fault.
        if server is not None:
            executor.remove_node(server)
            server.shutdown()      # 1. stop C++ threads owned by MoveItPy
            server.destroy_node()  # 2. drop the rclpy node
        if rclpy.ok():
            rclpy.shutdown()       # 3. only now tear down the context
    return 0


if __name__ == "__main__":
    sys.exit(main())
