"""MoveIt 2 configuration for the UR welding cell.

Why this file exists
--------------------
``MoveItPy`` does not read the parameters of the running ``move_group`` node.
It builds its *own* internal MoveIt stack, so every process that instantiates
``MoveItPy`` must be handed a complete configuration dictionary: robot
description, semantic description, kinematics, joint limits and the planning
pipelines it is allowed to use.

The original project pasted a ~60 line configuration literal into both
``ur_mover`` and ``robot_environment``. The two copies had already started to
drift, which is exactly the failure mode a shared library package prevents.
Change the planner set-up here and every node picks it up.

Both planning pipelines are configured on purpose:

``pilz_ind``
    The Pilz Industrial Motion Planner. Deterministic ``PTP`` / ``LIN`` /
    ``CIRC`` primitives. This is what welding actually needs - a straight,
    predictable line between two taught points - and it turns the "arcs
    between points" bonus task into a planner configuration choice.

``ompl``
    Sampling based. Used as the fallback when a ``LIN`` motion is not
    achievable (e.g. the straight line passes through a singularity or a
    collision object). OMPL will find *some* collision-free path; the shape of
    that path is not guaranteed, which is why it is never the first choice for
    a weld segment.
"""

from __future__ import annotations

from typing import Any, Dict

from moveit_configs_utils import MoveItConfigsBuilder

# --------------------------------------------------------------------------
# Defaults. Override per call rather than editing them.
# --------------------------------------------------------------------------

#: MoveIt configuration package shipped by the UR driver.
UR_MOVEIT_PACKAGE = "ur_moveit_config"

#: Robot variant in the IGMR cell. Used to expand the SRDF xacro.
DEFAULT_UR_TYPE = "ur7e"

#: Name of the planning group in the UR SRDF.
DEFAULT_PLANNING_GROUP = "ur_manipulator"

#: Flange link the UR driver publishes. Cartesian goals are expressed for it.
DEFAULT_TOOL_LINK = "tool0"

#: Safety brief: first motions run at 20 % of the joint limits.
DEFAULT_VELOCITY_SCALING = 0.2
DEFAULT_ACCELERATION_SCALING = 0.2

#: Pipeline identifiers used in the dictionary below and by the motion server.
PILZ_PIPELINE = "pilz_ind"
OMPL_PIPELINE = "ompl"

_REQUEST_ADAPTERS = [
    "default_planning_request_adapters/ResolveConstraintFrames",
    "default_planning_request_adapters/ValidateWorkspaceBounds",
    "default_planning_request_adapters/CheckStartStateBounds",
    "default_planning_request_adapters/CheckStartStateCollision",
]


def build_ur_moveit_config(
    ur_type: str = DEFAULT_UR_TYPE,
    velocity_scaling: float = DEFAULT_VELOCITY_SCALING,
    acceleration_scaling: float = DEFAULT_ACCELERATION_SCALING,
    planning_time: float = 5.0,
    wait_for_initial_state_timeout: float = 10.0,
) -> Dict[str, Any]:
    """Return the parameter dictionary for a ``MoveItPy`` instance.

    Built lazily inside a function rather than at import time: the underlying
    ``MoveItConfigsBuilder`` runs ``xacro`` and touches the filesystem. Doing
    that at module import turns a missing ``ur_moveit_config`` into an
    ``ImportError`` at ``ros2 run`` time with a traceback that points at the
    import line instead of at the real problem.

    Args:
        ur_type: UR variant, used to expand ``srdf/ur.srdf.xacro``.
        velocity_scaling: default joint velocity scaling in ``(0.0, 1.0]``.
        acceleration_scaling: default joint acceleration scaling in ``(0.0, 1.0]``.
        planning_time: per-attempt planning budget in seconds.
        wait_for_initial_state_timeout: how long the planning scene monitor
            waits for the first ``/joint_states`` message before giving up.
            If this expires you get a node that starts fine and then fails
            every plan, so it is generous on purpose.

    Returns:
        A dictionary suitable for ``MoveItPy(node_name=..., config_dict=...)``.

    Raises:
        RuntimeError: if the MoveIt configuration cannot be generated, with a
            message pointing at the usual cause (driver package not installed
            or not sourced).
    """
    if not 0.0 < velocity_scaling <= 1.0:
        raise ValueError(f"velocity_scaling must be in (0, 1], got {velocity_scaling}")
    if not 0.0 < acceleration_scaling <= 1.0:
        raise ValueError(
            f"acceleration_scaling must be in (0, 1], got {acceleration_scaling}"
        )

    try:
        base = (
            MoveItConfigsBuilder(
                robot_name="ur_robot", package_name=UR_MOVEIT_PACKAGE
            )
            .robot_description_semantic("srdf/ur.srdf.xacro", {"name": ur_type})
            .to_dict()
        )
    except Exception as exc:  # noqa: BLE001 - re-raised with a better message
        raise RuntimeError(
            f"Could not build the MoveIt configuration for '{ur_type}'. "
            f"Is ros-jazzy-ur-moveit-config installed and is the workspace "
            f"sourced? Original error: {exc}"
        ) from exc

    base.update(
        {
            "planning_scene_monitor": {
                "name": "planning_scene_monitor",
                "robot_description": "robot_description",
                "joint_state_topic": "/joint_states",
                "attached_collision_object_topic": "/moveit_cpp/planning_scene_monitor",
                "publish_planning_scene_topic": "/moveit_cpp/publish_planning_scene",
                "monitored_planning_scene_topic": "/moveit_cpp/monitored_planning_scene",
                "wait_for_initial_state_timeout": wait_for_initial_state_timeout,
            },
            "planning_pipelines": {
                "pipeline_names": [OMPL_PIPELINE, PILZ_PIPELINE],
            },
            # Defaults applied when a PlanRequestParameters is constructed
            # without an explicit namespace.
            "plan_request_params": {
                "planning_attempts": 1,
                "planning_pipeline": PILZ_PIPELINE,
                "planning_time": planning_time,
                "planner_id": "PTP",
                "max_velocity_scaling_factor": velocity_scaling,
                "max_acceleration_scaling_factor": acceleration_scaling,
            },
            OMPL_PIPELINE: {
                "planning_plugins": ["ompl_interface/OMPLPlanner"],
                "request_adapters": list(_REQUEST_ADAPTERS),
                "response_adapters": [
                    "default_planning_response_adapters/AddTimeOptimalParameterization",
                    "default_planning_response_adapters/ValidateSolution",
                    "default_planning_response_adapters/DisplayMotionPath",
                ],
                "start_state_max_bounds_error": 0.1,
            },
            PILZ_PIPELINE: {
                "planner_id": "PTP",
                "planning_plugins": [
                    "pilz_industrial_motion_planner/CommandPlanner"
                ],
                "request_adapters": list(_REQUEST_ADAPTERS),
                # No AddTimeOptimalParameterization here: Pilz already emits a
                # fully time-parameterised trajectory that respects the
                # requested Cartesian primitive. Re-parameterising it would
                # discard the constant-velocity profile a weld needs.
                "response_adapters": [
                    "default_planning_response_adapters/ValidateSolution",
                    "default_planning_response_adapters/DisplayMotionPath",
                ],
                "start_state_max_bounds_error": 0.1,
                "default_planner_config": "PTP",
                "capabilities": (
                    "pilz_industrial_motion_planner/MoveGroupSequenceAction "
                    "pilz_industrial_motion_planner/MoveGroupSequenceService"
                ),
            },
        }
    )
    return base
