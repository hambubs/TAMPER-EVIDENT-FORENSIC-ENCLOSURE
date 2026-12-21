"""Scientific fit/slot audit for the compact simple_evidence_box.scad.

This audit separates three different claims that must not be conflated:

* CAD_PASS  - an exact relation in the current SCAD/model is true.
* UNVERIFIED - the relation may be true, but a measured fitted part, print
  tolerance, connector orientation, magnet pull-in, or physical coupon is
  missing.  UNVERIFIED is not a failure and is not a physical-fit pass.
* FAIL       - the current CAD contradicts a declared requirement without
  relying on an unknown physical measurement.

The SCAD parameter resolver is imported from simple_box_checks.py, so this
file and the derived acceptance gate cannot silently disagree about geometry.
No catalogue dimensions are invented here.  Envelope provenance is declared
in ENVELOPES below and repeated in the report.

Printability limits used in section D are the conservative FDM defaults from
the approved MemPalace node:
  brain_library/inbox/dfam_check_skill_printability_gate_earthtojake_t_20261027_040944.md
(source: https://github.com/earthtojake/text-to-cad, MIT).  That source says
min positive feature and max unsupported bridge have no measured counterpart;
those findings are therefore NEEDS_INFO, never a fabricated pass/fail.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import simple_box_checks as sbc  # noqa: E402

V = sbc.V
SCAD_TEXT = sbc.TEXT

CAD_PASS = "CAD_PASS"
UNVERIFIED = "UNVERIFIED"
NEEDS_INFO = "NEEDS_INFO"
FAIL = "FAIL"

# Authority classes for the envelopes used by the model.
MEASURED = "MEASURED"
REFERENCE = "REFERENCE"
ASSUMED = "ASSUMED"
USER_INPUT = "USER_INPUT"

# module -> (X expression, Y expression, provenance, authority/uncertainty)
ENVELOPES = {
    "ESP32-S3": (
        "esp_w", "esp_len", REFERENCE,
        "Espressif DevKitC-1 v1.1 DXF; fitted CH343 clone outline UNVERIFIED",
    ),
    "microSD": (
        "sd_x", "sd_y", ASSUMED,
        "clone envelope in SCAD; measure the fitted module and card access",
    ),
    "DS3231": (
        "rtc_x", "rtc_y", ASSUMED,
        "clone envelope in SCAD; measure the fitted module and cell clearance",
    ),
    "MPU clone": (
        "mpu_x", "mpu_y", ASSUMED,
        "GY-521-class envelope; WHO_AM_I=0x74 clone and board size UNVERIFIED",
    ),
}


@dataclass(frozen=True)
class Result:
    status: str
    label: str
    detail: str


@dataclass(frozen=True)
class Rect:
    raw: str
    x0: float
    y0: float
    floor_x: float
    floor_y: float
    module: str
    provenance: str


results: list[Result] = []


def val(name: str) -> float:
    return sbc.val(name)


def maybe_val(name: str) -> float | None:
    return float(V[name]) if name in V else None


def eval_expr(expr: str) -> float:
    """Evaluate a trusted numeric expression from this repository's SCAD."""
    return float(eval(expr, {"__builtins__": {}}, V))  # noqa: S307


def record(status: str, label: str, detail: str) -> None:
    results.append(Result(status, label, detail))
    print(f"{status:11s} {label:48s} {detail}")


def physical_clearance(
    label: str,
    clearance: float,
    provenance: str,
    detail: str,
    *,
    missing: str = "",
) -> None:
    """Classify a derived clearance without pretending it is a physical pass."""
    if clearance < -1e-9:
        record(FAIL, label, f"{detail}; clearance {clearance:.2f} mm is negative")
    elif provenance == MEASURED and not missing:
        record(CAD_PASS, label, f"{detail}; clearance {clearance:.2f} mm (CAD relation only)")
    else:
        reason = missing or f"envelope is {provenance}"
        record(UNVERIFIED, label, f"{detail}; clearance {clearance:.2f} mm; {reason}")


def cradle_calls() -> list[tuple[str, list[str]]]:
    calls: list[tuple[str, list[str]]] = []
    for match in re.finditer(r"pcb_cradle\(([^)]*)\)", SCAD_TEXT):
        args = [arg.strip() for arg in match.group(1).split(",") if arg.strip()]
        if args and args[0] == "x":
            continue  # module definition, not a call site
        calls.append((match.group(0), args))
    return calls


def cradle_rectangles() -> list[Rect]:
    out: list[Rect] = []
    clear = val("cradle_clear")
    rail = val("cradle_rail_t")
    for raw, args in cradle_calls():
        if len(args) < 4:
            continue
        x0, y0, length_expr, width_expr = args[:4]
        floor_x = eval_expr(length_expr) + 2 * clear + 2 * rail
        floor_y = eval_expr(width_expr) + 2 * clear + 2 * rail
        matched = None
        for module, (expr_x, expr_y, provenance, _authority) in ENVELOPES.items():
            want_x = eval_expr(expr_x)
            want_y = eval_expr(expr_y)
            if abs(floor_x - (want_x + 2 * clear + 2 * rail)) < 1e-6 and \
                    abs(floor_y - (want_y + 2 * clear + 2 * rail)) < 1e-6:
                matched = (module, provenance)
                break
        if matched is None:
            record(FAIL, "cradle call maps to a declared envelope",
                   f"{raw} matches no ENVELOPES entry")
            continue
        module, provenance = matched
        out.append(Rect(raw, eval_expr(x0), eval_expr(y0), floor_x, floor_y,
                        module, provenance))
    return out


def overlap(a: Rect, b: Rect) -> tuple[float, float]:
    overlap_x = min(a.x0 + a.floor_x, b.x0 + b.floor_x) - max(a.x0, b.x0)
    overlap_y = min(a.y0 + a.floor_y, b.y0 + b.floor_y) - max(a.y0, b.y0)
    return overlap_x, overlap_y


def switch_tower_rects() -> list[Rect]:
    out: list[Rect] = []
    tower_x = val("tower_x")
    tower_y = val("tower_y")
    match = re.search(r"tower_positions\s*=\s*(\[\[.*?\]\])\s*;", SCAD_TEXT, re.S)
    if not match:
        record(FAIL, "switch tower positions parsed", "tower_positions is missing from SCAD")
        return out
    positions = eval(match.group(1), {"__builtins__": {}}, V)  # noqa: S307
    for index, (x0, y0) in enumerate(positions, 1):
        out.append(Rect(f"switch tower {index}", float(x0), float(y0), tower_x, tower_y,
                        "switch tower", MEASURED))
    return out


def audit_cradles() -> list[Rect]:
    print("=" * 108)
    print("A. PCB cradle matrix - call sites re-evaluated from simple_evidence_box.scad")
    print("=" * 108)
    rects = cradle_rectangles()
    box_x, box_y, wall = val("box_x"), val("box_y"), val("wall_t")
    wall_overlap_tol = 0.10 + 1e-9  # same deliberate union overlap used by walls/towers

    for rect in rects:
        axis_x = rect.floor_x - 2 * (val("cradle_clear") + val("cradle_rail_t"))
        axis_y = rect.floor_y - 2 * (val("cradle_clear") + val("cradle_rail_t"))
        status = CAD_PASS if rect.provenance == MEASURED else UNVERIFIED
        record(status, f"{rect.module} cradle axes",
               f"X {axis_x:.2f} in {rect.floor_x:.2f} mm, Y {axis_y:.2f} in "
               f"{rect.floor_y:.2f} mm; envelope {rect.provenance}")

    for i, first in enumerate(rects):
        for second in rects[i + 1:]:
            overlap_x, overlap_y = overlap(first, second)
            intersects = overlap_x > 1e-6 and overlap_y > 1e-6
            record(FAIL if intersects else CAD_PASS,
                   "PCB cradle footprints do not overlap",
                   f"{first.module} vs {second.module}: X {overlap_x:.2f} mm, "
                   f"Y {overlap_y:.2f} mm")

    for rect in rects:
        inside = (rect.x0 >= wall - wall_overlap_tol and rect.y0 >= wall - wall_overlap_tol and
                  rect.x0 + rect.floor_x <= box_x - wall + wall_overlap_tol and
                  rect.y0 + rect.floor_y <= box_y - wall + wall_overlap_tol)
        record(CAD_PASS if inside else FAIL, "PCB cradle inside inner cavity",
               f"{rect.module} spans X {rect.x0:.2f}..{rect.x0 + rect.floor_x:.2f}, "
               f"Y {rect.y0:.2f}..{rect.y0 + rect.floor_y:.2f} mm; cavity "
               f"X {wall:.2f}..{box_x - wall:.2f}, Y {wall:.2f}..{box_y - wall:.2f} mm")

    towers = switch_tower_rects()
    for rect in rects:
        for tower in towers:
            overlap_x, overlap_y = overlap(rect, tower)
            intersects = overlap_x > 1e-6 and overlap_y > 1e-6
            record(FAIL if intersects else CAD_PASS,
                   "PCB cradle clears switch-tower footprint",
                   f"{rect.module} vs {tower.raw}: X {overlap_x:.2f} mm, "
                   f"Y {overlap_y:.2f} mm")

    esp = next((rect for rect in rects if rect.module == "ESP32-S3"), None)
    if esp is None:
        record(FAIL, "ESP32-S3 cradle present", "no call holds the declared ESP32 envelope")
    else:
        board_cx = esp.x0 + val("cradle_rail_t") + val("cradle_clear") + val("esp_w") / 2
        inlet_cx = box_x / 2
        record(CAD_PASS if abs(board_cx - inlet_cx) <= 0.25 else FAIL,
               "reference ESP32 centre vs rear USB inlet centre",
               f"reference board centre X {board_cx:.2f} mm, inlet centre X {inlet_cx:.2f} mm")
        board_rear = (esp.y0 + val("cradle_rail_t") + val("cradle_clear") + val("esp_len"))
        wall_inner_y = box_y - wall
        record(CAD_PASS if wall_inner_y - board_rear >= 0.8 else FAIL,
               "reference ESP32 rear edge inside wall",
               f"board rear Y {board_rear:.2f}, wall inner face Y {wall_inner_y:.2f}, "
               f"gap {wall_inner_y - board_rear:.2f} mm")
        inlet_half = val("usb_slot_w") / 2
        opens = inlet_cx - inlet_half >= esp.x0 and inlet_cx + inlet_half <= esp.x0 + esp.floor_x
        record(CAD_PASS if opens and "open_rear = true" in SCAD_TEXT else FAIL,
               "rear USB route reaches reference ESP32",
               f"inlet X {inlet_cx - inlet_half:.2f}..{inlet_cx + inlet_half:.2f} mm; "
               f"cradle X {esp.x0:.2f}..{esp.x0 + esp.floor_x:.2f} mm; open_rear present")
        record(UNVERIFIED, "fitted ESP32 clone physical USB alignment",
               "reference outline/centre are CAD_PASS, but the fitted CH343 clone "
               "receptacle position and height are UNVERIFIED")
    return rects


def audit_slots() -> None:
    print()
    print("=" * 108)
    print("B. Slot, pocket and cavity clearance matrix")
    print("=" * 108)

    # Keypad: the current 76 x 69 values are user input, but body versus button
    # field, thickness, ribbon edge, and printed-hole tolerance are unknown.
    hole_x = maybe_val("keypad_hole_x")
    hole_y = maybe_val("keypad_hole_y")
    if hole_x is None or hole_y is None:
        hole_x, hole_y = val("keypad_w"), val("keypad_d")
    per_side_x = (hole_x - val("keypad_w")) / 2
    per_side_y = (hole_y - val("keypad_d")) / 2
    physical_clearance(
        "keypad body clears lid aperture", min(per_side_x, per_side_y), USER_INPUT,
        f"nominal {val('keypad_w'):.2f} x {val('keypad_d'):.2f} mm in "
        f"{hole_x:.2f} x {hole_y:.2f} mm aperture",
        missing="body/button-field definition, printed-hole tolerance and fit coupon missing",
    )
    bezel_overlap = val("backer_overlap") - (hole_x - val("keypad_w")) / 2
    record(UNVERIFIED, "keypad bezel overlap/retention",
           f"nominal X overlap {bezel_overlap:.2f} mm; actual body edge, adhesive "
           "and press fit are unmeasured")

    ribbon_clear = (val("ribbon_slot_w") - val("ribbon_w")) / 2
    physical_clearance(
        "keypad ribbon clears front slot", ribbon_clear, ASSUMED,
        f"ribbon {val('ribbon_w'):.2f} mm in slot {val('ribbon_slot_w'):.2f} mm",
        missing="ribbon width/thickness and intended exit edge are unmeasured; user reports wrong side",
    )

    ldr_x_clear = (val("ldr_tray_w") - 2 * val("ldr_tray_rib_t") - val("ldr_mod_y")) / 2
    ldr_y_clear = val("ldr_tray_d") - val("ldr_mod_x")
    physical_clearance(
        "LDR module clears tray width", ldr_x_clear, MEASURED,
        f"module {val('ldr_mod_x'):.2f} x {val('ldr_mod_y'):.2f} mm in tray "
        f"{val('ldr_tray_w'):.2f} x {val('ldr_tray_d'):.2f} mm",
    )
    physical_clearance(
        "LDR module clears tray lead end", ldr_y_clear, MEASURED,
        f"module length {val('ldr_mod_x'):.2f} mm, tray depth {val('ldr_tray_d'):.2f} mm",
    )
    ldr_top_clear = val("base_h") - val("ldr_module_top")
    physical_clearance(
        "LDR module clears lid underside", ldr_top_clear, ASSUMED,
        f"module top z {val('ldr_module_top'):.2f}, lid underside z {val('base_h'):.2f} mm",
        missing="trimmer/comparator height above the measured PCB is unmeasured",
    )

    reed_x_clear = (val("reed_slot_x") - val("reed_d")) / 2
    physical_clearance(
        "reed glass clears channel width", reed_x_clear, ASSUMED,
        f"glass d {val('reed_d'):.2f} mm in channel {val('reed_slot_x'):.2f} mm",
        missing="fitted reed glass diameter/length and lead bend are unmeasured",
    )
    magnet_x_clear = (val("magnet_pocket_x") - val("magnet_x")) / 2
    magnet_y_clear = (val("magnet_pocket_y") - val("magnet_y")) / 2
    magnet_z_clear = val("magnet_pocket_z") - val("magnet_z")
    physical_clearance(
        "magnet clears pocket", min(magnet_x_clear, magnet_y_clear, magnet_z_clear), MEASURED,
        f"magnet {val('magnet_x'):.2f} x {val('magnet_y'):.2f} x {val('magnet_z'):.2f} mm "
        f"in pocket {val('magnet_pocket_x'):.2f} x {val('magnet_pocket_y'):.2f} x "
        f"{val('magnet_pocket_z'):.2f} mm",
    )
    record(UNVERIFIED, "reed/magnet pull-in at modelled gap",
           f"face-to-glass gap {val('reed_magnet_gap'):.2f} mm; magnet grade, "
           "reed orientation and pull-in/drop-out require the actual parts")

    tower_x_clear = (val("tower_x") - 2 * val("tower_wall") - val("switch_body_x")) / 2
    tower_y_clear = (val("tower_y") - 2 * val("tower_wall") - val("switch_body_y")) / 2
    physical_clearance(
        "switch body clears tower cavity", min(tower_x_clear, tower_y_clear), MEASURED,
        f"body {val('switch_body_x'):.2f} x {val('switch_body_y'):.2f} mm in cavity "
        f"{val('tower_x') - 2 * val('tower_wall'):.2f} x "
        f"{val('tower_y') - 2 * val('tower_wall'):.2f} mm",
    )
    pin_clear = val("switch_pin_tip_z") - val("floor_t")
    physical_clearance(
        "switch terminals clear tower floor", pin_clear, MEASURED,
        f"terminal tips {pin_clear:.2f} mm above base floor",
        missing="lever height, terminal row and actuation travel remain unmeasured",
    )

    plug_side = (val("usb_slot_w") - val("usb_plug_shell_w")) / 2
    physical_clearance(
        "USB-C inlet clears plug shell", plug_side, ASSUMED,
        f"shell {val('usb_plug_shell_w'):.2f} mm in slot {val('usb_slot_w'):.2f} mm",
        missing="actual cable overmold, shell height and strain relief are unmeasured",
    )
    inlet_receptacle_clear = val("usb_slot_h") - val("usb_receptacle_h")
    physical_clearance(
        "USB-C inlet clears receptacle height", inlet_receptacle_clear, ASSUMED,
        f"receptacle {val('usb_receptacle_h'):.2f} mm in slot {val('usb_slot_h'):.2f} mm",
        missing="fitted clone receptacle dimensions are unmeasured",
    )

    led_side = (val("led_hole_d") - 5.0) / 2
    physical_clearance(
        "LED hole clears nominal 5 mm body", led_side, ASSUMED,
        f"nominal body 5.00 mm in hole {val('led_hole_d'):.2f} mm",
        missing="actual LED body and flange diameters are unmeasured",
    )

    side_margin = (val("platform_x") - val("evidence_x")) / 2
    end_margin = (val("platform_y") - val("evidence_y")) / 2
    physical_clearance(
        "evidence envelope clears platform rim", min(side_margin, end_margin), ASSUMED,
        f"phone {val('evidence_x'):.2f} x {val('evidence_y'):.2f} mm on platform "
        f"{val('platform_x'):.2f} x {val('platform_y'):.2f} mm",
        missing="actual phone/evidence envelope is unmeasured",
    )


def audit_wiring_paths() -> None:
    print()
    print("=" * 108)
    print("C. Wiring-path and service-access matrix")
    print("=" * 108)

    # The keypad ribbon path is formed by three modelled apertures. Their X/Y
    # footprints must overlap continuously for the ribbon to reach the PCB area.
    center_x = val("box_x") / 2
    lid_slot_x = (center_x - val("ribbon_slot_w") / 2,
                  center_x + val("ribbon_slot_w") / 2)
    tunnel_x = (center_x - 15 + 2, center_x - 15 + 28)  # opening in 30 mm tunnel
    platform_x = (center_x - val("platform_notch_w") / 2,
                  center_x + val("platform_notch_w") / 2)
    continuous = (min(lid_slot_x[1], tunnel_x[1], platform_x[1]) -
                  max(lid_slot_x[0], tunnel_x[0], platform_x[0])) > 0
    record(CAD_PASS if continuous else FAIL, "keypad ribbon centre corridor is continuous",
           f"lid X {lid_slot_x[0]:.2f}..{lid_slot_x[1]:.2f}, tunnel "
           f"X {tunnel_x[0]:.2f}..{tunnel_x[1]:.2f}, platform notch "
           f"X {platform_x[0]:.2f}..{platform_x[1]:.2f} mm")
    record(UNVERIFIED, "keypad ribbon bend/strain relief",
           "a continuous CAD corridor exists, but ribbon thickness, minimum bend "
           "radius, conductor count and clamping/strain relief are not modelled")
    record(UNVERIFIED, "keypad controller connection",
           "the netlist defines 4 rows + 3 columns; whether the membrane pad has "
           "a separate controller PCB and where that PCB mounts is not specified")

    # SD card access is a real service requirement, but its face is not known.
    record(UNVERIFIED, "microSD card insertion/removal access",
           "the current four-sided cradle encloses the assumed module; measure "
           "the card-slot face and card protrusion before choosing an open side")

    # LDR orientation matters: the photoresistor must face the chamber.
    record(UNVERIFIED, "LDR sensor-face orientation",
           "the tray has symmetric X/Y rails; the actual module sensor face and "
           "a keyed installation are not yet defined")

    # A pull on a USB plug would otherwise load the ESP32 receptacle directly.
    # Search executable geometry only: prose comments must not create a false
    # positive (the SCAD mentions strain relief in comments but has no feature).
    geometry_text = re.sub(r"/\*.*?\*/", "", SCAD_TEXT, flags=re.S)
    geometry_text = re.sub(r"//.*", "", geometry_text)
    has_strain_feature = any(token in geometry_text.lower() for token in
                              ("strain_relief", "cable_clamp", "wire_clip", "cable_anchor"))
    record(CAD_PASS if has_strain_feature else UNVERIFIED,
           "rear USB cable strain relief feature",
           "feature present" if has_strain_feature else
           "no dedicated cable clamp/anchor geometry is present in the SCAD")

    # Every PCB cradle is open-topped; there is no separate cable retention.
    has_wire_retention = any(token in geometry_text.lower() for token in
                             ("wire_clip", "cable_clip", "wire_tie", "cable_tie"))
    record(CAD_PASS if has_wire_retention else UNVERIFIED,
           "internal wire retention/anti-chafe features",
           "feature present" if has_wire_retention else
           "no dedicated wire clips/ties are modelled; wire dressing must be specified")


def audit_wiring_deck() -> None:
    print()
    print("=" * 108)
    print("C2. Optional loose wiring deck")
    print("=" * 108)

    deck_x0 = (val("box_x") - val("deck_x")) / 2
    deck_y0 = (val("box_y") - val("deck_y")) / 2
    tower_margin_x = deck_x0 - (val("tower_inset") + val("tower_x"))
    tower_margin_y = deck_y0 - (val("tower_inset") + val("tower_y"))
    record(CAD_PASS if tower_margin_x > 0 and tower_margin_y > 0 else FAIL,
           "wiring deck clears switch towers",
           f"X margin {tower_margin_x:.2f} mm, Y margin {tower_margin_y:.2f} mm")
    record(CAD_PASS if val("deck_top_z") < val("platform_z") else FAIL,
           "wiring deck stays below evidence platform",
           f"deck top z {val('deck_top_z'):.2f}, evidence platform underside z "
           f"{val('platform_z'):.2f}, headroom {val('deck_wire_headroom'):.2f} mm")
    record(UNVERIFIED, "wiring deck placement/retention",
           "the deck is a separate loose insert; screw/tie/adhesive retention and "
           "repeatable placement are not modelled")
    record(UNVERIFIED, "wiring deck module layout",
           "the deck is deliberately not module-specific; actual module positions, "
           "connector access and wire bend radius need a physical trial")
    record(NEEDS_INFO, "wiring deck central cutout printability",
           f"central pass-through {val('deck_cut_x'):.2f} x {val('deck_cut_y'):.2f} mm "
           "in a 1.20 mm plate; the plate is printed flat, so no bridge is required, "
           "but stiffness and wire chafe are unmeasured")


def audit_printability() -> None:
    print()
    print("=" * 108)
    print("D. Conservative FDM printability facts")
    print("=" * 108)
    print("Authority: MemPalace dfam-check printability gate (earthtojake/text-to-cad, MIT).")
    print("Limits: supported wall 1.2 mm; positive feature 0.8 mm; unsupported bridge 10 mm.")
    print("The source explicitly says positive-feature and bridge limits have no measured counterpart.")

    wall = val("wall_t")
    record(CAD_PASS if wall >= 1.2 - 1e-9 else NEEDS_INFO,
           "base/lid wall vs conservative FDM minimum",
           f"{wall:.2f} mm wall; conservative supported-wall minimum 1.20 mm")

    skin = val("platform_skin_t")
    record(NEEDS_INFO if skin < 0.8 - 1e-9 else CAD_PASS,
           "platform skin vs positive-feature limit",
           f"{skin:.2f} mm skin; conservative positive-feature limit 0.80 mm; "
           "no measured counterpart and skin is not a vertical wall")

    bridge = val("usb_slot_w")
    record(NEEDS_INFO if bridge > 10.0 + 1e-9 else CAD_PASS,
           "rear USB slot top bridge vs conservative bridge limit",
           f"{bridge:.2f} mm bridge; conservative unsupported-bridge maximum 10.0 mm; "
           "no measured counterpart")

    # The catch rib now uses solid 0.80 mm end sections.  The conservative
    # positive-feature limit itself has no measured counterpart, so this remains
    # NEEDS_INFO for strength even though the former 0.10 mm apex sliver is gone.
    rib_section = min(val("rib_projection") + val("rib_wall_overlap"),
                      val("rib_top_projection") + val("rib_wall_overlap"))
    record(NEEDS_INFO if rib_section >= 0.8 - 1e-9 else FAIL,
           "catch-rib minimum section",
           f"{rib_section:.2f} mm; conservative positive-feature limit 0.80 mm; "
           "ABS layer strength and repeated latch cycles still need the coupon")


def audit_provenance() -> None:
    print()
    print("=" * 108)
    print("E. Envelope provenance (authority and uncertainty)")
    print("=" * 108)
    for module, (expr_x, expr_y, provenance, authority) in ENVELOPES.items():
        print(f"{provenance:11s} {module:12s} {eval_expr(expr_x):7.2f} x "
              f"{eval_expr(expr_y):7.2f} mm -> {authority}")
    for name, size, provenance, authority in (
        ("switch body", f"{val('switch_body_x'):.0f} x {val('switch_body_y'):.0f} x "
                       f"{val('switch_body_z'):.0f} mm", MEASURED, "user caliper, 13 Dec 2026"),
        ("LDR PCB plan", f"{val('ldr_mod_x'):.0f} x {val('ldr_mod_y'):.0f} mm", MEASURED,
         "user caliper, 13 Dec 2026"),
        ("magnet", f"{val('magnet_x'):.0f} x {val('magnet_y'):.0f} x "
                   f"{val('magnet_z'):.0f} mm", MEASURED, "user caliper, 13 Dec 2026"),
        ("keypad", f"{val('keypad_w'):.0f} x {val('keypad_d'):.0f} mm", USER_INPUT,
         "body versus button field, thickness and ribbon edge need measurement"),
        ("reed glass", f"d {val('reed_d'):.1f} mm, L {val('reed_length'):.0f} mm", ASSUMED,
         "measure fitted reed and lead bend"),
        ("evidence phone", f"{val('evidence_x'):.0f} x {val('evidence_y'):.0f} x "
                           f"{val('evidence_z'):.0f} mm", ASSUMED, "measure real evidence"),
        ("LED body/flange", "5.00 mm / unknown", ASSUMED, "measure body and flange"),
        ("USB plug/receptacle", f"{val('usb_plug_shell_w'):.2f} mm / "
                                f"{val('usb_receptacle_h'):.2f} mm", ASSUMED,
         "measure fitted cable and CH343 clone"),
    ):
        print(f"{provenance:11s} {name:22s} {size:28s} -> {authority}")


def main() -> None:
    audit_cradles()
    audit_slots()
    audit_wiring_paths()
    audit_wiring_deck()
    audit_printability()
    audit_provenance()

    failures = [item for item in results if item.status == FAIL]
    unverified = [item for item in results if item.status == UNVERIFIED]
    needs_info = [item for item in results if item.status == NEEDS_INFO]
    cad_pass = [item for item in results if item.status == CAD_PASS]

    print()
    print(f"CAD_PASS relationships : {len(cad_pass)}")
    print(f"UNVERIFIED items        : {len(unverified)}")
    print(f"NEEDS_INFO printability : {len(needs_info)}")
    print(f"HARD CAD FAILURES       : {len(failures)}")
    for item in failures:
        print(f"  FAIL {item.label}: {item.detail}")
    print("AUDIT COMPLETE: no blanket physical-fit PASS is claimed." if not failures else
          "AUDIT FAILED: hard CAD contradictions remain.")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
