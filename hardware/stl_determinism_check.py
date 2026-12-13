"""Check whether OpenSCAD STL bytes are reproducible for identical geometry.

If two exports differ only in facet order, the SHA-256 in a manifest identifies a
distributed file but is not a geometry-identity check. Volume and topology are.
"""
from pathlib import Path
import hashlib
import subprocess
import tempfile

import lightweight_enclosure_checks as checks

ROOT = Path(__file__).parent
SCAD = ROOT / "custody_vault_light.scad"
OPENSCAD = Path(r"C:\Program Files\OpenSCAD\openscad.com")


def export(target, part):
    subprocess.run(
        [str(OPENSCAD), "-o", str(target), "-D", f'part="{part}"', str(SCAD)],
        check=True, capture_output=True, timeout=120,
    )
    return target.read_bytes()


def vertices(data):
    points = []
    for line in data.decode("ascii").splitlines():
        if line.lstrip().startswith("vertex "):
            points.append(tuple(map(float, line.split()[1:4])))
    return points


def main():
    with tempfile.TemporaryDirectory() as tmp:
        a = Path(tmp) / "a.stl"
        b = Path(tmp) / "b.stl"
        first = export(a, "evidence_tray")
        second = export(b, "evidence_tray")
        ha = hashlib.sha256(first).hexdigest()
        hb = hashlib.sha256(second).hexdigest()
        va = checks.mesh_stats(a)
        vb = checks.mesh_stats(b)
        print(f"hash_equal={ha == hb}")
        print(f"vertex_set_equal={sorted(vertices(first)) == sorted(vertices(second))}")
        print(f"volume_a={va[0]:.4f} volume_b={vb[0]:.4f} delta={abs(va[0] - vb[0]):.6f}")
        print(f"triangles_a={va[1]} triangles_b={vb[1]}")
        print(f"hash_a={ha}")
        print(f"hash_b={hb}")


if __name__ == "__main__":
    main()
