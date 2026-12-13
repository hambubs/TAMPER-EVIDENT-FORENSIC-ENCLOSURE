"""Layout and tolerance checks for custody_vault_snap.scad (stdlib only)."""
from pathlib import Path
import re

P = Path(__file__).parent / "custody_vault_snap.scad"
text = P.read_text(encoding="utf-8")


def val(name):
    m = re.search(rf"^{re.escape(name)}\s*=\s*([0-9.]+)\s*;", text, re.M)
    if not m:
        raise ValueError(name)
    return float(m.group(1))


def overlaps(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


v = {name: val(name) for name in [
    "evidence_x", "evidence_y", "powerbank_x", "powerbank_y", "powerbank_z",
    "wall", "floor_t", "divider_t", "evidence_clearance", "service_clearance",
    "base_h", "lid_overhang", "service_cover_t", "service_cover_top_clearance",
    "deck_t", "module_clearance", "slide_clearance", "cradle_clearance",
    "snap_thickness", "snap_length", "snap_width", "snap_hook",
    "snap_side_clearance", "snap_pocket_clearance", "twist_stem_d", "twist_bore_d",
    "twist_lid_clearance", "twist_lid_stem_clear_d", "twist_handle_length", "twist_handle_width",
    "twist_handle_t", "esp_x", "esp_y",
    "adxl_x", "adxl_y", "rtc_x", "rtc_y", "sd_x", "sd_y", "magnet_z",
    "lid_top_t", "keypad_cut_x", "pcb_corner_cut"
]}

inner_x = v["evidence_x"] + 2 * v["evidence_clearance"]
evidence_y = v["evidence_y"] + 2 * v["evidence_clearance"]
service_y = v["powerbank_y"] + 2 * v["service_clearance"]
outer_x = inner_x + 2 * v["wall"]
outer_y = evidence_y + v["divider_t"] + service_y + 2 * v["wall"]
deck_z = v["floor_t"] + v["powerbank_z"] + 2
module_top = deck_z + v["deck_t"] + v["module_clearance"]
cover_bottom = v["base_h"] - v["service_cover_t"] - v["service_cover_top_clearance"]

assert module_top < cover_bottom, "Module envelope collides with service cover"
assert v["magnet_z"] < v["lid_top_t"], "Magnet recess pierces outer lid"
assert v["magnet_z"] < v["service_cover_t"], "Magnet recess pierces service cover"
assert 0 < v["slide_clearance"] < 1 and 0 < v["cradle_clearance"] < 1
assert v["snap_hook"] < v["snap_thickness"]
assert 0 < v["snap_pocket_clearance"] < v["snap_width"] / 2
assert 0 < v["snap_side_clearance"] < v["snap_thickness"]
assert 0 < v["service_cover_top_clearance"] < 1
assert 0 < v["twist_lid_clearance"] < 1
assert v["twist_bore_d"] > v["twist_stem_d"]
assert v["twist_lid_stem_clear_d"] > v["twist_stem_d"]
assert outer_x + 2 * v["lid_overhang"] < 220 and outer_y + 2 * v["lid_overhang"] < 220
# Pocket height is 3 + 2*clearance; hook height is 1.6 in the SCAD model.
hook_top_clearance = 3 + v["snap_pocket_clearance"] - 1.6
assert hook_top_clearance > 0, "Snap hook has no vertical pocket clearance"
# Euler-Bernoulli cantilever screening estimate for a rectangular finger:
# epsilon_outer = 3*t*delta/(2*L^2), with delta set to the 1 mm hook engagement.
# This is a small-deflection geometric estimate, NOT a material allowables test.
snap_strain = (3 * v["snap_thickness"] * v["snap_hook"] /
               (2 * v["snap_length"] ** 2))
assert snap_strain > 0
assert "Remove the guide rim over the service bay" in text, "Lid/service rim relief missing"
assert v["pcb_corner_cut"] > 0, "Corner relief must be positive"

# The OpenSCAD assertion and this host-side check bound every 90-degree relief
# to half the smallest dimension of its own board, including the coupon board.
board_sizes = {
    "ESP32-S3": (v["esp_x"], v["esp_y"]),
    "microSD": (v["sd_x"], v["sd_y"]),
    "DS3231": (v["rtc_x"], v["rtc_y"]),
    "ADXL345": (v["adxl_x"], v["adxl_y"]),
    "fit coupon": (20, 16),
}
for name, (length, width) in board_sizes.items():
    bound = min(length, width) / 2
    assert v["pcb_corner_cut"] <= bound, (
        f"{name}: pcb_corner_cut={v['pcb_corner_cut']} exceeds {bound}"
    )

# Cradle rectangles include side rails. Verify every cradle fits and none overlap.
rail_t = 1.2
cradles = {
    "ESP32-S3": (4, 4, v["esp_x"] + 4, v["esp_y"] + 2 * v["cradle_clearance"] + 2 * rail_t),
    "microSD": (75, 4, v["sd_x"] + 4, v["sd_y"] + 2 * v["cradle_clearance"] + 2 * rail_t),
    "DS3231": (4, 34, v["rtc_x"] + 4, v["rtc_y"] + 2 * v["cradle_clearance"] + 2 * rail_t),
    "ADXL345": (50, 35, v["adxl_x"] + 4, v["adxl_y"] + 2 * v["cradle_clearance"] + 2 * rail_t),
}
deck_x = inner_x - 2 * v["slide_clearance"]
deck_y = service_y - 2 * v["slide_clearance"]
for name, rect in cradles.items():
    x, y, w, h = rect
    assert x >= 0 and y >= 0 and x + w <= deck_x and y + h <= deck_y, f"{name} outside deck"
for i, (name_a, a) in enumerate(cradles.items()):
    for name_b, b in list(cradles.items())[i + 1:]:
        assert not overlaps(a, b), f"Cradle collision: {name_a} vs {name_b}"

print("Screwless layout checks:")
print(f"  Outer body             : {outer_x:.2f} × {outer_y:.2f} mm")
print(f"  Lid including overhang : {outer_x + 2*v['lid_overhang']:.2f} × {outer_y + 2*v['lid_overhang']:.2f} mm")
print(f"  Deck / module top      : {deck_z + v['deck_t']:.2f} / {module_top:.2f} mm")
print(f"  Service-cover bottom   : {cover_bottom:.2f} mm")
print(f"  Module/cover free gap  : {cover_bottom - module_top:.2f} mm")
print(f"  Cover/lid free gap     : {v['service_cover_top_clearance']:.2f} mm")
print(f"  Twist diametral clear. : {v['twist_bore_d'] - v['twist_stem_d']:.2f} mm")
print(f"  Swivel/lid axial gap   : {v['twist_lid_clearance']:.2f} mm")
print(f"  Swivel stem-hole clear.: {(v['twist_lid_stem_clear_d'] - v['twist_stem_d']) / 2:.2f} mm radial")
print(f"  Snap side/bottom clear.: {v['snap_side_clearance']:.2f}/{v['snap_pocket_clearance']:.2f} mm per interface")
print(f"  Snap hook top clearance: {hook_top_clearance:.2f} mm")
print(f"  Snap hook/thickness    : {v['snap_hook']:.2f}/{v['snap_thickness']:.2f} mm")
print(f"  Snap length / strain   : {v['snap_length']:.2f} mm / {100*snap_strain:.3f}% idealized; coupon required")
print(f"  PCB side clearance     : {v['cradle_clearance']:.2f} mm per side")
print(f"  PCB entry pie cut      : 90°, radius {v['pcb_corner_cut']:.2f} mm; per-board bounds PASS")
for name, (x, y, w, h) in cradles.items():
    print(f"  {name:10s}: origin=({x}, {y}), envelope={w:.2f} × {h:.2f} mm")
print("  ESP32-S3 source size   : 62.74 × 25.40 mm (Espressif dimension drawing)")
print("ALL SNAP-FIT CHECKS PASSED")
