#!/usr/bin/env python3
"""Self-test for ``check_workspace.py``.

A checker that always passes is worse than no checker: it produces confidence
without evidence. So each test copies the workspace to a temporary directory,
reintroduces one of the bugs the project actually had, and asserts that the
checker notices. If a check ever stops working, one of these goes red.

The last test asserts that the workspace as committed is clean, which is the
part that would otherwise be taken on trust.

Run it with either::

    python3 tools/test_check_workspace.py     # no pytest needed
    python3 -m pytest tools/test_check_workspace.py -v
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from typing import Callable, List, Tuple

TOOLS = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(TOOLS)
CHECKER = os.path.join(TOOLS, "check_workspace.py")


def run_checker(workspace: str) -> Tuple[int, str]:
    """Run the checker against ``workspace`` and return (exit code, output)."""
    result = subprocess.run(
        [sys.executable, os.path.join(workspace, "tools", "check_workspace.py")],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout + result.stderr


def sandbox() -> str:
    """A throwaway copy of src/ + tools/, so a test can safely break things."""
    root = tempfile.mkdtemp(prefix="ws_igmr_check_")
    shutil.copytree(os.path.join(WORKSPACE, "src"), os.path.join(root, "src"))
    shutil.copytree(os.path.join(WORKSPACE, "tools"), os.path.join(root, "tools"))
    return root


def edit(path: str, old: str, new: str) -> None:
    """Replace ``old`` with ``new``, failing loudly if it is not there."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if old not in text:
        raise AssertionError(f"{path} does not contain {old!r} - test is stale")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text.replace(old, new, 1))


def expect_failure(root: str, check_id: str) -> None:
    code, output = run_checker(root)
    assert code == 1, f"expected {check_id} to fail, but the checker passed:\n{output}"
    assert f"FAIL  [{check_id}]" in output, (
        f"expected a {check_id} failure, got:\n{output}"
    )


# --------------------------------------------------------------- the tests


def test_c01_catches_a_syntax_error() -> None:
    """F-class: a file that does not compile."""
    root = sandbox()
    path = os.path.join(root, "src", "ur_mover", "ur_mover", "ur_executor.py")
    with open(path, "a", encoding="utf-8") as handle:
        handle.write("\ndef broken(:\n    pass\n")
    expect_failure(root, "C01")


def test_c03_catches_ros1_substitution() -> None:
    """F07: ``$(arg ...)`` is ROS 1 and is a parse error in ROS 2."""
    root = sandbox()
    path = os.path.join(
        root, "src", "robot_environment", "launch", "safety.launch.xml"
    )
    edit(path, 'value="$(var sim)"', 'value="$(arg sim)"')
    expect_failure(root, "C03")


def test_c04_catches_an_undeclared_variable() -> None:
    """A typo in a $(var ...) name is a launch-time failure, not a parse error."""
    root = sandbox()
    path = os.path.join(root, "src", "robot_launcher", "launch", "welding.launch.xml")
    edit(path, 'value="$(var tag_id)"', 'value="$(var tag_idd)"')
    expect_failure(root, "C04")


def test_c05_catches_an_include_from_the_wrong_package() -> None:
    """F08: track_apriltag.launch was included from apriltag_ros, not camera_bringup."""
    root = sandbox()
    path = os.path.join(
        root, "src", "robot_environment", "launch", "safety.launch.xml"
    )
    edit(
        path,
        "$(find-pkg-share camera_bringup)/launch/track_apriltag.launch.xml",
        "$(find-pkg-share apriltag_ros)/launch/track_apriltag.launch",
    )
    expect_failure(root, "C05")


def test_c06_catches_an_argument_the_include_does_not_accept() -> None:
    root = sandbox()
    path = os.path.join(root, "src", "robot_launcher", "launch", "welding.launch.xml")
    edit(path, '<arg name="tag_id"       value=', '<arg name="tag_identity" value=')
    expect_failure(root, "C06")


def test_c07_catches_a_renamed_entry_point() -> None:
    """F44: the launch files and setup.py must agree on executable names."""
    root = sandbox()
    path = os.path.join(root, "src", "ur_mover", "setup.py")
    edit(path, "'welding_path_server = ", "'move_ur_action_server = ")
    expect_failure(root, "C07")


def test_c08_catches_a_missing_entry_point_function() -> None:
    root = sandbox()
    path = os.path.join(root, "src", "ur_mover", "setup.py")
    edit(path, "ur_mover.ur_teacher:main", "ur_mover.ur_teacher:start_commander")
    expect_failure(root, "C08")


def test_c09_catches_an_uninstalled_launch_directory() -> None:
    """F12: setup.py installed meshes/ but not launch/."""
    root = sandbox()
    path = os.path.join(root, "src", "robot_environment", "setup.py")
    edit(
        path,
        "('share/' + package_name + '/launch', glob('launch/*.launch.xml')),",
        "",
    )
    expect_failure(root, "C09")


def test_c10_catches_a_parameter_the_node_never_declares() -> None:
    root = sandbox()
    path = os.path.join(root, "src", "robot_launcher", "launch", "welding.launch.xml")
    edit(path, '<param name="z_offset"', '<param name="z_offsett"')
    expect_failure(root, "C10")


def test_c11_catches_the_original_interface_mismatch() -> None:
    """F01/F02/F03: the action definition and the code drifted apart."""
    root = sandbox()
    path = os.path.join(
        root, "src", "welding_robot_msgs", "action", "WeldingPath.action"
    )
    edit(path, "geometry_msgs/PoseStamped[] waypoints", "geometry_msgs/PoseStamped[] poses")
    expect_failure(root, "C11")


def test_c11_catches_a_missing_trajectory_type_constant() -> None:
    """F03: the code compared against TrajectoryType.PTP, which never existed."""
    root = sandbox()
    path = os.path.join(root, "src", "welding_robot_msgs", "msg", "TrajectoryType.msg")
    edit(path, "uint8 LINEAR = 1", "uint8 LIN = 1")
    expect_failure(root, "C11")


def test_c12_catches_a_todo_manifest() -> None:
    """F45: every package.xml used to say 'TODO: License declaration'."""
    root = sandbox()
    path = os.path.join(root, "src", "welding_common", "package.xml")
    edit(path, "<license>Apache-2.0</license>", "<license>TODO</license>")
    expect_failure(root, "C12")


def test_c13_catches_an_undeclared_dependency() -> None:
    """F41: imports that package.xml never mentions break rosdep on a clean machine."""
    root = sandbox()
    path = os.path.join(root, "src", "ur_mover", "package.xml")
    edit(path, "<depend>std_srvs</depend>", "")
    expect_failure(root, "C13")


def test_c14_catches_a_calibration_mismatch() -> None:
    """The bug this checker found: usb_cam silently refusing the intrinsics."""
    root = sandbox()
    path = os.path.join(root, "src", "camera_bringup", "launch", "webcam.launch.xml")
    edit(path, '<arg name="image_width"     default="640"/>',
         '<arg name="image_width"     default="1280"/>')
    expect_failure(root, "C14")


def test_the_real_workspace_is_clean() -> None:
    """The point of all of the above: this assertion means something."""
    code, output = run_checker(WORKSPACE)
    assert code == 0, f"the workspace does not pass its own checks:\n{output}"


# ------------------------------------------------------------------- main


def main() -> int:
    tests: List[Tuple[str, Callable[[], None]]] = [
        (name, value)
        for name, value in sorted(globals().items())
        if name.startswith("test_") and callable(value)
    ]
    failures = 0
    for name, test in tests:
        buffer = io.StringIO()
        try:
            with redirect_stdout(buffer):
                test()
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {name}\n      {exc}")
        except Exception as exc:  # noqa: BLE001 - report, do not abort the run
            failures += 1
            print(f"ERROR {name}\n      {type(exc).__name__}: {exc}")
        else:
            print(f"ok    {name}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
