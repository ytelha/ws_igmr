"""Teaching node (project Task 6).

Watches the AprilTag through tf, converts each capture into a valid tool goal
pose, and sends the finished path to the welding path action server.

Operate it from a second terminal:

.. code-block:: bash

   ros2 service call /teaching_node/capture std_srvs/srv/Trigger   # store a point
   ros2 service call /teaching_node/undo    std_srvs/srv/Trigger   # drop the last one
   ros2 service call /teaching_node/list    std_srvs/srv/Trigger   # show the path
   ros2 service call /teaching_node/clear   std_srvs/srv/Trigger   # start over
   ros2 service call /teaching_node/execute std_srvs/srv/Trigger   # weld it
   ros2 service call /teaching_node/home    std_srvs/srv/Trigger   # back to the SRDF home state

Set ``use_keyboard:=true`` to additionally get a plain ``input()`` prompt in
the node's own terminal, which demos faster but needs a real TTY.

The transformation chain
------------------------
``apriltag_ros`` publishes ``camera_frame -> marker_frame``; tf composes that
with the camera mounting transform to give ``base_frame -> marker_frame``. So
one ``lookup_transform`` does all the matrix algebra.

Three corrections are then applied, and conflating them is the usual failure:

1. **Position only, from perception.** The tag's translation is used.
2. **Orientation from the process, not from the tag.** The brief requires the
   nozzle to stay orthogonal to the XY-plane, so the orientation is
   constructed (roll = pi, tool z-axis pointing down) rather than copied. This
   is also far more robust, because a small tag's estimated *orientation* is
   much noisier than its estimated position.
3. **Safety offset.** ``z_offset`` lifts the path above the plate so the
   nozzle traces it instead of grinding into it.

Why ``nozzle_length`` exists
---------------------------
The pose that gets commanded is the pose of a **robot link**, and MoveIt can
only plan for links that exist in the URDF/SRDF. ``nozzle_tip`` is published
by the bringup launch file as a plain tf frame, which is great for *seeing*
the tip in RViz but is invisible to the planner - asking MoveIt to place a
frame it does not model fails immediately.

So the goal link stays ``tool0`` (the flange), and the nozzle length is
subtracted here. Because the orientation is pinned with the tool z-axis
pointing straight down, that reduces to a single addition on z: the flange
must sit ``nozzle_length`` *higher* than where the tip should end up. If you
ever add a real ``nozzle_tip`` link to a URDF wrapper, set ``tool_link`` to it
and ``nozzle_length`` to 0.0 - nothing else changes.
"""

from __future__ import annotations

import math
import sys
import threading
from typing import List, Optional, Tuple

import rclpy
from geometry_msgs.msg import PoseStamped
from moveit_msgs.srv import GetPositionIK
from rclpy.action import ActionClient
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.duration import Duration
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from rclpy.time import Time
from std_srvs.srv import Trigger
from tf2_ros import TransformException
from tf2_ros.buffer import Buffer
from tf2_ros.transform_listener import TransformListener
from welding_common.geometry import distance, quaternion_msg
from welding_common.moveit_config import (
    DEFAULT_ACCELERATION_SCALING,
    DEFAULT_PLANNING_GROUP,
    DEFAULT_TOOL_LINK,
    DEFAULT_VELOCITY_SCALING,
)
from welding_robot_msgs.action import WeldingPath
from welding_robot_msgs.msg import TrajectoryType

#: Names accepted by the ``segment_type`` parameter, mapped to the enum.
SEGMENT_TYPE_BY_NAME = {
    "ptp": TrajectoryType.POINT_TO_POINT,
    "linear": TrajectoryType.LINEAR,
}


class TeachingNode(Node):
    """Captures AprilTag poses and sends them to the welding path server."""

    def __init__(self) -> None:
        super().__init__("teaching_node")

        # -- Parameters ----------------------------------------------------
        self.declare_parameter("base_frame", "base_link")
        self.declare_parameter("marker_frame", "marker_pose")
        self.declare_parameter("tool_link", DEFAULT_TOOL_LINK)
        self.declare_parameter("action_name", "welding_path")
        self.declare_parameter("planning_group", DEFAULT_PLANNING_GROUP)

        # Distance from tool_link's origin to the nozzle tip along its +z axis.
        # 0.099 m is measured from welding_nozzle.stl; the extra 1 mm is the
        # mounting gap used when the mesh is attached in robot_environment.
        self.declare_parameter("nozzle_length", 0.10)
        self.declare_parameter("z_offset", 0.05)
        self.declare_parameter("min_z", 0.005)
        self.declare_parameter("min_reach", 0.15)
        self.declare_parameter("max_reach", 0.90)

        self.declare_parameter("samples", 5)
        self.declare_parameter("sample_interval", 0.1)
        self.declare_parameter("max_transform_age", 1.0)
        self.declare_parameter("lookup_timeout", 0.5)

        self.declare_parameter("check_reachability", True)
        self.declare_parameter("ik_timeout", 2.0)
        self.declare_parameter("approach_with_ptp", True)
        self.declare_parameter("segment_type", "linear")
        self.declare_parameter("velocity_scaling", DEFAULT_VELOCITY_SCALING)
        self.declare_parameter("acceleration_scaling", DEFAULT_ACCELERATION_SCALING)
        self.declare_parameter("use_keyboard", False)

        self._base_frame: str = self.get_parameter("base_frame").value
        self._marker_frame: str = self.get_parameter("marker_frame").value
        self._tool_link: str = self.get_parameter("tool_link").value
        self._action_name: str = self.get_parameter("action_name").value
        self._planning_group: str = self.get_parameter("planning_group").value

        self._nozzle_length: float = self.get_parameter("nozzle_length").value
        self._z_offset: float = self.get_parameter("z_offset").value
        self._min_z: float = self.get_parameter("min_z").value
        self._min_reach: float = self.get_parameter("min_reach").value
        self._max_reach: float = self.get_parameter("max_reach").value

        self._samples: int = max(1, self.get_parameter("samples").value)
        self._sample_interval: float = self.get_parameter("sample_interval").value
        self._max_transform_age: float = self.get_parameter("max_transform_age").value
        self._lookup_timeout: float = self.get_parameter("lookup_timeout").value

        self._check_reachability: bool = self.get_parameter("check_reachability").value
        self._ik_timeout: float = self.get_parameter("ik_timeout").value
        self._approach_with_ptp: bool = self.get_parameter("approach_with_ptp").value
        self._velocity: float = self.get_parameter("velocity_scaling").value
        self._acceleration: float = self.get_parameter("acceleration_scaling").value
        self._use_keyboard: bool = self.get_parameter("use_keyboard").value

        name = str(self.get_parameter("segment_type").value).lower()
        if name not in SEGMENT_TYPE_BY_NAME:
            self.get_logger().warn(
                f"segment_type='{name}' is not one of "
                f"{sorted(SEGMENT_TYPE_BY_NAME)}; falling back to 'linear'"
            )
            name = "linear"
        self._segment_type: int = SEGMENT_TYPE_BY_NAME[name]

        # -- State ---------------------------------------------------------
        self._poses: List[PoseStamped] = []
        self._poses_lock = threading.Lock()
        self._active_goal = None

        # -- ROS interfaces ------------------------------------------------
        # Reentrant group: capture() sleeps between tf samples and execute()
        # waits on a service future. Under the default group either would
        # deadlock the executor.
        group = ReentrantCallbackGroup()

        self._tf_buffer = Buffer()
        # spin_thread=False on purpose. With spin_thread=True the listener adds
        # *this* node to a SingleThreadedExecutor of its own, and a node can
        # only belong to one executor - so whichever call happens last silently
        # steals the node from the other. The MultiThreadedExecutor in main()
        # services the tf subscriptions perfectly well, and because they sit in
        # the node's default (mutually exclusive) group they still run while a
        # reentrant service callback is sleeping between samples.
        self._tf_listener = TransformListener(
            self._tf_buffer, self, spin_thread=False
        )

        self._client = ActionClient(
            self, WeldingPath, self._action_name, callback_group=group
        )
        self._ik_client = self.create_client(
            GetPositionIK, "compute_ik", callback_group=group
        )

        self._services = [
            self.create_service(Trigger, "~/capture", self._on_capture, callback_group=group),
            self.create_service(Trigger, "~/undo", self._on_undo, callback_group=group),
            self.create_service(Trigger, "~/clear", self._on_clear, callback_group=group),
            self.create_service(Trigger, "~/list", self._on_list, callback_group=group),
            self.create_service(Trigger, "~/execute", self._on_execute, callback_group=group),
            self.create_service(Trigger, "~/home", self._on_home, callback_group=group),
        ]

        if self._use_keyboard:
            threading.Thread(target=self._keyboard_loop, daemon=True).start()

        self.get_logger().info(
            f"Teaching node ready. Watching '{self._marker_frame}' in "
            f"'{self._base_frame}', commanding '{self._tool_link}', "
            f"z_offset={self._z_offset:.3f} m."
        )
        self.get_logger().info(
            "Capture a point with: "
            "ros2 service call /teaching_node/capture std_srvs/srv/Trigger"
        )

    # ------------------------------------------------------------- capture

    def capture(self) -> Optional[PoseStamped]:
        """Average the tag over a few samples, validate, and store the pose."""
        samples = []
        last_error = "no attempt made"

        for _ in range(self._samples):
            try:
                transform = self._tf_buffer.lookup_transform(
                    self._base_frame,
                    self._marker_frame,
                    Time(),  # zero time = "the latest available"
                    timeout=Duration(seconds=self._lookup_timeout),
                )
            except TransformException as exc:
                last_error = str(exc)
                continue

            stamped_at = Time.from_msg(transform.header.stamp)
            age = (self.get_clock().now() - stamped_at).nanoseconds / 1e9
            if age > self._max_transform_age:
                # tf keeps ~10 s of history, so "a transform exists" is NOT the
                # same as "the tag is visible right now". Without this check a
                # tag that left the frame ten seconds ago still teaches a point.
                last_error = (
                    f"newest transform is {age:.1f} s old "
                    f"(max_transform_age={self._max_transform_age:.1f} s) - "
                    f"is the tag still in view?"
                )
                continue

            samples.append(transform.transform.translation)
            # Sleep between samples, not after the last one: the tag has to
            # move a little for averaging to be worth anything, but waiting
            # once more at the end only makes the service call feel sluggish.
            if self._sample_interval > 0.0 and len(samples) < self._samples:
                self.get_clock().sleep_for(Duration(seconds=self._sample_interval))

        if not samples:
            self.get_logger().warn(f"Capture ignored: {last_error}")
            return None

        pose = PoseStamped()
        pose.header.frame_id = self._base_frame
        pose.header.stamp = self.get_clock().now().to_msg()

        # Position: mean of the samples. Averaging visibly improves the weld,
        # because a single frame of a small tag is noisy.
        pose.pose.position.x = float(sum(s.x for s in samples) / len(samples))
        pose.pose.position.y = float(sum(s.y for s in samples) / len(samples))

        # Where the nozzle TIP should end up: the tag, lifted by the standoff.
        tip_z = float(sum(s.z for s in samples) / len(samples) + self._z_offset)
        # Where the FLANGE must therefore be: nozzle_length higher, because the
        # orientation below pins the tool z-axis straight down.
        pose.pose.position.z = tip_z + self._nozzle_length

        # Orientation: from the process requirement, NOT from the tag.
        pose.pose.orientation = quaternion_msg(roll=math.pi)

        reason = self._reject_reason(pose, tip_z)
        if reason is not None:
            self.get_logger().warn(f"Point rejected: {reason}")
            return None

        with self._poses_lock:
            self._poses.append(pose)
            index = len(self._poses)

        self.get_logger().info(
            f"Captured point {index} from {len(samples)}/{self._samples} samples: "
            f"tip at ({pose.pose.position.x:.3f}, {pose.pose.position.y:.3f}, "
            f"{tip_z:.3f}), commanding {self._tool_link} to z="
            f"{pose.pose.position.z:.3f} in {self._base_frame}"
        )
        return pose

    def _reject_reason(self, pose: PoseStamped, tip_z: float) -> Optional[str]:
        """Validate a candidate point. ``None`` means accept."""
        position = pose.pose.position

        # Check the TIP against the plate, not the flange - the flange is
        # always nozzle_length higher and would pass a check the tip fails.
        if tip_z < self._min_z:
            return (
                f"the nozzle tip would sit at z={tip_z:.3f} m, below "
                f"min_z={self._min_z:.3f} m - it would hit the plate"
            )

        reach = math.sqrt(position.x**2 + position.y**2 + position.z**2)
        if reach > self._max_reach:
            return f"{reach:.3f} m from the base exceeds max_reach={self._max_reach:.3f} m"
        if reach < self._min_reach:
            return (
                f"{reach:.3f} m from the base is inside min_reach="
                f"{self._min_reach:.3f} m (the arm cannot fold that tightly)"
            )

        if self._check_reachability:
            reachable, detail = self._ik_reachable(pose)
            if not reachable:
                return f"no IK solution: {detail}"

        return None

    def _ik_reachable(self, pose: PoseStamped) -> tuple:
        """Ask move_group's ``/compute_ik`` whether the pose is achievable.

        Checking at capture time is much better than discovering it at
        execution time: the user still has the tag in their hand and can
        simply move it.
        """
        if not self._ik_client.wait_for_service(timeout_sec=self._ik_timeout):
            # Do not silently accept: say the check was skipped, and accept.
            self.get_logger().warn(
                "/compute_ik is not available (is move_group running?) - "
                "skipping the reachability check for this point"
            )
            return True, "check skipped"

        request = GetPositionIK.Request()
        request.ik_request.group_name = self._planning_group
        request.ik_request.ik_link_name = self._tool_link
        request.ik_request.pose_stamped = pose
        request.ik_request.avoid_collisions = True
        # is_diff=True means "seed from the current state", so the planning
        # scene's live robot state is used without having to fetch it first.
        request.ik_request.robot_state.is_diff = True
        request.ik_request.timeout = Duration(seconds=self._ik_timeout).to_msg()

        future = self._ik_client.call_async(request)
        # Safe to block: this callback runs in a reentrant group on a
        # MultiThreadedExecutor, so the executor keeps servicing the future.
        if not self._wait_for(future, self._ik_timeout + 1.0):
            return False, "compute_ik did not answer in time"

        response = future.result()
        if response is None:
            return False, "compute_ik returned no response"

        # 1 == moveit_msgs/MoveItErrorCodes.SUCCESS
        if response.error_code.val != 1:
            return False, f"MoveItErrorCode {response.error_code.val}"
        return True, "ok"

    def _wait_for(self, future, timeout: float) -> bool:
        """Block until ``future`` completes or ``timeout`` elapses."""
        deadline = self.get_clock().now() + Duration(seconds=timeout)
        while rclpy.ok() and not future.done():
            if self.get_clock().now() >= deadline:
                future.cancel()
                return False
            self.get_clock().sleep_for(Duration(seconds=0.02))
        return future.done()

    # ------------------------------------------------------------- sending

    def send_path(
        self, poses: List[PoseStamped], segment_type: Optional[int] = None
    ) -> Tuple[bool, str]:
        """Send ``poses`` as one goal.

        Returns ``(accepted, message)``. The boolean is returned rather than
        inferred from the text: deciding success by searching the message for
        a magic word makes every future edit to a log string a potential
        behaviour change.

        Args:
            poses: waypoints, already in ``base_frame``.
            segment_type: motion primitive for every segment. ``None`` uses the
                node's configured type. Passed in rather than set on ``self``
                so that a concurrent ``execute`` cannot observe a half-applied
                override - the service callbacks share a reentrant group and
                really can run at the same time.
        """
        if not self._client.wait_for_server(timeout_sec=5.0):
            return False, (
                f"action server '{self._action_name}' is not available - "
                f"is welding_path_server running?"
            )

        requested = self._segment_type if segment_type is None else segment_type
        # A free PTP approach only makes sense when the following segments are
        # welding segments; an explicit override applies to every segment.
        approach_with_ptp = self._approach_with_ptp and segment_type is None

        goal = WeldingPath.Goal()
        goal.waypoints = list(poses)
        goal.velocity_scaling = self._velocity
        goal.acceleration_scaling = self._acceleration

        # First segment approaches the start of the weld: a free PTP move is
        # both faster and much more likely to plan than forcing a straight line
        # from wherever the arm happens to be parked.
        goal.segment_types = []
        for index in range(len(poses)):
            segment = TrajectoryType()
            if index == 0 and approach_with_ptp:
                segment.value = TrajectoryType.POINT_TO_POINT
            else:
                segment.value = requested
            goal.segment_types.append(segment)

        future = self._client.send_goal_async(goal, feedback_callback=self._on_feedback)
        if not self._wait_for(future, 5.0):
            return False, "the action server did not respond to the goal request"

        handle = future.result()
        if handle is None or not handle.accepted:
            return False, (
                "goal rejected by the action server (check its log for the reason)"
            )

        self._active_goal = handle
        handle.get_result_async().add_done_callback(self._on_result)
        return True, f"path with {len(poses)} waypoint(s) accepted and executing"

    def _on_feedback(self, message) -> None:
        feedback = message.feedback
        self.get_logger().info(
            f"[{feedback.current_waypoint}/{feedback.total_waypoints}] "
            f"{feedback.status}"
        )

    def _on_result(self, future) -> None:
        self._active_goal = None
        try:
            result = future.result().result
        except Exception as exc:  # noqa: BLE001
            self.get_logger().error(f"Could not read the action result: {exc}")
            return

        if result.success:
            self.get_logger().info(f"Path finished: {result.message}")
        else:
            self.get_logger().error(
                f"Path did not finish: {result.message} "
                f"(completed {result.waypoints_completed} waypoint(s))"
            )

    def cancel_active_goal(self) -> None:
        """Ask the server to stop, used on shutdown."""
        handle = self._active_goal
        if handle is not None:
            self.get_logger().warn("Cancelling the running path")
            handle.cancel_goal_async()

    # ------------------------------------------------------------ services

    def _on_capture(self, _request, response: Trigger.Response) -> Trigger.Response:
        pose = self.capture()
        response.success = pose is not None
        with self._poses_lock:
            count = len(self._poses)
        response.message = (
            f"captured point {count}"
            if response.success
            else "capture ignored - see the node log for the reason"
        )
        return response

    def _on_undo(self, _request, response: Trigger.Response) -> Trigger.Response:
        with self._poses_lock:
            removed = self._poses.pop() if self._poses else None
            count = len(self._poses)
        response.success = removed is not None
        response.message = (
            f"removed the last point, {count} remaining"
            if removed
            else "nothing to undo"
        )
        self.get_logger().info(response.message)
        return response

    def _on_clear(self, _request, response: Trigger.Response) -> Trigger.Response:
        with self._poses_lock:
            count = len(self._poses)
            self._poses.clear()
        response.success = True
        response.message = f"cleared {count} point(s)"
        self.get_logger().info(response.message)
        return response

    def _on_list(self, _request, response: Trigger.Response) -> Trigger.Response:
        with self._poses_lock:
            poses = list(self._poses)
        if not poses:
            response.success = False
            response.message = "no points taught yet"
            return response

        lines = [f"{len(poses)} point(s) in '{self._base_frame}':"]
        total = 0.0
        for index, pose in enumerate(poses, start=1):
            position = pose.pose.position
            if index > 1:
                total += distance(poses[index - 2].pose.position, position)
            lines.append(
                f"  {index}: x={position.x:+.3f} y={position.y:+.3f} z={position.z:+.3f}"
            )
        lines.append(f"  total path length: {total:.3f} m")

        response.success = True
        response.message = "\n".join(lines)
        self.get_logger().info(response.message)
        return response

    def _on_execute(self, _request, response: Trigger.Response) -> Trigger.Response:
        with self._poses_lock:
            poses = list(self._poses)
        if not poses:
            response.success = False
            response.message = "no points taught yet - nothing to execute"
            self.get_logger().warn(response.message)
            return response

        response.success, response.message = self.send_path(poses)
        (self.get_logger().info if response.success else self.get_logger().error)(
            response.message
        )
        return response

    def _on_home(self, _request, response: Trigger.Response) -> Trigger.Response:
        """Send a single HOME segment, moving the arm to its SRDF named state."""
        home = PoseStamped()
        home.header.frame_id = self._base_frame
        home.header.stamp = self.get_clock().now().to_msg()

        response.success, response.message = self.send_path(
            [home], segment_type=TrajectoryType.HOME
        )
        (self.get_logger().info if response.success else self.get_logger().error)(
            response.message
        )
        return response

    # ------------------------------------------------------------ keyboard

    def _keyboard_loop(self) -> None:
        """Run the optional ``input()`` front end on its own, blocking thread."""
        actions = {
            "": self.capture,
            "c": self.capture,
            "u": lambda: self._on_undo(None, Trigger.Response()),
            "l": lambda: self._on_list(None, Trigger.Response()),
            "x": lambda: self._on_clear(None, Trigger.Response()),
            "g": lambda: self._on_execute(None, Trigger.Response()),
        }
        print(
            "\n[teaching] ENTER/c = capture, u = undo, l = list, "
            "x = clear, g = go, q = quit\n"
        )
        while rclpy.ok():
            try:
                key = input("[teaching] > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                return
            if key == "q":
                return
            action = actions.get(key)
            if action is None:
                print("unknown key")
                continue
            action()


def main(args=None) -> int:
    """Entry point. Returns a shell exit status."""
    rclpy.init(args=args)
    node = None
    executor = MultiThreadedExecutor()
    try:
        node = TeachingNode()
        executor.add_node(node)
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception as exc:  # noqa: BLE001
        print(f"teaching_node failed to start: {exc}", file=sys.stderr)
        return 1
    finally:
        if node is not None:
            node.cancel_active_goal()
            executor.remove_node(node)
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
