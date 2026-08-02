"""Small, dependency-free geometry helpers.

The course material reaches for ``tf_transformations`` for a single
quaternion conversion. That package is an optional extra
(``ros-jazzy-tf-transformations``) which itself depends on ``transforms3d``,
and a missing wheel is a confusing ``ImportError`` in the middle of a demo.
The three functions actually needed here are a dozen lines of arithmetic, so
they live in the workspace instead. ROS convention is used throughout:
right-handed frames, quaternions ordered ``(x, y, z, w)``, angles in radians.
"""

from __future__ import annotations

import math
from typing import Sequence, Tuple

from geometry_msgs.msg import Point, Pose, Quaternion

#: Quaternion for "rotate 180 degrees about x", i.e. flip the tool z-axis to
#: point straight down. This is the welding orientation the brief requires:
#: "the nozzle's endpoint should always be orthogonal towards the XY-plane".
TOOL_POINTING_DOWN: Tuple[float, float, float, float] = (1.0, 0.0, 0.0, 0.0)


def quaternion_from_rpy(
    roll: float, pitch: float, yaw: float
) -> Tuple[float, float, float, float]:
    """Convert fixed-axis roll/pitch/yaw to a quaternion ``(x, y, z, w)``.

    Uses the ZYX (yaw-pitch-roll) intrinsic convention, which is the same one
    ``tf_transformations.quaternion_from_euler`` and ``static_transform_publisher``
    use, so values copied between them mean the same thing.
    """
    cr, sr = math.cos(roll * 0.5), math.sin(roll * 0.5)
    cp, sp = math.cos(pitch * 0.5), math.sin(pitch * 0.5)
    cy, sy = math.cos(yaw * 0.5), math.sin(yaw * 0.5)

    return (
        sr * cp * cy - cr * sp * sy,  # x
        cr * sp * cy + sr * cp * sy,  # y
        cr * cp * sy - sr * sp * cy,  # z
        cr * cp * cy + sr * sp * sy,  # w
    )


def quaternion_msg(
    roll: float = 0.0, pitch: float = 0.0, yaw: float = 0.0
) -> Quaternion:
    """``quaternion_from_rpy`` as a ready-to-assign ``geometry_msgs/Quaternion``."""
    x, y, z, w = quaternion_from_rpy(roll, pitch, yaw)
    return Quaternion(x=x, y=y, z=z, w=w)


def quaternion_slerp(
    q0: Sequence[float], q1: Sequence[float], t: float
) -> Tuple[float, float, float, float]:
    """Spherical linear interpolation between two ``(x, y, z, w)`` quaternions.

    Needed for the "interpolate orientation between two taught angles" bonus
    task. Component-wise linear interpolation is *not* a valid substitute: it
    produces non-uniform angular velocity and unnormalised quaternions.
    """
    t = min(max(t, 0.0), 1.0)
    dot = sum(a * b for a, b in zip(q0, q1))

    # q and -q are the same rotation; pick the short way round.
    if dot < 0.0:
        q1 = tuple(-c for c in q1)
        dot = -dot

    if dot > 0.9995:  # nearly parallel - lerp and renormalise, slerp is unstable
        result = tuple(a + t * (b - a) for a, b in zip(q0, q1))
        norm = math.sqrt(sum(c * c for c in result)) or 1.0
        return tuple(c / norm for c in result)  # type: ignore[return-value]

    theta_0 = math.acos(dot)
    sin_theta_0 = math.sin(theta_0)
    theta = theta_0 * t
    s0 = math.sin(theta_0 - theta) / sin_theta_0
    s1 = math.sin(theta) / sin_theta_0
    return tuple(s0 * a + s1 * b for a, b in zip(q0, q1))  # type: ignore[return-value]


def make_pose(
    x: float = 0.0,
    y: float = 0.0,
    z: float = 0.0,
    roll: float = 0.0,
    pitch: float = 0.0,
    yaw: float = 0.0,
) -> Pose:
    """Build a ``geometry_msgs/Pose`` with every field an explicit ``float``.

    ``rclpy`` type-checks message assignment: putting a Python ``int`` (or a
    ``numpy.float32``) into a ``float64`` field raises ``AssertionError`` at
    publish time, a long way from the line that caused it. Funnelling pose
    construction through this helper makes that class of bug impossible.
    """
    pose = Pose()
    pose.position = Point(x=float(x), y=float(y), z=float(z))
    pose.orientation = quaternion_msg(roll, pitch, yaw)
    return pose


def distance(a: Point, b: Point) -> float:
    """Euclidean distance between two ``geometry_msgs/Point`` messages."""
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)
