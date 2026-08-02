"""Load an STL file into a ``shape_msgs/Mesh``.

The original ``robot_environment`` node used ``pyassimp``. That works, but it
is a ctypes binding to a system library: if ``libassimp`` is missing or its
soname changed, ``import pyassimp`` succeeds and ``pyassimp.load()`` fails at
runtime with an opaque error. Since a welding nozzle STL is a trivially simple
format, this module parses STL directly and only falls back to ``pyassimp``
for formats it does not handle. The planning scene then works on a clean
install with no extra apt packages.

Two correctness details the original got wrong, both of which raise
``AssertionError`` deep inside ``rclpy`` rather than here:

* ``MeshTriangle.vertex_indices`` is ``uint32[3]`` - numpy int64 values from a
  mesh library are not accepted, they must be Python ``int``.
* ``Point.x/y/z`` are ``float64`` - numpy ``float32`` values are not accepted,
  they must be Python ``float``.
"""

from __future__ import annotations

import os
import struct
from typing import List, Tuple

from geometry_msgs.msg import Point
from shape_msgs.msg import Mesh, MeshTriangle

Vertex = Tuple[float, float, float]


def _parse_binary_stl(data: bytes) -> List[Vertex]:
    """Return a flat list of triangle corners from a binary STL."""
    (triangle_count,) = struct.unpack("<I", data[80:84])
    expected = 84 + triangle_count * 50
    if len(data) < expected:
        raise ValueError(
            f"Truncated binary STL: header claims {triangle_count} triangles "
            f"({expected} bytes) but the file is {len(data)} bytes"
        )

    corners: List[Vertex] = []
    offset = 84
    for _ in range(triangle_count):
        # 12 floats = normal (3) + three vertices (9), then a uint16 attribute.
        values = struct.unpack("<12fH", data[offset : offset + 50])
        offset += 50
        for k in range(3):
            base = 3 + 3 * k
            corners.append((values[base], values[base + 1], values[base + 2]))
    return corners


def _parse_ascii_stl(text: str) -> List[Vertex]:
    """Return a flat list of triangle corners from an ASCII STL."""
    corners: List[Vertex] = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[0] == "vertex":
            corners.append((float(parts[1]), float(parts[2]), float(parts[3])))
    if len(corners) % 3 != 0:
        raise ValueError(
            f"ASCII STL has {len(corners)} vertices, which is not a multiple of 3"
        )
    return corners


def _load_stl_corners(path: str) -> List[Vertex]:
    """Read an STL, auto-detecting ASCII vs binary."""
    with open(path, "rb") as handle:
        data = handle.read()

    if len(data) < 84:
        raise ValueError(f"{path} is too small to be an STL file")

    # An ASCII STL starts with "solid", but so do some binary files written by
    # careless exporters. The reliable test is whether the binary triangle
    # count matches the file length.
    (triangle_count,) = struct.unpack("<I", data[80:84])
    if len(data) == 84 + triangle_count * 50:
        return _parse_binary_stl(data)

    return _parse_ascii_stl(data.decode("utf-8", errors="replace"))


def _load_with_pyassimp(path: str) -> List[Vertex]:
    """Fallback for non-STL formats (DAE, OBJ, ...) if pyassimp is available."""
    from pyassimp import load  # imported lazily: optional dependency

    with load(path) as scene:
        if not scene.meshes:
            raise ValueError(f"{path} contains no meshes")
        mesh = scene.meshes[0]
        corners: List[Vertex] = []
        for face in mesh.faces:
            if len(face) != 3:
                raise ValueError(f"{path} contains a non-triangular face")
            for index in face:
                vertex = mesh.vertices[int(index)]
                corners.append((float(vertex[0]), float(vertex[1]), float(vertex[2])))
        return corners


def load_mesh(path: str, scale: float = 1.0) -> Mesh:
    """Load ``path`` into a ``shape_msgs/Mesh``, scaling every vertex.

    Args:
        path: absolute path to the mesh file.
        scale: multiplier applied to every coordinate. CAD tools usually export
            STL in millimetres while ROS works in metres, so this is almost
            never 1.0. The project's ``welding_nozzle.stl`` is in centimetres
            (roughly 6.3 x 9.9 x 6.3 units for a ~10 cm nozzle), hence 0.01.

    Returns:
        A ``Mesh`` with de-duplicated vertices and ``uint32`` triangle indices.

    Raises:
        FileNotFoundError: if ``path`` does not exist.
        ValueError: if the file cannot be parsed as a triangle mesh.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Mesh file not found: {path}")

    if path.lower().endswith(".stl"):
        corners = _load_stl_corners(path)
    else:
        corners = _load_with_pyassimp(path)

    if not corners:
        raise ValueError(f"{path} produced no triangles")

    # STL repeats each shared vertex once per face. De-duplicating keeps the
    # collision mesh small, which matters: every planning query collision-checks
    # against it.
    mesh = Mesh()
    index_of: dict = {}
    for start in range(0, len(corners), 3):
        indices = []
        for corner in corners[start : start + 3]:
            key = (
                round(corner[0] * scale, 9),
                round(corner[1] * scale, 9),
                round(corner[2] * scale, 9),
            )
            index = index_of.get(key)
            if index is None:
                index = len(mesh.vertices)
                index_of[key] = index
                mesh.vertices.append(
                    Point(x=float(key[0]), y=float(key[1]), z=float(key[2]))
                )
            indices.append(int(index))
        mesh.triangles.append(MeshTriangle(vertex_indices=indices))

    return mesh
