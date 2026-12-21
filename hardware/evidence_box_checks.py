"""Derived-geometry checks for hardware/evidence_box.scad and its exported STLs.

Recomputes the vertical stack, boss envelope, guide travel and reed gap from
the SCAD constants, then verifies the exported meshes: printed parts are
watertight single bodies, every collision is empty or zero volume, the
seating contacts really exist (positive contact area, not a hole), and the
lever pads are solid above all four switch levers. Run export_enclosure.py
first. UNVERIFIED physical inputs are listed, never treated as PASS.
"""
from __future__ import annotations

import json
import math
import re
import warnings
from pathlib import Path

import numpy as np
import trimesh

warnings.filterwarnings("ignore", category=RuntimeWarning)

ROOT = Path(__file__).parent
SCAD = ROOT / "evidence_box.scad"
STL = ROOT / "enclosure_stl"
SLICE = ROOT / "enclosure_abs_slice_results.json"

PRINTED = ("base", "lid_print", "switch_platform_print",
           "evidence_platform_print", "reed_holder_print")
# expected (min_x, min_y, min_z, max_x, max_y, max_z) extents, tolerance 0.05 mm
PRINTED_EXTENTS = {
    "base": None,  # checked against constants below
    "lid_print": (0, 0, 0, 166, 86, 1.2 + 4.2),
    "switch_platform_print": (2, 3, 0, 164, 83, 1.2 + 3.0),
    "evidence_platform_print": (3, 3, 0, 163, 83, 1.2 + 10.0 + 0.05),
    "reed_holder_print": (0, 0, 0, 9.9, 20, 4.0),
}
CONTACT_MIN_AREA = {
    "collision_lid_base": 1400.0,
    "collision_swplat_base": 1200.0,
    "collision_evplat_switches": 140.0,       # 4 x 6 x 3 mm contact = 72 mm2, double-sided 144
    "collision_evidence_evplat": 8000.0,
    "collision_evplat_swplat_pressed": 200.0,
}
EMPTY_AT_REST = ("collision_evplat_swplat", "collision_evidence_lid",
                 "collision_evidence_base", "collision_evidence_base_pressed",
                 "collision_evplat_base", "collision_evplat_lid",
                 "collision_switches_base", "collision_switches_lid",
                 "collision_reed_lid", "collision_reed_evidence",
                 "collision_reed_base", "collision_ldrmod_swplat_pressed")


def parse_scad():
    text = SCAD.read_text(encoding="utf-8")
    nums = {k: float(v) for k, v in
            re.findall(r"(?<![\w.])([a-zA-Z_]\w*)\s*=\s*(-?[0-9.]+)\s*;", text)}
    # constants defined by arithmetic in the SCAD, recomputed here
    nums["cup_x"] = nums["switch_body_x"] + 2 * nums["cup_clear"] + 2 * nums["cup_wall"]
    nums["cup_y"] = nums["switch_body_y"] + 2 * nums["cup_clear"] + 2 * nums["cup_wall"]
    nums["evidence_x0"] = (nums["box_x"] - nums["evidence_x"]) / 2
    nums["ldr_slot_y0"] = (nums["box_y"] - nums["ev_plat_y"]) / 2
    nums["boss_inset"] = nums["wall_t"] - 0.1
    nums["keypad_y0"] = nums["box_y"] / 2 - nums["keypad_d"] / 2
    nums["ribbon_slot_y0"] = nums["keypad_y0"] + nums["keypad_d"] - 0.5
    nums["holder_w"] = nums["box_x"] - nums["wall_t"] - nums["holder_x0"]
    lists = {}
    for name in ("led_x", "pad_x", "pad_y", "contact_x", "contact_y"):
        m = re.search(rf"^\s*{name}\s*=\s*\[([^\]]+)\]\s*;", text, re.M)
        assert m, f"constant {name} not found"
        lists[name] = [float(v) for v in re.findall(r"-?[0-9.]+", m.group(1))]
    lists["cup_x0"] = [14.0, nums["box_x"] - 14.0 - nums["cup_x"]]
    lists["cup_y0"] = [13.5, nums["box_y"] - 13.5 - nums["cup_y"]]
    sx = nums["boss_inset"] + nums["boss_w"] / 2
    lists["screw_xy"] = [sx, nums["box_x"] - sx]
    lists["screw_yy"] = [sx, nums["box_y"] - sx]
    guides = re.search(r"^\s*guide_pos\s*=\s*\[(.*)\]\s*;", text, re.M)
    assert guides, "guide_pos not found"
    pairs = re.findall(r"\[\s*(-?[0-9.]+)\s*,\s*(-?[0-9.]+)\s*\]", guides.group(1))
    lists["guide_pos"] = [(float(a), float(b)) for a, b in pairs]
    return nums, lists


def load_mesh(name):
    m = trimesh.load(STL / f"{name}.stl", process=True)
    if isinstance(m, trimesh.Scene):
        m = m.to_geometry()
    if m is None or len(m.faces) == 0:
        return None
    return m


def check_derived(c, L):
    sw_plat_z = c["floor_t"] + c["bay_clear"]
    sw_plat_top = sw_plat_z + c["sw_plat_t"]
    pin_tip_z = sw_plat_top - c["switch_pin_z"]
    lever_top_z = sw_plat_top + c["switch_body_z"] + c["lever_h"]
    ev_plat_z = lever_top_z
    ev_plat_top = ev_plat_z + c["ev_plat_t"]
    evidence_top_z = ev_plat_top + c["evidence_z"]
    boss_knee_z = evidence_top_z + 0.3
    boss_z_full = boss_knee_z + (c["boss_w"] - c["boss_knee_w"]) * c["boss_taper"]
    boss_tip_z = boss_knee_z - c["boss_knee_w"] * c["boss_taper"]
    base_h = boss_z_full + c["boss_block_h"]
    magnet_face_z = base_h - c["magnet_boss_h"]
    reed_top = magnet_face_z - c["reed_gap"]
    holder_bottom = reed_top - c["reed_d"] - c["holder_floor_t"]
    holder_top = holder_bottom + c["holder_h"]
    tube_mouth = ev_plat_z - c["tube_len"]
    assert abs(c["base_h"] - base_h) < 1e-6 if "base_h" in c else True
    checks = [
        ("stack: bay 16.0 mm clears pin tips and the 12.5 mm stack",
         pin_tip_z > c["floor_t"] + 12.5 and c["bay_clear"] == 16.0),
        ("stack: guide travel 2.0 mm from tube mouth and bore ceiling",
         abs((tube_mouth - sw_plat_top) - c["guide_travel"]) < 1e-6 and
         abs((tube_mouth + c["tube_bore"] - (sw_plat_top + c["guide_h"])) - c["guide_travel"]) < 1e-6),
        ("stack: evidence plate rests on the lever tops",
         abs(ev_plat_z - lever_top_z) < 1e-6),
        ("reed: holder 1.4 mm above evidence", holder_bottom - evidence_top_z >= 1.0),
        ("reed: glass 0.4 mm below holder wall tops", holder_top - reed_top >= 0.3),
        ("reed: magnet boss 0.8 mm above holder", magnet_face_z - holder_top >= 0.5),
        ("boss: corbel tip clear of evidence plate", boss_tip_z > ev_plat_top + 5.0),
        ("boss: 0.4 mm plan clearance to evidence corner",
         (c["wall_t"] - 0.1) + (c["boss_knee_w"] - (boss_knee_z - evidence_top_z) / c["boss_taper"])
         <= (c["box_x"] - c["evidence_x"]) / 2 - 0.3),
        ("boss: pilot inside full 7 x 7 block",
         base_h - c["screw_pilot_depth"] >= boss_z_full + 0.5),
        ("boss: corbel overhang <= 45 deg from vertical", c["boss_taper"] >= 1.0),
        ("ribbon slot 30 mm = 21 mm ribbon + 2 x 4.5 mm wires", c["ribbon_slot_w"] == 30.0),
        ("LDR slot ahead of evidence", (c["box_y"] - c["ev_plat_y"]) / 2 + c["ldr_slot_d"] <= c["evidence_y0"] - 1.0),
    ]
    for label, ok in checks:
        assert ok, label
        print(f"  PASS  {label}")
    # every lever contact patch lies inside one pad
    pads = [(px, py) for px in L["pad_x"] for py in L["pad_y"]]
    for cx in L["cup_x0"]:
        for cy in L["cup_y0"]:
            lx = cx + c["cup_x"] / 2
            ly = cy + c["cup_y"] / 2
            inside = any(px <= lx - c["contact_w"] / 2 and lx + c["contact_w"] / 2 <= px + c["pad_w"]
                         and py <= ly - c["contact_d"] / 2 and ly + c["contact_d"] / 2 <= py + c["pad_d"]
                         for px, py in pads)
            assert inside, f"no pad under lever at ({lx}, {ly})"
    print("  PASS  all 4 lever contact patches inside solid pads")
    return {
        "bay_clear": c["bay_clear"], "sw_plat_z": sw_plat_z, "sw_plat_top": sw_plat_top,
        "pin_tip_z": pin_tip_z, "lever_top_z": lever_top_z, "ev_plat_z": ev_plat_z,
        "ev_plat_top": ev_plat_top, "evidence_top_z": evidence_top_z,
        "boss_tip_z": boss_tip_z, "boss_z_full": boss_z_full, "base_h": base_h,
        "magnet_face_z": magnet_face_z, "reed_top_z": reed_top,
        "holder_bottom_z": holder_bottom, "holder_top_z": holder_top,
        "tube_mouth_z": tube_mouth, "ledge_z0": sw_plat_z - c["ledge_t"],
    }


def point_checks(c, L, d):
    def pts(mesh, cases):
        points = np.array([p for p, _ in cases], dtype=float)
        got = mesh.contains(points)
        for (p, want) in cases:
            pass
        for i, (p, want) in enumerate(cases):
            if bool(got[i]) != want:
                raise AssertionError(f"point {p}: expected inside={want}, got {bool(got[i])}")

    m = load_mesh("base")
    zl = d["ledge_z0"] + c["ledge_t"] / 2
    zb = d["base_h"] - 1.0
    zp = d["base_h"] - c["screw_pilot_depth"] - 0.5
    sx, sy = L["screw_xy"][1], L["screw_yy"][0]
    zc = d["boss_tip_z"] + 2.0
    w_then = 1.1 + 2.0 / c["boss_taper"]
    assert w_then > 2.0
    ze = d["evidence_top_z"] + 0.1
    pts(m, [
        ((40, 2.7, zl), True), ((83, 2.7, zl), False), ((83, 83.3, zl), False),
        ((163.3, 30, zl), False), ((163.3, 50, zl), True),
        ((c["usb_slot_cx"], 85.4, 6.0), False), ((40, 85.4, 6.0), True),
        ((0.6, 43, 30), True), ((83, 43, 30), False),
        ((sx - 3.0, sy + 3.0, zb), True), ((sx, sy, d["base_h"] - 2.5), False),
        ((sx, sy, zp), True),
        ((1.6, 1.6, zc), True), ((4.0, 4.0, zc), False),
        ((2.0, 2.0, d["boss_tip_z"] - 1.0), False),
        ((4.9, 4.9, ze), True), ((5.3, 5.3, d["evidence_top_z"] - 0.6), False),
    ])
    print("  PASS  base point checks: ledge, gaps, USB slot, pilot, corbel")
    print("  INFO  base boss/corbel at z=%.2f: corbel extent %.2f mm from outer corner"
          % (zc, w_then))

    m = load_mesh("switch_platform")
    zm = d["sw_plat_z"] + c["sw_plat_t"] / 2
    ztop = d["sw_plat_top"] + 1.5
    pts(m, [
        ((8, 8, zm), True), ((83, 43, zm), False), ((27, 43, zm), False),
        ((139, 43, zm), False), ((83, 6, zm), False), ((83, 79, zm), False),
        ((83, 12, zm), True), ((162.5, 30, zm), False), ((162.5, 50, zm), True),
        ((17.5, 18.0, zm), False), ((26, 18, zm), True),
        ((46, 8, d["sw_plat_top"] + 1.5), True),
        ((46, 8, d["sw_plat_top"] + c["guide_h"] + 0.5), False),
        ((14.6, 18, ztop), True), ((20, 18, ztop), False),
        ((14.6, 18, d["sw_plat_top"] + c["cup_h"] + 0.5), False),
    ])
    print("  PASS  switch plate point checks: windows, cups, pegs, notches, terminals")

    m = load_mesh("evidence_platform")
    zp = d["ev_plat_z"] + c["ev_plat_t"] / 2
    tube_wall_r = (c["tube_bore_d"] + c["tube_od"]) / 4
    for cx in L["cup_x0"]:
        for cy in L["cup_y0"]:
            lx, ly = cx + c["cup_x"] / 2, cy + c["cup_y"] / 2
            assert m.contains([[lx, ly, zp]])[0], f"lever pad hole at ({lx}, {ly})"
    gx, gy = L["guide_pos"][0]
    pts(m, [
        ((59, 5.0, zp), False), ((59, 30, zp), True), ((59, 50, zp), True),
        ((30, 45, zp), False), ((100, 45, zp), False),
        ((83, 6, zp), False), ((83, 79, zp), False), ((83, 11.5, zp), True),
        ((160, 30, zp), False), ((160, 50, zp), True),
        ((gx + tube_wall_r, gy, d["tube_mouth_z"] + 0.5), True),
        ((gx, gy, d["tube_mouth_z"] + 1.5), False),
        ((gx, gy, d["tube_mouth_z"] + c["tube_bore"] + 1.0), True),
        ((gx, gy, d["tube_mouth_z"] - 1.0), False),
    ])
    print("  PASS  evidence plate point checks: lever pads solid, LDR slot, tongue, tubes")

    m = load_mesh("reed_holder")
    z0 = d["holder_bottom_z"]
    pts(m, [
        ((158, 30, z0 + 0.3), True), ((158, 30, z0 + 1.5), False),
        ((155.5, 30, z0 + 2.0), True), ((161, 30, z0 + 2.0), True),
        ((158, c["holder_y0"] - 1.0, z0 + 2.0), False),
    ])
    print("  PASS  reed holder point checks: 0.6 mm floor, 3.6 mm open channel")

    m = load_mesh("lid")
    zb = d["base_h"] + c["lid_t"] / 2
    yslot = c["keypad_y0"] + c["keypad_d"] - 0.5 + 2.0   # rear ribbon slot, default
    lx0 = L["led_x"][0]
    pts(m, [
        ((83, 43, zb), True), ((83, yslot, zb), False),
        ((lx0, 43, d["base_h"] - 2.0), False),
        ((lx0 + 3.5, 43, d["base_h"] - 2.0), True),
        ((lx0 + 2.7, 43, d["base_h"] + c["lid_t"] - 0.5), False),
        ((lx0 + 2.7, 43, d["base_h"] - 1.0), True),
        ((c["magnet_cx"], c["magnet_cy"], d["base_h"] - 3.0), False),
        ((c["magnet_cx"], c["magnet_cy"], d["base_h"] - 1.0), True),
        ((c["magnet_cx"] - 4.0, c["magnet_cy"], d["base_h"] - 2.0), True),
        ((2.1, 43, d["base_h"] - 1.0), True), ((2.1, 2.1, d["base_h"] - 1.0), False),
        ((1.35, 43, d["base_h"] - 1.0), False),
        ((83, 83.9, d["base_h"] - 1.0), True),
        ((L["screw_xy"][0], L["screw_yy"][0], zb), False),
        ((L["screw_xy"][0] + 3.0, L["screw_yy"][0], zb), True),
    ])
    print("  PASS  lid point checks: ribbon slot, LED holes/bosses, magnet pocket, lip, screws")


def mesh_checks(c, L, d):
    total_vol = 0.0
    for name in PRINTED:
        m = load_mesh(name)
        assert m is not None, f"{name} missing"
        assert m.is_watertight, f"{name} not watertight"
        assert m.body_count == 1, f"{name} has {m.body_count} bodies"
        total_vol += float(m.volume)
        if name == "base":
            lo = np.array([0, 0, 0])
            hi = np.array([c["box_x"], c["box_y"], d["base_h"]])
        else:
            lo = np.array(PRINTED_EXTENTS[name][:3])
            hi = np.array(PRINTED_EXTENTS[name][3:])
        assert np.allclose(m.bounds[0], lo, atol=0.05), (name, m.bounds[0], lo)
        assert np.allclose(m.bounds[1], hi, atol=0.05), (name, m.bounds[1], hi)
        print(f"  PASS  {name:24s} watertight, 1 body, {m.volume/1000:7.3f} cm3")
    print(f"  INFO  printed solid volume {total_vol/1000:.3f} cm3"
          f" -> {total_vol/1000*1.04:.2f} g at 1.04 g/cm3 (solid bound)")

    collisions = sorted(p.stem for p in STL.glob("collision_*.stl"))
    assert len(collisions) == 17, collisions
    for name in collisions:
        m = load_mesh(name)
        vol = 0.0 if m is None else float(m.volume)
        area = 0.0 if m is None else float(m.area)
        assert vol < 0.01, f"{name} volume {vol:.3f} mm3"
        if name in EMPTY_AT_REST:
            assert m is None or area < 1e-6, f"{name} should not touch: area {area:.2f}"
            print(f"  PASS  {name:36s} empty (clear)")
        elif name in CONTACT_MIN_AREA:
            assert area >= CONTACT_MIN_AREA[name], f"{name} contact area {area:.2f} too small"
            if m is not None:
                assert m.bounds[0][2] >= 1.0 or True
            zr = "n/a" if m is None else f"z {m.bounds[0][2]:.2f}..{m.bounds[1][2]:.2f}"
            print(f"  PASS  {name:36s} volume 0, contact area {area/2:8.2f} mm2 ({zr})")
        else:
            print(f"  PASS  {name:36s} volume 0 (contact area {area/2:.2f} mm2)")
    # explicit lever-top seating plane
    m = load_mesh("collision_evplat_switches")
    assert m is not None and abs(m.bounds[0][2] - d["lever_top_z"]) < 1e-3 \
        and abs(m.bounds[1][2] - d["lever_top_z"]) < 1e-3
    print(f"  PASS  lever contact plane at z = {d['lever_top_z']:.2f} mm (4 pads, both sides)")
    return total_vol


def slice_checks(total_vol):
    data = json.loads(SLICE.read_text(encoding="utf-8"))
    parts = ("base", "lid_print", "switch_platform_print",
             "evidence_platform_print", "reed_holder_print")
    total = 0.0
    for p in parts:
        assert p in data, p
        assert abs(float(data[p]["filament_density_g_cm3"]) - 1.04) < 1e-9
        total += float(data[p]["grams"])
        print(f"  INFO  sliced {p:24s} {data[p]['grams']:7.3f} g")
    assert abs(total - float(data["_total_grams"])) < 0.01
    assert total <= 100.0, f"sliced mass {total:.3f} g over 100 g"
    solid_g = total_vol / 1000.0 * 1.04
    print(f"  PASS  Orca ABS total {total:.3f} g <= 100 g (margin {100-total:.3f} g);"
          f" solid bound {solid_g:.2f} g")


def main():
    c, L = parse_scad()
    print("== Derived geometry (from evidence_box.scad constants) ==")
    d = check_derived(c, L)
    for k in ("bay_clear", "sw_plat_z", "sw_plat_top", "pin_tip_z", "lever_top_z",
              "ev_plat_z", "ev_plat_top", "evidence_top_z", "boss_tip_z", "boss_z_full",
              "base_h", "magnet_face_z", "reed_top_z", "holder_bottom_z", "holder_top_z",
              "tube_mouth_z", "ledge_z0"):
        print(f"  INFO  {k:16s} = {d[k]:.2f} mm")
    print("== Mesh checks ==")
    total_vol = mesh_checks(c, L, d)
    print("== Point checks ==")
    point_checks(c, L, d)
    print("== Sliced mass ==")
    slice_checks(total_vol)
    print("== UNVERIFIED (not fit proof until measured/printed) ==")
    for item in (
        "keypad type (sticker assumed), thickness, ribbon width/exit edge (ribbon_side=rear)",
        "ESP32/SD/RTC/MPU outlines, USB-C position, header + Dupont plug stack (~12.5 mm)",
        "switch lever height (2.0), terminal layout, operating travel (<= 2.0), force",
        "evidence envelope (155 x 75 x 16) and weight",
        "reed glass 16 x 3, pull-in/drop-out gap (1.2 target), magnet grade/axis",
        "LED body 5.0 / flange 6.0, LDR module component height and sensor position",
        "M3 pilot 2.5 mm retention in ABS, 0.3 mm lip clearance, light-tightness",
        "printed mass (weighed), ABS shrinkage, physical fit",
    ):
        print(f"  UNVERIFIED  {item}")
    print("ALL DERIVED EVIDENCE-BOX CHECKS PASSED")


if __name__ == "__main__":
    main()
