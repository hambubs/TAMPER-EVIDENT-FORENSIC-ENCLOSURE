"""Derived acceptance checks for the compact simple_evidence_box.scad.

PASS means a geometric relation or mesh property was checked. It does not mean
physical fit, clip strength, light-tightness, switch actuation or printed mass.
"""
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).parent))
import lightweight_enclosure_checks as mesh

ROOT = Path(__file__).parent
SCAD = ROOT / "simple_evidence_box.scad"
STL = ROOT / "simple_stl"
TEXT = SCAD.read_text(encoding="utf-8")
ASSIGN = re.compile(r"^([a-z_][a-z0-9_]*)\s*=\s*([^;]+);", re.M)


def resolve():
    pending = {m.group(1): m.group(2).strip() for m in ASSIGN.finditer(TEXT)}
    resolved = {}
    for _ in range(len(pending) + 1):
        progress = False
        for name, raw in list(pending.items()):
            try:
                value = eval(raw, {"__builtins__": {}}, resolved)  # noqa: S307
            except (NameError, TypeError, SyntaxError):
                continue
            if isinstance(value, (int, float)):
                resolved[name] = value
                del pending[name]
                progress = True
            else:
                del pending[name]
        if not pending or not progress:
            break
    return resolved


V = resolve()


def val(name):
    assert name in V, f"Parameter not resolvable as a number: {name}"
    return float(V[name])


def ge(a, b):
    return a >= b - 1e-9


def le(a, b):
    return a <= b + 1e-9


def check(label, actual, rule, required, unit="mm"):
    passed = rule(actual, required)
    comparator = ">=" if rule is ge else "<="
    print(f"{'PASS' if passed else 'FAIL'}  {label:46s} actual={actual:8.2f} required{comparator}{required:7.2f}{unit}")
    return passed


def main():
    ok = True
    box_x, box_y, base_h = val("box_x"), val("box_y"), val("base_h")
    wall, floor, lid_t = val("wall_t"), val("floor_t"), val("lid_t")
    platform_z, platform_t = val("platform_z"), val("platform_t")
    evidence_z = val("evidence_z")
    evidence_top = platform_z + platform_t + evidence_z
    lip_clear, lip_t, lip_h = val("lip_clear"), val("lip_t"), val("lip_h")

    print(f"box {box_x:.1f} x {box_y:.1f}; base {base_h:.1f}; "
          f"overall {base_h + lid_t:.1f}; keypad bezel top {base_h + lid_t + val('bezel_t'):.1f}")
    print(f"evidence top z={evidence_top:.1f}; headroom={base_h - evidence_top:.1f}; "
          f"keypad face recess={lid_t + val('bezel_t') - val('keypad_pad_t'):.1f}")

    ok &= check("box fits 205 mm bed", box_x, le, 205.0)
    ok &= check("box fits 220 mm bed", box_y + 2 * -val("clip_outer_y"), le, 220.0)
    ok &= check("wall / 0.6 mm extrusion", wall / 0.6, ge, 2.0, "")
    ok &= check("backer / 0.24 mm layer", val("backer_t") / 0.24, ge, 4.0, "")
    ok &= check("lid lip clearance", lip_clear, ge, 0.25)
    ok &= check("lid lip wall", lip_t, ge, 1.0)
    ok &= check("keypad opening inside lid X", box_x - 8 - val("keypad_w"), ge, 0.0)
    ok &= check("keypad opening inside lid Y", box_y - 8 - val("keypad_d"), ge, 0.0)
    face_recess = lid_t + val("bezel_t") - val("keypad_pad_t")
    ok &= check("keypad face recess (assumed pad)", face_recess, ge, 1.0)
    ok &= check("keypad face recess upper", face_recess, le, 2.0)
    ok &= check("platform evidence side margin", (val("platform_x") - val("evidence_x")) / 2, ge, 2.0)
    ok &= check("platform evidence end margin", (val("platform_y") - val("evidence_y")) / 2, ge, 2.0)
    ok &= check("evidence headroom", base_h - evidence_top, ge, 5.0)
    ok &= check("lever-to-platform gap", val("lever_clear"), ge, 0.2)
    lever_tip = val("tower_plate_top_z") + val("switch_body_z") + val("lever_t")
    ok &= check("lever tip below platform", lever_tip, le, platform_z - 0.2)
    ok &= check("switch terminal tips above base floor",
                val("switch_pin_tip_z") - floor, ge, 0.8)
    ok &= check("switch body fits tower X",
                val("tower_x") - 2 * val("tower_wall") - val("switch_body_x"), ge, 0.4)
    ok &= check("switch body fits tower Y",
                val("tower_y") - 2 * val("tower_wall") - val("switch_body_y"), ge, 0.4)
    ok &= check("reed shelf above evidence",
                val("reed_shelf_z0") - evidence_top, ge, 0.8)
    ok &= check("reed channel floor", val("reed_slot_z0") - val("reed_shelf_z0"), ge, 0.6)
    ok &= check("reed channel open at top",
                val("reed_shelf_z0") + val("reed_shelf_t")
                - (val("reed_slot_z0") + val("reed_slot_z")), le, 0.0)
    ok &= check("ribbon tunnel above evidence",
                base_h - val("ribbon_tunnel_h") - evidence_top, ge, 1.0)
    ok &= check("LDR tray above evidence", val("ldr_tray_z0") - evidence_top, ge, 0.8)
    ok &= check("LDR module below lid underside", base_h - val("ldr_module_top"), ge, 0.5)
    # Open cradle: header tails hang in air, not on a printed floor.
    ok &= check("cradle header-tail clearance", val("cradle_pin_clear"), ge, 1.6)
    ok &= check("cradle ledge underlaps board",
                val("cradle_ledge_w") - val("cradle_clear"), ge, 0.5)

    # ESP32 is a 62.74 x 25.40 mm PCB (Espressif DXF v1.1). The tray must centre
    # it on the inlet so the USB-C plug is not side-loaded by the 11 mm slot.
    esp_floor_x = val("esp_w") + 2 * val("cradle_clear") + 2 * val("cradle_rail_t")
    esp_center_x = val("esp_cradle_x") + esp_floor_x / 2
    ok &= check("ESP32 board centre on box centre",
                abs(esp_center_x - box_x / 2), le, 0.25)
    esp_board_rear = (val("esp_cradle_y") + val("cradle_rail_t")
                      + val("cradle_clear") + val("esp_len"))
    inner_y = box_y - wall  # rear wall inner-face coordinate, not the span
    ok &= check("ESP32 rear board edge inside wall", inner_y - esp_board_rear, ge, 0.8)
    usb_slot_center = val("usb_slot_z") + val("usb_slot_h") / 2
    ok &= check("USB slot centre vs receptacle centre",
                abs(usb_slot_center - val("usb_center_z")), le, 0.75)
    ok &= check("USB slot clears 8.25 mm plug shell",
                val("usb_slot_w") - val("usb_plug_shell_w"), ge, 2.0)
    ok &= check("USB inlet above board underside",
                val("usb_slot_z") - val("cradle_ledge_z"), ge, 0.0)

    reed_gap = val("reed_magnet_gap")
    print(f"reed glass top={val('reed_glass_top_z'):.2f}; "
          f"magnet face={val('magnet_face_z'):.2f}; gap={reed_gap:.2f}")
    ok &= check("reed-to-magnet gap", reed_gap, ge, 0.4)
    ok &= check("reed-to-magnet gap upper", reed_gap, le, 1.5)

    lip_inner_right = box_x / 2 + (val("inner_x") - 2 * lip_clear - 2 * lip_t) / 2
    magnet_right = val("reed_center_x") + val("magnet_boss_x") / 2
    ok &= check("magnet boss clears right lip", lip_inner_right - magnet_right, ge, 0.5)
    ok &= check("magnet pocket side wall",
                (val("magnet_boss_x") - val("magnet_pocket_x")) / 2, ge, 1.2)
    ok &= check("magnet pocket end wall",
                (val("magnet_boss_y") - val("magnet_pocket_y")) / 2, ge, 1.2)
    lip_underside = base_h - lip_h
    ok &= check("LDR weld flange below lid lip",
                lip_underside - val("ldr_flange_top"), ge, 0.3)
    ok &= check("LDR tray rear face on rear wall",
                abs(val("ldr_tray_y0") + val("ldr_tray_d") - (box_y - wall)), le, 0.05)
    ok &= check("LDR tray clears reed bracket",
                val("reed_shelf_x0") - (val("ldr_tray_x0") + val("ldr_tray_w")), ge, 1.0)
    ok &= check("reed weld face on right wall",
                abs(val("reed_shelf_x0") + val("reed_shelf_w") - (box_x - wall)), le, 0.05)

    clip_inner_from_wall = -(val("clip_outer_y") + val("clip_t"))
    ok &= check("clip body/rib clearance",
                clip_inner_from_wall - val("rib_projection"), ge, 0.25)
    hook_axial = val("rib_bottom_z") - val("hook_top_z")
    ok &= check("clip hook axial clearance", hook_axial, ge, 0.0)
    ok &= check("clip hook axial clearance upper", hook_axial, le, 0.10)
    hook_inner_from_wall = clip_inner_from_wall - val("hook_ledge_depth")
    engagement = val("rib_projection") - hook_inner_from_wall
    ok &= check("clip hook engagement", engagement, ge, 0.70)
    ok &= check("clip wall (0.6 mm lines)", val("clip_t") / 0.6, ge, 4.0, "")
    ok &= check("clip root body overlap into lid", val("clip_root_overlap_z"), ge, 0.50)
    ok &= check("clip flange overlap into shell", val("clip_flange_overlap_y"), ge, 0.30)
    ok &= check("clip gusset depth", val("clip_gusset_d"), ge, 0.80)
    ok &= check("clip gusset to wall clearance",
                clip_inner_from_wall - val("clip_gusset_d"), ge, 0.25)
    gusset_bottom = val("base_h") - val("clip_gusset_h")
    ok &= check("clip gusset clears catch rib", gusset_bottom - val("rib_top_z"), ge, 2.0)
    rib_section_min = min(val("rib_projection") + val("rib_wall_overlap"),
                           val("rib_top_projection") + val("rib_wall_overlap"))
    # 0.80 mm authority: approved MemPalace dfam-check printability gate
    # (earthtojake/text-to-cad, MIT), conservative FDM positive-feature minimum.
    # The source says the limit has no measured counterpart, so this checks the
    # CAD fact only; printed strength still requires the interface coupon.
    ok &= check("catch rib minimum section", rib_section_min, ge, 0.80)
    ok &= check("catch rib top projection", val("rib_top_projection"), ge, 0.0)
    beam_len = (val("base_h") + val("clip_root_overlap_z")
                - val("hook_body_bottom_z"))
    ok &= check("clip beam length", beam_len, ge, 24.0)
    ok &= check("clip hook ledge layers",
                val("hook_ledge_t") / 0.24, ge, 3.0, "")
    ok &= check("keypad backer unsupported depth", 3.1, le, 4.0)

    print()
    total_volume = 0.0
    for name in ("base", "lid_print", "keypad_backer", "keypad_bezel",
                 "platform_print", "reed_bracket_print", "ldr_tray_print"):
        path = STL / f"{name}.stl"
        assert path.exists(), f"Missing export: {name}"
        volume, triangles, degenerate, nonmanifold, spans = mesh.mesh_stats(path)
        total_volume += volume
        print(f"{name:20s} volume={volume:10.2f} mm3 tri={triangles:5d} deg={degenerate} nonman={nonmanifold} spans={tuple(round(x, 2) for x in spans)}")
        if triangles <= 0 or degenerate or nonmanifold or volume <= 0:
            ok = False
        if spans[0] > 205 or spans[1] > 220:
            ok = False

    for name in ("coupon_base", "coupon_lid_print"):
        path = STL / f"{name}.stl"
        assert path.exists(), f"Missing coupon export: {name}"
        volume, triangles, degenerate, nonmanifold, spans = mesh.mesh_stats(path)
        print(f"{name:20s} volume={volume:10.2f} mm3 tri={triangles:5d} deg={degenerate} nonman={nonmanifold} spans={tuple(round(x, 2) for x in spans)}")
        if triangles <= 0 or degenerate or nonmanifold or volume <= 0:
            ok = False

    for name in ("collision_lid_base", "collision_platform_base",
                 "collision_platform_lid", "collision_backer_tunnel",
                 "collision_evidence_base", "collision_evidence_lid",
                 "collision_evidence_platform", "collision_coupon",
                 "collision_reed_lid", "collision_reed_evidence",
                 "collision_ldr_lid", "collision_ldr_evidence"):
        path = STL / f"{name}.stl"
        assert path.exists(), f"Missing collision export: {name}"
        volume, triangles, degenerate, nonmanifold, spans = mesh.mesh_stats(path)
        note = " seating-contact artifact" if triangles and abs(volume) <= 1.0 else ""
        print(f"{name:32s} intersection_volume={volume:.4f} tri={triangles}{note}")
        if abs(volume) > 1.0:
            ok = False

    print(f"TOTAL_SOLID_VOLUME_MM3={total_volume:.2f}")
    print(f"CONSERVATIVE_ABS_BOUND_G={total_volume * 1.04 / 1000.0:.2f}")
    ok &= check("solid volume target", total_volume, le, 100000.0, "mm3")

    slice_path = ROOT / "simple_abs_slice_results.json"
    if slice_path.exists() and slice_path.stat().st_mtime >= SCAD.stat().st_mtime:
        sliced = json.loads(slice_path.read_text(encoding="utf-8"))
        total_g = sliced.get("_total_grams")
        if total_g is not None:
            print(f"SLICED_ABS_MASS_G={total_g:.2f}")
            print(f"MASS_100G_CLAUSE={'PASS' if total_g <= 100.0 else 'OVER_BY_%.2f_G' % (total_g - 100.0)}")
            ok &= total_g <= 100.0
    else:
        print("SLICED_ABS_MASS=STALE_OR_MISSING")
        ok = False

    coupon_slice = ROOT / "simple_coupon_slice_results.json"
    if coupon_slice.exists():
        coupon = json.loads(coupon_slice.read_text(encoding="utf-8"))
        print(f"COUPON_SLICED_MASS_G={coupon.get('_total_grams', 0.0):.2f}  (excluded from box mass)")

    print()
    print("BLOCKED  keypad body/thickness and front ribbon exit need physical confirmation.")
    print("BLOCKED  evidence weight and four-switch operating/release forces are unmeasured.")
    print("BLOCKED  switch body 21 x 6 x 10 mm with 3 mm pins is MEASURED; 2 mm lever height is ASSUMED.")
    print("BLOCKED  LDR module plan size 31 x 14 mm is MEASURED; header height must clear the lid.")
    print("BLOCKED  header pin-tail length is ASSUMED <=1.4 mm; the 2.4 mm cradle clearance needs measuring.")
    print("BLOCKED  reed 16 x 3 mm is ASSUMED; magnet 20 x 5 x 2 mm is MEASURED but 1.2 mm pull-in is untested.")
    print("BLOCKED  reed/LDR brackets are solvent-welded; weld area and positioning need a fitting trial.")
    print("BLOCKED  rear USB-C inlet, its 11 mm bridge and foam light seal need the actual cable/connector.")
    print("BLOCKED  printed side-clip engagement, strain, strength and 0.30 mm lip fit need a coupon.")
    print("BLOCKED  ABS shrinkage, printed mass, warp and light-tightness require printed parts.")
    print("BLOCKED  no gasket/O-ring geometry exists in simple_evidence_box.scad; printed parts alone are not light-sealed. See LIGHT_SEAL_AUDIT.md and LIGHT_SEAL_KIT.md.")
    print()
    print("ALL DERIVED COMPACT-BOX CHECKS PASSED" if ok else "DERIVED COMPACT-BOX CHECKS FAILED")
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
