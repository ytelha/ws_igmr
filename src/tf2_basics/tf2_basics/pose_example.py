"""tf2 example: move a PoseStamped from one frame into another.

Run the frame publishers first, in another terminal::

    ros2 launch tf2_basics basics_02.launch.xml
    ros2 run tf2_basics pose_01

This is the operation the teaching node performs on every captured point, so
it is worth being able to do it from memory.
"""

import math
import sys

import rclpy
import tf2_geometry_msgs  # noqa: F401 - registers PoseStamped with tf2
import tf_transformations
from geometry_msgs.msg import Pose, PoseStamped, Quaternion
from rclpy.duration import Duration
from rclpy.time import Time
from tf2_ros import TransformException
from tf2_ros.buffer import Buffer
from tf2_ros.transform_listener import TransformListener


def create_pose_stamped(frame_id: str = "map") -> PoseStamped:
    """Build a pose 10 cm out along each axis, flipped 180 degrees about x."""
    pose = Pose()
    pose.position.x = 0.1
    pose.position.y = 0.1
    pose.position.z = 0.1

    # math.pi, not 3.1415. The truncation is 0.0018 degrees here, which is
    # harmless, but the habit is not: the same shortcut in the nozzle mount
    # transform is a visible tilt.
    q = tf_transformations.quaternion_from_euler(math.pi, 0.0, 0.0)
    pose.orientation = Quaternion(x=q[0], y=q[1], z=q[2], w=q[3])

    pose_stamped = PoseStamped()
    pose_stamped.pose = pose
    pose_stamped.header.frame_id = frame_id
    # .to_msg() is required. header.stamp is a builtin_interfaces/Time message;
    # assigning an rclpy.time.Time object to it raises AssertionError inside
    # rclpy, some distance from this line.
    # The zero stamp means "latest available", which is what you want here.
    pose_stamped.header.stamp = Time().to_msg()
    return pose_stamped


def main(args=None) -> int:
    rclpy.init(args=args)
    node = rclpy.create_node("tf_node")
    buffer = Buffer(cache_time=Duration(seconds=5))
    # spin_thread=False: this function spins the node itself via
    # spin_until_future_complete(). See transform_example.py for why running
    # both is a bug rather than belt-and-braces.
    listener = TransformListener(buffer, node, spin_thread=False)

    pose_stamped = create_pose_stamped()
    print("=== original pose_stamped:")
    print(pose_stamped)
    print("-" * 12)

    try:
        future = buffer.wait_for_transform_async("base_link", "map", Time())
        rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)

        transformed = buffer.transform(
            object_stamped=pose_stamped,
            target_frame="base_link",
            timeout=Duration(seconds=1.0),
        )
        print("=== transformed into base_link:")
        print(transformed)
        print("-" * 12)
    except TransformException as exc:
        # The original wrapped this in a bare `except:` that was commented out.
        # A bare except also swallows KeyboardInterrupt and SystemExit; catch
        # the exception you actually expect and say what to do about it.
        node.get_logger().error(
            f"Could not transform the pose: {exc}\n"
            f"Are the frames being published? Start them with:\n"
            f"  ros2 launch tf2_basics basics_02.launch.xml"
        )
        return 1
    except KeyboardInterrupt:
        pass
    finally:
        del listener
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
