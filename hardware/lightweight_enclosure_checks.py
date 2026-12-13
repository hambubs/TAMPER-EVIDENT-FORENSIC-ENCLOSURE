"""Acceptance checks for the lightweight enclosure; stdlib only.

Authority and uncertainty are recorded in LIGHTWEIGHT_ENCLOSURE_SPEC.md.
"""
from collections import Counter
from pathlib import Path
import json
import math
import re

ROOT = Path(__file__).parent
SCAD = ROOT / "custody_vault_light.scad"
OUT = ROOT / "light_stl"
MAX_SOLID_MM3 = 80_000.0
PLA_DENSITY_G_CM3 = 1.24  # Orca G-code dump, plate_1.gcode:6856; material/profile specific.
PARTS = ("base", "outer_lid", "service_deck", "service_cover", "evidence_tray", "twist_latch")


def numeric(name):
    text = SCAD.read_text(encoding="utf-8")
    matches = re.findall(rf"^{re.escape(name)}\s*=\s*([0-9.]+)\s*;", text, re.M)
    assert len(matches) == 1, f"Parameter must have exactly one definition: {name}"
    return float(matches[0])


def mesh_stats(path):
    assert path.read_bytes().startswith(b"solid"), f"ASCII OpenSCAD STL required: {path.name}"
    vertices = []
    for line in path.read_text(encoding="ascii").splitlines():
        if line.lstrip().startswith("vertex "):
            vertices.append(tuple(map(float, line.split()[1:4])))
    assert len(vertices) % 3 == 0, f"Incomplete STL triangles: {path.name}"
    volume = 0.0
    degenerate = 0
    edges = Counter()
    for i in range(0, len(vertices), 3):
        a, b, c = vertices[i:i + 3]
        ab = tuple(b[j] - a[j] for j in range(3))
        ac = tuple(c[j] - a[j] for j in range(3))
        cross = (ab[1] * ac[2] - ab[2] * ac[1],
                 ab[2] * ac[0] - ab[0] * ac[2],
                 ab[0] * ac[1] - ab[1] * ac[0])
        area2 = math.sqrt(sum(value * value for value in cross))
        if area2 < 1e-12:
            degenerate += 1
        bc = (b[1] * c[2] - b[2] * c[1],
              b[2] * c[0] - b[0] * c[2],
              b[0] * c[1] - b[1] * c[0])
        volume += sum(a[j] * bc[j] for j in range(3)) / 6.0
        points = (a, b, c)
        for first, second in ((0, 1), (1, 2), (2, 0)):
            p = tuple(round(value, 6) for value in points[first])
            q = tuple(round(value, 6) for value in points[second])
            edges[tuple(sorted((p, q)))] += 1
    nonmanifold = sum(count != 2 for count in edges.values())
    if vertices:
        spans = tuple(max(v[axis] for v in vertices) - min(v[axis] for v in vertices)
                      for axis in range(3))
    else:
        spans = (0.0, 0.0, 0.0)
    return volume, len(vertices) // 3, degenerate, nonmanifold, spans


def main():
    text = SCAD.read_text(encoding="utf-8")
    assert "snap_finger" not in text and "snap_hook" not in text, "Fragile snap geometry remains"
    assert numeric("latch_count") == 2, "Exactly two retained twist latches are required"
    assert numeric("extrusion_w") == 0.6 and numeric("layer_h") == 0.28
    for statement in (
        "wall = extrusion_w;", "rib = 3 * extrusion_w;",
        "lid_top_t = 2 * layer_h;", "service_cover_t = 2 * layer_h;",
        "deck_t = 4 * layer_h;", "tray_t = 3 * layer_h;",
    ):
        assert statement in text, f"Extrusion/layer-derived formula missing: {statement}"
    assert "module magnet_cup" in text, "Thin-skin magnet cup is missing"
    assert "bayonet_pin_length" in text and "bayonet_chamber_d" in text, "Positive bayonet retention is missing"
    assert "module twist_latch_print" in text, "Unsupported latch print orientation remains"
    assert "module reed_bosses" in text, "Local reed reinforcement is missing"
    assert "switch_a_x" in text and "switch_b_x" in text, "Two evidence-switch pockets are required"
    assert numeric("printable_x") == 205 and numeric("printable_y") == 220

    preset = ROOT / "orca_lightweight" / "filament.json"
    if preset.exists():
        preset_data = json.loads(preset.read_text(encoding="utf-8"))
        density = preset_data.get("filament_density", PLA_DENSITY_G_CM3)
        density = density[0] if isinstance(density, list) else density
        assert math.isclose(float(density), PLA_DENSITY_G_CM3), "Density mismatch with Orca preset"

    total = 0.0
    for part in PARTS:
        path = OUT / f"{part}.stl"
        assert path.exists(), f"Missing export: {path.name}"
        assert path.stat().st_mtime >= SCAD.stat().st_mtime, f"Stale export: {path.name}"
        volume, triangles, degenerate, nonmanifold, spans = mesh_stats(path)
        assert math.isfinite(volume) and volume > 0, f"Bad solid volume: {path.name}"
        assert triangles > 0 and degenerate == 0 and nonmanifold == 0, f"Mesh integrity failure: {path.name}"
        assert spans[0] <= numeric("printable_x") and spans[1] <= numeric("printable_y"), f"Bed overflow: {path.name}"
        copies = 2 if part == "twist_latch" else 1
        total += copies * volume
        print(f"{part:16s} copies={copies} solid_volume_mm3={volume:.2f} "
              f"degenerate={degenerate} nonmanifold={nonmanifold}")
    empty_collisions = (
        "collision_lid_base", "collision_cover_lid", "collision_swivel_lid",
        "collision_latch_base", "collision_tray_base", "collision_deck_base",
        "collision_cover_base",
    )
    for collision in empty_collisions:
        path = OUT / f"{collision}.stl"
        assert path.exists(), f"Missing collision export: {path.name}"
        assert path.stat().st_mtime >= SCAD.stat().st_mtime, f"Stale export: {path.name}"
        volume, triangles, _, _, _ = mesh_stats(path)
        assert triangles == 0 and abs(volume) < 1e-12, f"Solid assembled intersection: {collision}"

    # Retention is a positive test, not another non-intersection test.
    retention = OUT / "retention_lid_lift.stl"
    assert retention.exists() and retention.stat().st_mtime >= SCAD.stat().st_mtime
    lift_volume, lift_triangles, lift_degenerate, lift_nonmanifold, _ = mesh_stats(retention)
    assert lift_triangles > 0 and lift_volume > 0, "Locked handles do not obstruct lid lift-off"
    assert lift_degenerate == 0 and lift_nonmanifold == 0, "Invalid retention-test mesh"
    print(f"RETENTION_LID_1MM_LIFT=BLOCKED contact_volume_mm3={lift_volume:.2f}")

    # Coupons are test parts, excluded from the enclosure mass total.
    for coupon in ("fit_coupon", "shrink_coupon"):
        path = OUT / f"{coupon}.stl"
        assert path.exists() and path.stat().st_mtime >= SCAD.stat().st_mtime, f"Stale coupon: {coupon}"
        volume, triangles, degenerate, nonmanifold, spans = mesh_stats(path)
        assert triangles > 0 and degenerate == 0 and nonmanifold == 0, f"Coupon mesh failure: {coupon}"
        assert spans[0] <= numeric("printable_x") and spans[1] <= numeric("printable_y"), (
            f"Coupon bed overflow: {coupon}"
        )
        print(f"COUPON {coupon:16s} solid_volume_mm3={volume:.2f} degenerate=0 nonmanifold=0")

    mass_bound = total / 1000.0 * PLA_DENSITY_G_CM3
    print(f"EMPTY_COLLISION_TRIANGLES=0 count={len(empty_collisions)}")
    print(f"TOTAL_SOLID_VOLUME_MM3={total:.2f}")
    print(f"CONSERVATIVE_SOLID_MASS_BOUND_G={mass_bound:.2f}")
    assert total <= MAX_SOLID_MM3, "Solid geometry exceeds the 80,000 mm3 / 99.2 g budget"
    print("ALL LIGHTWEIGHT ENCLOSURE ACCEPTANCE CHECKS PASSED")


if __name__ == "__main__":
    main()
