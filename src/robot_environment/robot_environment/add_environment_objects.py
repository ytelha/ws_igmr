"""Planning scene setup (project Task 4).

MoveIt only avoids what it knows about. Straight out of the URDF/SRDF it knows
the robot's own links and which pairs of them are allowed to touch. It knows
nothing about the plate the robot stands on, or about the welding nozzle
bolted to the flange - and the nozzle is the part that will hit something
first. Until this node has run, collision avoidance in this cell is largely
fictional.

Two kinds of object, and the difference is the point of the task:

===================  ======================  ================================
                     Collision object        Attached collision object
===================  ======================  ================================
Frame                fixed in the world      attached to a robot link
Moves with the arm?  no                      yes
Use for              table, walls, fixtures  the welding nozzle, grippers
===================  ======================  ================================

The nozzle is *attached* to ``tool0``. An attached object travels with the
link and is excluded from colliding with the links listed in ``touch_links``,
which is exactly right: the nozzle is bolted to the flange, so touching it is
not a collision.

Verify it worked, do not assume: open RViz, enable *Scene Geometry* in the
MotionPlanning display, and deliberately plan a motion into the plate. MoveIt
must fail to find a plan. If it happily plans straight through, the object was
never applied - and it is much better to learn that in simulation than with a
real arm.
"""

from __future__ import annotations

import math
import os
import sys
from typing import List

import rclpy
from ament_index_python.packages import get_package_share_directory
from moveit.planning import MoveItPy, PlanningSceneMonitor
from moveit_msgs.msg import AttachedCollisionObject, CollisionObject
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from shape_msgs.msg import SolidPrimitive
from welding_common.geometry import make_pose
from welding_common.mesh_loader import load_mesh
from welding_common.moveit_config import (
    DEFAULT_TOOL_LINK,
    DEFAULT_UR_TYPE,
    build_ur_moveit_config,
)

#: Object ids. Used both to add and to remove, so they live in one place -
#: the original had "nozzel" on the way in and "nozzle" on the way out, so
#: removal silently did nothing.
GROUND_ID = "ground_plate"
NOZZLE_ID = "welding_nozzle"

#: The STL is modelled in centimetres (roughly 6.3 x 9.9 x 6.3 units for a
#: 99 mm long, 63 mm diameter nozzle), so centimetres -> metres.
NOZZLE_MESH_SCALE = 0.01

#: Measured from the mesh: the nozzle extends 99 mm from the mounting face.
NOZZLE_LENGTH = 0.099


class PlanningSceneSetup(Node):
    """Populates the MoveIt planning scene and keeps it alive."""

    def __init__(self) -> None:
        # Same name as the executable and as the <node name=...> in
        # scene_setup.launch.xml, so `ros2 node list` shows what the README
        # says it will whether you launched it or ran it directly.
        super().__init__("scene_setup")

        self.declare_parameter("ur_type", DEFAULT_UR_TYPE)
        self.declare_parameter("tool_link", DEFAULT_TOOL_LINK)
        self.declare_parameter("nozzle_mesh", "welding_nozzle.stl")
        self.declare_parameter("nozzle_mesh_scale", NOZZLE_MESH_SCALE)
        self.declare_parameter("attach_nozzle", True)
        self.declare_parameter("add_ground_plate", True)

        # Ground plate. Everything is a parameter because the plate moves
        # between the lab bench and the robot cell.
        self.declare_parameter("ground_frame", "base_link")
        self.declare_parameter("ground_size", [1.5, 1.5, 0.02])
        self.declare_parameter("ground_position", [0.0, 0.0, -0.011])

        self._ur_type: str = self.get_parameter("ur_type").value
        self._tool_link: str = self.get_parameter("tool_link").value
        self._nozzle_mesh: str = self.get_parameter("nozzle_mesh").value
        self._nozzle_scale: float = self.get_parameter("nozzle_mesh_scale").value

        self.get_logger().info(f"Starting MoveItPy for a {self._ur_type}")
        self._moveit = MoveItPy(
            node_name="scene_setup_moveit",
            config_dict=build_ur_moveit_config(ur_type=self._ur_type),
        )
        self._psm: PlanningSceneMonitor = self._moveit.get_planning_scene_monitor()

        if self.get_parameter("add_ground_plate").value:
            self.add_ground_plate()
        if self.get_parameter("attach_nozzle").value:
            self.attach_nozzle()

        self.get_logger().info(
            "Planning scene populated. Enable 'Scene Geometry' in RViz's "
            "MotionPlanning display to see it."
        )

    # ------------------------------------------------------------- objects

    def add_ground_plate(self) -> None:
        """Add the plate the robot is bolted to as a world collision object."""
        size: List[float] = [float(v) for v in self.get_parameter("ground_size").value]
        position: List[float] = [
            float(v) for v in self.get_parameter("ground_position").value
        ]
        frame: str = self.get_parameter("ground_frame").value

        plate = CollisionObject()
        plate.header.frame_id = frame
        plate.id = GROUND_ID

        box = SolidPrimitive()
        box.type = SolidPrimitive.BOX
        # float() on every element is not decoration: SolidPrimitive.dimensions
        # is float64[], and a Python int raises AssertionError inside rclpy.
        box.dimensions = size

        plate.primitives.append(box)
        plate.primitive_poses.append(make_pose(*position))
        plate.operation = CollisionObject.ADD

        with self._psm.read_write() as scene:
            scene.apply_collision_object(plate)
            scene.current_state.update()

        top = position[2] + size[2] / 2.0
        self.get_logger().info(
            f"Added '{GROUND_ID}': {size[0]}x{size[1]}x{size[2]} m in '{frame}', "
            f"top surface at z={top:+.3f} m"
        )
        if top > 0.0:
            self.get_logger().warn(
                f"The plate's top surface is at z={top:+.3f} m, i.e. above the "
                f"robot base origin. The base link will be inside it and every "
                f"plan will fail. Lower ground_position[2]."
            )

    def attach_nozzle(self) -> None:
        """Attach the welding nozzle mesh to the tool flange."""
        path = os.path.join(
            get_package_share_directory("robot_environment"),
            "meshes",
            self._nozzle_mesh,
        )
        try:
            mesh = load_mesh(path, scale=self._nozzle_scale)
        except (FileNotFoundError, ValueError) as exc:
            self.get_logger().error(
                f"Could not load the nozzle mesh: {exc}. Continuing WITHOUT the "
                f"nozzle in the planning scene - collision checking around the "
                f"tool is now incomplete."
            )
            return

        # The mesh is modelled pointing along +y from its origin, so rotate it
        # by +90 deg about x to send it down the tool's +z approach axis.
        mesh_pose = make_pose(z=0.001, roll=math.pi / 2.0, yaw=math.pi)

        nozzle = AttachedCollisionObject()
        nozzle.link_name = self._tool_link
        # touch_links: the links the nozzle is allowed to be in contact with.
        # Without them, the nozzle is permanently "colliding" with the flange
        # it is bolted to and no plan is ever found.
        nozzle.touch_links = [self._tool_link, "flange", "wrist_3_link"]

        # Build the inner CollisionObject FIRST and assign it once. The
        # original set fields on nozzle.object and *then* replaced the whole
        # object, wiping the id - so the nozzle went in unnamed and could
        # never be removed again.
        collision_object = CollisionObject()
        collision_object.id = NOZZLE_ID
        collision_object.header.frame_id = self._tool_link
        collision_object.meshes.append(mesh)
        collision_object.mesh_poses.append(mesh_pose)
        collision_object.operation = CollisionObject.ADD
        nozzle.object = collision_object

        with self._psm.read_write() as scene:
            scene.process_attached_collision_object(nozzle)
            scene.current_state.update()

        self.get_logger().info(
            f"Attached '{NOZZLE_ID}' ({len(mesh.triangles)} triangles, "
            f"{NOZZLE_LENGTH * 1000:.0f} mm long) to '{self._tool_link}'"
        )

    def remove_objects(self) -> None:
        """Take everything back out, so a relaunch starts from a clean scene."""
        try:
            # An attached object must be DETACHed before it can be removed:
            # remove_world_object() does not touch attached objects at all.
            detach = AttachedCollisionObject()
            detach.link_name = self._tool_link
            detach.object.id = NOZZLE_ID
            detach.object.operation = CollisionObject.REMOVE

            with self._psm.read_write() as scene:
                scene.process_attached_collision_object(detach)
                scene.remove_world_object(NOZZLE_ID)
                scene.remove_world_object(GROUND_ID)
                scene.current_state.update()
            self.get_logger().info("Planning scene cleaned up")
        except Exception as exc:  # noqa: BLE001 - never block shutdown
            self.get_logger().warn(f"Could not clean up the planning scene: {exc}")

    def shutdown(self) -> None:
        """Remove the objects and stop MoveIt's C++ threads, in that order."""
        self.remove_objects()
        try:
            self._moveit.shutdown()
        except Exception:  # noqa: BLE001
            pass


def main(args=None) -> int:
    """Entry point. Returns a shell exit status."""
    rclpy.init(args=args)
    node = None
    executor = MultiThreadedExecutor()
    try:
        node = PlanningSceneSetup()
        executor.add_node(node)
        # The original spun on `while True: continue`, which pins a CPU core at
        # 100 % and never lets rclpy do anything. Blocking in the executor is
        # both correct and free.
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception as exc:  # noqa: BLE001
        print(f"scene_setup failed to start: {exc}", file=sys.stderr)
        return 1
    finally:
        if node is not None:
            executor.remove_node(node)
            node.shutdown()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
