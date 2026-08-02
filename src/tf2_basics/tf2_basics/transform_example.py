"""tf2 example: look transforms up out of the buffer.

Run the frame publishers first, in another terminal::

    ros2 launch tf2_basics basics_02.launch.xml
    ros2 run tf2_basics transform_01

The point of the exercise is the last lookup: ``map -> my_new_frame`` was
never published by anybody. tf composes it from the two transforms that were,
which is why the welding project can ask for ``base_link -> marker_pose``
without doing any matrix algebra of its own.
"""

import sys
from typing import Optional

import rclpy
from geometry_msgs.msg import TransformStamped
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import TransformException
from tf2_ros.buffer import Buffer
from tf2_ros.transform_listener import TransformListener


def print_transform(
    buffer: Buffer, node: Node, target: str, source: str
) -> Optional[TransformStamped]:
    """Look up and print one transform, or explain why it is not available."""
    try:
        # Time() - the zero time - means "the latest available transform".
        # Asking for now() is the usual beginner trap: the newest data is
        # always slightly in the past, so a lookup at now() extrapolates and
        # raises, and the failure looks like a missing frame.
        transform = buffer.lookup_transform(
            target, source, Time(), timeout=Duration(seconds=1.0)
        )
    except TransformException as exc:
        # The original printed a bare "Error", which tells you nothing. tf2's
        # own exception message names the missing link in the chain.
        node.get_logger().error(f"{target} <- {source} unavailable: {exc}")
        return None

    translation = transform.transform.translation
    rotation = transform.transform.rotation
    print(f"=== transformation: {target} <- {source}")
    print(
        f"  translation: x={translation.x:+.3f} "
        f"y={translation.y:+.3f} z={translation.z:+.3f}"
    )
    print(
        f"  rotation:    x={rotation.x:+.3f} y={rotation.y:+.3f} "
        f"z={rotation.z:+.3f} w={rotation.w:+.3f}"
    )
    print("-" * 12)
    return transform


def main(args=None) -> int:
    rclpy.init(args=args)
    # The buffer used to be a module-level global, created at import time and
    # shared by every function. Keeping it local makes the lifetime obvious
    # and stops a second import from resurrecting a stale buffer.
    node = rclpy.create_node("tf_example")
    buffer = Buffer(cache_time=Duration(seconds=5))
    # spin_thread=False, because this function spins the node itself below.
    # With spin_thread=True the listener adds *this* node to a private
    # SingleThreadedExecutor, and spin_until_future_complete() then adds the
    # same node to a second one. A node belongs to one executor: the second
    # add silently steals it, and the two executors race over the same
    # callbacks. One executor, spun in one place, is the whole fix.
    listener = TransformListener(buffer, node, spin_thread=False)

    try:
        for target, source in (
            ("map", "base_link"),
            ("base_link", "my_new_frame"),
            ("map", "my_new_frame"),  # never published - tf composes it
        ):
            future = buffer.wait_for_transform_async(target, source, Time())
            rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
            print_transform(buffer, node, target, source)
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
