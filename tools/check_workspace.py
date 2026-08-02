#!/usr/bin/env python3
"""Static consistency checker for the ws_igmr workspace.

Runs with a bare Python 3.8+ interpreter. No ROS, no colcon, no third-party
packages - which is the point: it catches the errors that used to be found
only by building on the lab machine, and it catches them in a second.

What it checks, and why each one earned its place:

===  ============================================================
C01  Every Python file compiles.
C02  Every XML file is well-formed.
C03  No ROS 1 ``$(arg ...)`` substitutions in ROS 2 launch files (F07).
C04  Every ``$(var X)`` resolves to an ``<arg>``/``<let>`` in the same file.
C05  ``<include file="$(find-pkg-share P)/...">`` resolves to a real file in
     a real package, and that file is actually installed by P (F08, F12).
C06  Every ``<arg>`` passed into an include is declared by the included file.
C07  ``<node pkg exec>`` names an executable the package really installs (F44).
C08  Every ``console_scripts`` entry point points at a real ``module:function``.
C09  Every directory a package ships (launch/, config/, meshes/) is installed
     by its setup.py or CMakeLists.txt (F12).
C10  Every ``<param>`` set on an in-workspace node is declared by that node.
C11  Field names read off action/message objects exist in the .action/.msg
     definitions (F01, F02, F03).
C12  Manifests are complete: no TODOs, license set, build_type matches the
     build files that are present (F45).
C13  Every ROS package imported by a node is declared in its package.xml (F41).
C14  usb_cam launch defaults agree with the calibration YAML, so the camera
     loads its intrinsics without the warning the brief forbids.
C15  No stale colcon output shadowing the sources.
===  ============================================================

Usage::

    python3 tools/check_workspace.py            # from the workspace root
    python3 tools/check_workspace.py --verbose  # list every check that passed
    echo $?                                     # 0 = clean, 1 = problems
"""

from __future__ import annotations

import argparse
import ast
import os
import re
import sys
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Set, Tuple

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(WORKSPACE, "src")

#: Python module -> the ROS package that must be declared in package.xml.
#: Only modules that come from a ROS package are listed; the standard library
#: and setuptools are not dependencies.
ROS_MODULE_TO_PACKAGE = {
    "rclpy": "rclpy",
    "geometry_msgs": "geometry_msgs",
    "shape_msgs": "shape_msgs",
    "std_msgs": "std_msgs",
    "std_srvs": "std_srvs",
    "sensor_msgs": "sensor_msgs",
    "moveit": "moveit_py",
    "moveit_msgs": "moveit_msgs",
    "moveit_configs_utils": "moveit_configs_utils",
    "tf2_ros": "tf2_ros",
    "tf2_geometry_msgs": "tf2_geometry_msgs",
    "tf2_msgs": "tf2_msgs",
    "tf_transformations": "tf_transformations",
    "ament_index_python": "ament_index_python",
    "builtin_interfaces": "builtin_interfaces",
    "action_msgs": "action_msgs",
}

#: Packages installed from apt that a launch file may reference. Anything not
#: here and not in the workspace is reported as unknown rather than assumed.
KNOWN_EXTERNAL_PACKAGES = {
    "apriltag_ros",
    "image_proc",
    "rviz2",
    "tf2_ros",
    "ur_moveit_config",
    "ur_robot_driver",
    "usb_cam",
}

#: Executables provided by those external packages, so C07 can check them too.
EXTERNAL_EXECUTABLES = {
    "apriltag_ros": {"apriltag_node"},
    "image_proc": {"rectify_node", "image_proc"},
    "rviz2": {"rviz2"},
    "tf2_ros": {"static_transform_publisher", "tf2_echo", "tf2_monitor"},
    "usb_cam": {"usb_cam_node_exe"},
}

VAR_PATTERN = re.compile(r"\$\(var\s+([A-Za-z0-9_]+)\s*\)")
ROS1_ARG_PATTERN = re.compile(r"\$\(arg\s+[A-Za-z0-9_]+\s*\)")
FIND_PKG_PATTERN = re.compile(r"\$\(find-pkg-share\s+([A-Za-z0-9_]+)\s*\)([^\"'\s]*)")
COMMENT_PATTERN = re.compile(r"<!--.*?-->", re.S)


class Report:
    """Collects problems so that every check runs, not just the first failure."""

    def __init__(self, verbose: bool = False) -> None:
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.passed = 0
        self.verbose = verbose

    def error(self, check: str, where: str, message: str) -> None:
        self.errors.append(f"[{check}] {where}: {message}")

    def warn(self, check: str, where: str, message: str) -> None:
        self.warnings.append(f"[{check}] {where}: {message}")

    def ok(self, check: str, where: str) -> None:
        self.passed += 1
        if self.verbose:
            print(f"  ok  [{check}] {where}")


# ---------------------------------------------------------------- discovery


class Package:
    """One ROS package found under ``src/``."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.name = os.path.basename(path)
        self.manifest = os.path.join(path, "package.xml")
        self.setup_py = os.path.join(path, "setup.py")
        self.cmakelists = os.path.join(path, "CMakeLists.txt")
        self.build_type: Optional[str] = None
        self.declared_deps: Set[str] = set()
        self.executables: Dict[str, str] = {}     # exec name -> "module:function"
        self.installed_dirs: Set[str] = set()     # dirs shipped into share/
        self.installed_globs: Set[str] = set()    # e.g. "launch/*.launch.xml"

    @property
    def is_python(self) -> bool:
        return self.build_type == "ament_python"

    def relative(self, path: str) -> str:
        return os.path.relpath(path, WORKSPACE)


def discover_packages() -> List[Package]:
    packages = []
    for entry in sorted(os.listdir(SRC)):
        path = os.path.join(SRC, entry)
        if os.path.isfile(os.path.join(path, "package.xml")):
            packages.append(Package(path))
    return packages


def walk(root: str, suffix: str) -> List[str]:
    """Every file under ``root`` ending in ``suffix``, skipping build output."""
    found = []
    for directory, subdirs, files in os.walk(root):
        subdirs[:] = [
            d
            for d in subdirs
            if d not in {"build", "install", "log", "__pycache__", ".git"}
        ]
        for name in sorted(files):
            if name.endswith(suffix):
                found.append(os.path.join(directory, name))
    return found


# ------------------------------------------------------------------ C01/C02


def check_python_compiles(report: Report) -> None:
    for path in walk(SRC, ".py"):
        rel = os.path.relpath(path, WORKSPACE)
        try:
            with open(path, encoding="utf-8") as handle:
                compile(handle.read(), path, "exec")
        except SyntaxError as exc:
            report.error("C01", rel, f"syntax error line {exc.lineno}: {exc.msg}")
        else:
            report.ok("C01", rel)


def check_xml_wellformed(report: Report) -> List[Tuple[str, ET.Element]]:
    trees = []
    for path in walk(SRC, ".xml"):
        rel = os.path.relpath(path, WORKSPACE)
        try:
            trees.append((path, ET.parse(path).getroot()))
        except ET.ParseError as exc:
            report.error("C02", rel, f"not well-formed XML: {exc}")
        else:
            report.ok("C02", rel)
    return trees


# -------------------------------------------------------------- manifests


def parse_manifests(report: Report, packages: List[Package]) -> None:
    dep_tags = (
        "depend",
        "build_depend",
        "buildtool_depend",
        "exec_depend",
        "build_export_depend",
        "test_depend",
    )
    for package in packages:
        rel = package.relative(package.manifest)
        try:
            root = ET.parse(package.manifest).getroot()
        except ET.ParseError as exc:
            report.error("C12", rel, f"unparseable manifest: {exc}")
            continue

        name = root.findtext("name", "").strip()
        if name != package.name:
            report.error(
                "C12", rel, f"<name>{name}</name> does not match the directory"
            )

        for field in ("description", "license", "maintainer", "version"):
            text = (root.findtext(field) or "").strip()
            if not text:
                report.error("C12", rel, f"<{field}> is empty")
            elif "TODO" in text:
                report.error("C12", rel, f"<{field}> still says TODO")

        export = root.find("export")
        package.build_type = (
            (export.findtext("build_type") or "").strip() if export is not None else ""
        )
        if package.build_type not in {"ament_python", "ament_cmake"}:
            report.error(
                "C12", rel, f"unsupported <build_type>{package.build_type}</build_type>"
            )

        has_setup = os.path.isfile(package.setup_py)
        has_cmake = os.path.isfile(package.cmakelists)
        if package.build_type == "ament_python" and not has_setup:
            report.error("C12", rel, "ament_python package has no setup.py")
        if package.build_type == "ament_cmake" and not has_cmake:
            report.error("C12", rel, "ament_cmake package has no CMakeLists.txt")
        if package.build_type == "ament_python" and has_cmake:
            report.error("C12", rel, "ament_python package also has a CMakeLists.txt")

        for tag in dep_tags:
            for element in root.findall(tag):
                if element.text:
                    package.declared_deps.add(element.text.strip())

        if package.build_type == "ament_python":
            resource = os.path.join(package.path, "resource", package.name)
            if not os.path.isfile(resource):
                report.error(
                    "C12",
                    rel,
                    f"missing ament index marker resource/{package.name}",
                )

        report.ok("C12", rel)


# ------------------------------------------------------------ setup.py (C08)


def safe_parse(path: str) -> Optional[ast.Module]:
    """Parse a Python file, returning ``None`` if it does not compile.

    C01 already reports the syntax error with its line number. Every later
    check has to survive it, or one broken file takes the whole run down and
    hides the other problems - which is the opposite of what a checker is for.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            return ast.parse(handle.read(), path)
    except (SyntaxError, UnicodeDecodeError, OSError):
        return None


def _literal(node: ast.AST, names: Optional[Dict[str, str]] = None):
    """``ast.literal_eval`` that also folds ``'share/' + package_name + '/launch'``.

    setup.py conventionally builds install destinations by concatenating the
    ``package_name`` variable. Refusing to evaluate those would make every
    data_files entry invisible to the checker.
    """
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError):
        pass
    if names is not None:
        if isinstance(node, ast.Name):
            return names.get(node.id)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = _literal(node.left, names)
            right = _literal(node.right, names)
            if isinstance(left, str) and isinstance(right, str):
                return left + right
    return None


def parse_setup_py(report: Report, package: Package) -> None:
    """Extract console_scripts and data_files without executing setup.py."""
    rel = package.relative(package.setup_py)
    tree = safe_parse(package.setup_py)
    if tree is None:
        return  # C01 has already reported the syntax error

    call = None
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "setup"
        ):
            call = node
            break
    if call is None:
        report.error("C08", rel, "no setup() call found")
        return

    # Module-level string assignments, so that destinations written as
    # 'share/' + package_name + '/launch' can be resolved.
    names: Dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            value = _literal(node.value)
            if isinstance(target, ast.Name) and isinstance(value, str):
                names[target.id] = value

    for keyword in call.keywords:
        if keyword.arg == "entry_points":
            entry_points = _literal(keyword.value) or {}
            for script in entry_points.get("console_scripts", []):
                name, _, target = str(script).partition("=")
                package.executables[name.strip()] = target.strip()
        elif keyword.arg == "data_files":
            if not isinstance(keyword.value, ast.List):
                continue
            for element in keyword.value.elts:
                if not isinstance(element, ast.Tuple) or len(element.elts) != 2:
                    continue
                destination = _literal(element.elts[0], names)
                source = element.elts[1]
                if isinstance(destination, str):
                    package.installed_dirs.add(destination.rstrip("/").split("/")[-1])
                if (
                    isinstance(source, ast.Call)
                    and isinstance(source.func, ast.Name)
                    and source.func.id == "glob"
                    and source.args
                ):
                    pattern = _literal(source.args[0])
                    if isinstance(pattern, str):
                        package.installed_globs.add(pattern)

    for name, target in package.executables.items():
        module_path, _, function = target.partition(":")
        relative = os.path.join(*module_path.split(".")) + ".py"
        module_file = os.path.join(package.path, relative)
        if not os.path.isfile(module_file):
            report.error("C08", rel, f"'{name}' points at missing module {relative}")
            continue
        module = safe_parse(module_file)
        if module is None:
            continue  # C01 has already reported the syntax error
        functions = {
            node.name
            for node in module.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        if function not in functions:
            report.error(
                "C08", rel, f"'{name}' points at {relative}:{function}(), not defined"
            )
        else:
            report.ok("C08", f"{package.name}:{name}")


def parse_cmakelists(package: Package) -> None:
    """Record which directories an ament_cmake package installs into share/."""
    with open(package.cmakelists, encoding="utf-8") as handle:
        text = handle.read()
    for match in re.finditer(
        r"install\s*\(\s*DIRECTORY\s+([^)]*?)DESTINATION", text, re.IGNORECASE | re.S
    ):
        for name in match.group(1).split():
            package.installed_dirs.add(name.strip().rstrip("/"))


# ------------------------------------------------------- shipped dirs (C09)


SHIPPED_DIRECTORIES = ("launch", "config", "meshes", "urdf", "rviz")


def check_installed_directories(report: Report, package: Package) -> None:
    where = package.name
    for name in SHIPPED_DIRECTORIES:
        directory = os.path.join(package.path, name)
        if not os.path.isdir(directory):
            continue
        contents = [f for f in os.listdir(directory) if not f.startswith(".")]
        if not contents:
            continue
        if name not in package.installed_dirs:
            report.error(
                "C09",
                where,
                f"{name}/ has {len(contents)} file(s) but is never installed "
                f"into share/{package.name} - $(find-pkg-share {package.name})"
                f"/{name} will not exist",
            )
            continue
        if package.is_python:
            missed = [
                f
                for f in contents
                if not any(
                    _glob_matches(pattern, name, f)
                    for pattern in package.installed_globs
                )
            ]
            if missed:
                report.error(
                    "C09",
                    where,
                    f"{name}/ is installed by glob, but {sorted(missed)} match "
                    f"none of {sorted(package.installed_globs)}",
                )
                continue
        report.ok("C09", f"{package.name}/{name}")


def _glob_matches(pattern: str, directory: str, filename: str) -> bool:
    import fnmatch

    return fnmatch.fnmatch(os.path.join(directory, filename), pattern)


# ------------------------------------------------------------ launch (C03-C07, C10)


class LaunchFile:
    def __init__(self, path: str, package: Package) -> None:
        self.path = path
        self.package = package
        self.rel = os.path.relpath(path, WORKSPACE)
        with open(path, encoding="utf-8") as handle:
            raw = handle.read()
        # Comments explain the fixes and quote the old ROS 1 syntax verbatim.
        # Scanning them would report the documentation as the defect.
        self.text = COMMENT_PATTERN.sub("", raw)
        self.root = ET.parse(path).getroot()

        # An <arg> inside an <include> passes a value in; only <arg> elsewhere
        # declares one. Without this distinction every value passed to an
        # include looks like an unused declaration.
        parents = {
            child: parent for parent in self.root.iter() for child in parent
        }
        self.declared: Set[str] = {
            element.get("name", "")
            for element in self.root.iter("arg")
            if parents.get(element) is None or parents[element].tag != "include"
        } | {element.get("name", "") for element in self.root.iter("let")}


def collect_launch_files(packages: List[Package]) -> Dict[str, LaunchFile]:
    """Map ``package/filename`` to the parsed launch file."""
    launch_files = {}
    for package in packages:
        directory = os.path.join(package.path, "launch")
        if not os.path.isdir(directory):
            continue
        for name in sorted(os.listdir(directory)):
            if name.endswith(".xml"):
                path = os.path.join(directory, name)
                launch_files[f"{package.name}/{name}"] = LaunchFile(path, package)
    return launch_files


def check_launch_files(
    report: Report,
    launch_files: Dict[str, LaunchFile],
    packages_by_name: Dict[str, Package],
) -> None:
    for key, launch in launch_files.items():
        # C03 - ROS 1 substitution syntax is a parse error in ROS 2.
        for match in ROS1_ARG_PATTERN.finditer(launch.text):
            report.error(
                "C03",
                launch.rel,
                f"ROS 1 substitution '{match.group(0)}' - ROS 2 uses $(var ...)",
            )

        # C04 - every $(var X) must be declared in this file.
        used = set(VAR_PATTERN.findall(launch.text))
        for name in sorted(used - launch.declared):
            report.error("C04", launch.rel, f"$(var {name}) is never declared")
        unused = launch.declared - used
        for name in sorted(unused):
            report.warn("C04", launch.rel, f"<arg name=\"{name}\"> is declared but never used")
        if not (used - launch.declared):
            report.ok("C04", launch.rel)

        # C05/C06 - includes.
        for include in launch.root.iter("include"):
            target = include.get("file", "")
            match = FIND_PKG_PATTERN.search(target)
            if match is None:
                report.error(
                    "C05",
                    launch.rel,
                    f"include file='{target}' is not a $(find-pkg-share ...) path",
                )
                continue
            package_name, sub_path = match.group(1), match.group(2)
            if package_name in packages_by_name:
                package = packages_by_name[package_name]
                absolute = os.path.join(package.path, sub_path.lstrip("/"))
                if not os.path.isfile(absolute):
                    report.error(
                        "C05",
                        launch.rel,
                        f"includes {package_name}{sub_path}, which does not exist",
                    )
                    continue
                top = sub_path.lstrip("/").split("/")[0]
                if top not in package.installed_dirs:
                    report.error(
                        "C05",
                        launch.rel,
                        f"includes {package_name}{sub_path}, but {package_name} "
                        f"does not install {top}/ into share/",
                    )
                    continue
                included_key = f"{package_name}/{os.path.basename(sub_path)}"
                included = launch_files.get(included_key)
                if included is not None:
                    for argument in include.findall("arg"):
                        name = argument.get("name", "")
                        if name not in included.declared:
                            report.error(
                                "C06",
                                launch.rel,
                                f"passes '{name}' to {included_key}, which does "
                                f"not declare it",
                            )
                report.ok("C05", f"{launch.rel} -> {package_name}{sub_path}")
            elif package_name in KNOWN_EXTERNAL_PACKAGES:
                # The file cannot be verified inside an apt package, but the
                # specific mistake F08 made can: asking a third-party package
                # for a launch file that lives in this workspace. That one
                # resolves to a path which simply does not exist.
                basename = os.path.basename(sub_path)
                stem = basename.split(".")[0]
                owner = next(
                    (
                        key
                        for key in launch_files
                        if os.path.basename(key).split(".")[0] == stem
                    ),
                    None,
                )
                if owner is not None:
                    report.error(
                        "C05",
                        launch.rel,
                        f"includes '{basename}' from {package_name}, but that "
                        f"file belongs to this workspace as '{owner}'. The "
                        f"binary {package_name} ships no such file.",
                    )
                else:
                    report.ok("C05", f"{launch.rel} -> {package_name} (external)")
            else:
                report.error(
                    "C05", launch.rel, f"includes unknown package '{package_name}'"
                )

        # C07/C10 - nodes.
        for node in launch.root.iter("node"):
            package_name = node.get("pkg", "")
            executable = node.get("exec", "")
            if package_name in packages_by_name:
                package = packages_by_name[package_name]
                if package.executables and executable not in package.executables:
                    report.error(
                        "C07",
                        launch.rel,
                        f"'{package_name} {executable}' is not an entry point of "
                        f"{package_name} (has: {sorted(package.executables)})",
                    )
                    continue
                check_node_parameters(report, launch, node, package, executable)
                report.ok("C07", f"{launch.rel} -> {package_name} {executable}")
            elif package_name in KNOWN_EXTERNAL_PACKAGES:
                known = EXTERNAL_EXECUTABLES.get(package_name)
                if known and executable not in known:
                    report.warn(
                        "C07",
                        launch.rel,
                        f"'{package_name} {executable}' is not a known executable "
                        f"of {package_name} (known: {sorted(known)})",
                    )
                else:
                    report.ok("C07", f"{launch.rel} -> {package_name} {executable}")
            else:
                report.error(
                    "C07", launch.rel, f"node from unknown package '{package_name}'"
                )


def declared_parameters(module_file: str) -> Set[str]:
    """Names passed to ``declare_parameter`` anywhere in a module."""
    tree = safe_parse(module_file)
    if tree is None:
        return set()
    names = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "declare_parameter"
            and node.args
        ):
            value = _literal(node.args[0])
            if isinstance(value, str):
                names.add(value)
    return names


def check_node_parameters(
    report: Report,
    launch: LaunchFile,
    node: ET.Element,
    package: Package,
    executable: str,
) -> None:
    target = package.executables.get(executable)
    if not target:
        return
    module_path = target.partition(":")[0]
    module_file = os.path.join(package.path, *module_path.split(".")) + ".py"
    if not os.path.isfile(module_file):
        return
    declared = declared_parameters(module_file)
    if not declared:
        return
    for parameter in node.findall("param"):
        name = parameter.get("name", "")
        if name and name not in declared:
            report.error(
                "C10",
                launch.rel,
                f"sets <param name=\"{name}\"> on '{executable}', which never "
                f"calls declare_parameter('{name}') - the node will reject it "
                f"unless it allows undeclared parameters",
            )


# ------------------------------------------------------- interfaces (C11)


def parse_interface_fields(path: str) -> List[Set[str]]:
    """Field names per section of a .msg (one section) or .action (three)."""
    sections: List[Set[str]] = [set()]
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            if set(line) == {"-"} and len(line) >= 3:
                sections.append(set())
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            # "uint8 CONSTANT = 3" declares a constant, not a field.
            if "=" in line and parts[1].isupper():
                continue
            sections[-1].add(parts[1])
    return sections


def check_interface_usage(
    report: Report, packages_by_name: Dict[str, Package]
) -> None:
    interface_package = packages_by_name.get("welding_robot_msgs")
    if interface_package is None:
        report.error("C11", "src", "welding_robot_msgs is missing")
        return

    action = os.path.join(interface_package.path, "action", "WeldingPath.action")
    message = os.path.join(interface_package.path, "msg", "TrajectoryType.msg")
    for path in (action, message):
        if not os.path.isfile(path):
            report.error("C11", os.path.relpath(path, WORKSPACE), "missing")
            return

    goal_fields, result_fields, feedback_fields = parse_interface_fields(action)
    message_lines = open(message, encoding="utf-8").read()
    constants = set(re.findall(r"^\s*\w+\s+([A-Z_0-9]+)\s*=", message_lines, re.M))
    trajectory_fields = parse_interface_fields(message)[0]

    by_variable = {
        "goal": goal_fields,
        "result": result_fields,
        "feedback": feedback_fields,
    }

    for path in walk(SRC, ".py"):
        rel = os.path.relpath(path, WORKSPACE)
        with open(path, encoding="utf-8") as handle:
            source = handle.read()
        if "welding_robot_msgs" not in source:
            continue
        tree = safe_parse(path)
        if tree is None:
            continue
        problems = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Attribute):
                continue
            if not isinstance(node.value, ast.Name):
                continue
            base = node.value.id
            if base in by_variable and node.attr not in by_variable[base]:
                # Ignore the methods rclpy adds to every message object.
                if node.attr.startswith("_") or node.attr in {
                    "get_fields_and_field_types",
                    "request",
                }:
                    continue
                problems.append(
                    f"{base}.{node.attr} is not a field of WeldingPath "
                    f"({sorted(by_variable[base])})"
                )
            if base == "TrajectoryType" and node.attr not in (
                constants | trajectory_fields
            ):
                problems.append(
                    f"TrajectoryType.{node.attr} does not exist "
                    f"(constants: {sorted(constants)}, fields: "
                    f"{sorted(trajectory_fields)})"
                )
        for problem in sorted(set(problems)):
            report.error("C11", rel, problem)
        if not problems:
            report.ok("C11", rel)


# ------------------------------------------------------------ imports (C13)


def check_declared_dependencies(
    report: Report, packages: List[Package], packages_by_name: Dict[str, Package]
) -> None:
    for package in packages:
        module_root = os.path.join(package.path, package.name)
        if not os.path.isdir(module_root):
            continue
        needed: Dict[str, Set[str]] = {}
        for path in walk(module_root, ".py"):
            tree = safe_parse(path)
            if tree is None:
                continue
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    names = [node.module or ""]
                for name in names:
                    top = name.split(".")[0]
                    required = ROS_MODULE_TO_PACKAGE.get(top)
                    if required is None and top in packages_by_name:
                        required = top
                    if required and required != package.name:
                        needed.setdefault(required, set()).add(
                            os.path.relpath(path, WORKSPACE)
                        )
        for dependency, users in sorted(needed.items()):
            if dependency not in package.declared_deps:
                report.error(
                    "C13",
                    f"{package.name}/package.xml",
                    f"imports {dependency} in {sorted(users)[0]} but never "
                    f"declares <depend>{dependency}</depend>",
                )
            else:
                report.ok("C13", f"{package.name} -> {dependency}")


# ------------------------------------------------------- calibration (C14)


def check_camera_calibration(
    report: Report, launch_files: Dict[str, LaunchFile]
) -> None:
    launch = launch_files.get("camera_bringup/webcam.launch.xml")
    if launch is None:
        report.error("C14", "camera_bringup", "webcam.launch.xml is missing")
        return

    calibration = os.path.join(
        SRC, "camera_bringup", "config", "cam_calibration.yaml"
    )
    if not os.path.isfile(calibration):
        report.error("C14", "camera_bringup/config", "cam_calibration.yaml is missing")
        return

    values = {}
    with open(calibration, encoding="utf-8") as handle:
        for line in handle:
            match = re.match(r"^(image_width|image_height|camera_name):\s*(\S+)", line)
            if match:
                values[match.group(1)] = match.group(2).strip().strip("\"'")

    defaults = {
        element.get("name"): element.get("default")
        for element in launch.root.iter("arg")
    }
    pairs = (
        ("camera_name", "camera_name"),
        ("image_width", "image_width"),
        ("image_height", "image_height"),
    )
    clean = True
    for launch_arg, yaml_key in pairs:
        if yaml_key not in values or launch_arg not in defaults:
            continue
        if str(defaults[launch_arg]) != str(values[yaml_key]):
            clean = False
            report.error(
                "C14",
                launch.rel,
                f"{launch_arg} defaults to '{defaults[launch_arg]}' but "
                f"cam_calibration.yaml says '{values[yaml_key]}'. usb_cam then "
                f"refuses the calibration and publishes default intrinsics - "
                f"the terminal warning the project brief explicitly forbids, "
                f"and every AprilTag pose is silently wrong.",
            )
    if clean:
        report.ok("C14", launch.rel)


# ---------------------------------------------------- stale artefacts (C15)


def check_stale_artifacts(report: Report) -> None:
    """Reject a stale install/ - it silently shadows the sources.

    ``install/`` holds the *generated* copy of ``welding_robot_msgs``. Source
    it after the ``.action`` has changed and Python imports the old message
    definition: the fields the nodes read do not exist, and every goal dies
    with ``AttributeError`` in a way that looks nothing like a build problem.
    """
    interface = os.path.join(
        WORKSPACE,
        "install",
        "welding_robot_msgs",
        "share",
        "welding_robot_msgs",
        "action",
        "WeldingPath.action",
    )
    source = os.path.join(
        SRC, "welding_robot_msgs", "action", "WeldingPath.action"
    )
    if not os.path.isfile(interface):
        report.ok("C15", "install/")
        return

    installed_fields = parse_interface_fields(interface)
    source_fields = parse_interface_fields(source)
    if installed_fields != source_fields:
        report.error(
            "C15",
            "install/welding_robot_msgs",
            "the installed WeldingPath definition does not match src/. Every "
            "goal will fail with AttributeError. Run: rm -rf build install log "
            "&& colcon build --symlink-install",
        )
    else:
        report.ok("C15", "install/")


# ------------------------------------------------------------------- main


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="print every check that passes"
    )
    arguments = parser.parse_args()

    if not os.path.isdir(SRC):
        print(f"No src/ directory under {WORKSPACE}", file=sys.stderr)
        return 2

    report = Report(verbose=arguments.verbose)
    packages = discover_packages()
    packages_by_name = {package.name: package for package in packages}
    print(f"Checking {len(packages)} package(s) in {SRC}\n")

    check_python_compiles(report)
    check_xml_wellformed(report)
    parse_manifests(report, packages)

    for package in packages:
        if os.path.isfile(package.setup_py):
            parse_setup_py(report, package)
        if os.path.isfile(package.cmakelists):
            parse_cmakelists(package)
    for package in packages:
        check_installed_directories(report, package)

    launch_files = collect_launch_files(packages)
    check_launch_files(report, launch_files, packages_by_name)
    check_interface_usage(report, packages_by_name)
    check_declared_dependencies(report, packages, packages_by_name)
    check_camera_calibration(report, launch_files)
    check_stale_artifacts(report)

    for warning in report.warnings:
        print(f"WARN  {warning}")
    if report.warnings:
        print()
    for error in report.errors:
        print(f"FAIL  {error}")

    print(
        f"\n{report.passed} check(s) passed, "
        f"{len(report.warnings)} warning(s), {len(report.errors)} failure(s)"
    )
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
