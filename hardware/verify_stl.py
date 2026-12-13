"""Validate OpenSCAD ASCII STL geometry without third-party dependencies.

Checks: parseability, finite coordinates, positive bbox, nondegenerate facets,
closed two-manifold edge usage, and positive signed volume. Passing these checks
is necessary, not sufficient, for a successful print.
"""
from __future__ import annotations

import math
import re
import sys
from collections import Counter
from pathlib import Path

VERTEX_RE = re.compile(r"^\s*vertex\s+(\S+)\s+(\S+)\s+(\S+)\s*$")


def key(v):
    # ASCII STL repeats shared vertices; quantization handles insignificant text drift.
    return tuple(round(x, 6) for x in v)


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(v):
    return math.sqrt(dot(v, v))


def check(path: Path) -> bool:
    vertices = []
    with path.open("r", encoding="ascii", errors="strict") as handle:
        for line in handle:
            match = VERTEX_RE.match(line)
            if match:
                vertices.append(tuple(float(x) for x in match.groups()))

    if not vertices or len(vertices) % 3:
        raise ValueError("No facets or incomplete vertex triplets")

    edges = Counter()
    signed_volume = 0.0
    degenerate = 0
    for i in range(0, len(vertices), 3):
        tri = vertices[i:i + 3]
        if not all(math.isfinite(x) for v in tri for x in v):
            raise ValueError("Non-finite coordinate")
        area2 = norm(cross(sub(tri[1], tri[0]), sub(tri[2], tri[0])))
        if area2 < 1e-12:
            degenerate += 1
        signed_volume += dot(tri[0], cross(tri[1], tri[2])) / 6.0
        for a, b in ((0, 1), (1, 2), (2, 0)):
            edge = tuple(sorted((key(tri[a]), key(tri[b]))))
            edges[edge] += 1

    bad_edges = sum(count != 2 for count in edges.values())
    mins = [min(v[axis] for v in vertices) for axis in range(3)]
    maxs = [max(v[axis] for v in vertices) for axis in range(3)]
    spans = [maxs[i] - mins[i] for i in range(3)]
    ok = degenerate == 0 and bad_edges == 0 and signed_volume > 0 and all(s > 0 for s in spans)

    print(f"{path.name}: triangles={len(vertices)//3}, degenerate={degenerate}, "
          f"nonmanifold_edges={bad_edges}, signed_volume_mm3={signed_volume:.2f}")
    print(f"  bbox_mm={tuple(round(x, 3) for x in spans)}, "
          f"min={tuple(round(x, 3) for x in mins)}, max={tuple(round(x, 3) for x in maxs)}")
    print(f"  RESULT: {'PASS' if ok else 'FAIL'}")
    return ok


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "stl"
    results = [check(path) for path in sorted(root.glob("*.stl"))]
    if not results:
        raise SystemExit("No STL files found")
    raise SystemExit(0 if all(results) else 1)
