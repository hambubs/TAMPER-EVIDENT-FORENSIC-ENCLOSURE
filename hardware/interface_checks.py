"""Interface audit for the lightweight enclosure, computed from the SCAD parameters.

No printer required. Every value below is derived from a named SCAD parameter, so the
output goes stale only when the SCAD changes. Facts that depend on a purchased part
(keypad body, card-slot position, USB port orientation) cannot be derived and are
reported as BLOCKED, never as pass.
"""
from pathlib import Path
import math
import re

SCAD = Path(__file__).parent / "custody_vault_light.scad"
TEXT = SCAD.read_text(encoding="utf-8")
ASSIGN = re.compile(r"^([a-z_][a-z0-9_]*)\s*=\s*([^;]+);", re.M)


def resolve():
    """Evaluate the SCAD parameter block's simple arithmetic, in dependency order."""
    pending = {m.group(1): m.group(2).strip() for m in ASSIGN.finditer(TEXT)}
    resolved = {}
    for _ in range(len(pending) + 1):
        progress = False
        for name, raw in list(pending.items()):
            try:
                resolved[name] = eval(raw, {"__builtins__": {}}, resolved)  # noqa: S307
            except (NameError, TypeError, SyntaxError):
                continue
            if isinstance(resolved[name], (int, float)):
                del pending[name]
                progress = True
            else:
                del resolved[name]
        if not pending or not progress:
            break
    return resolved


VALUES = resolve()


def value(name):
    assert name in VALUES, f"Parameter not resolvable as a number: {name}"
    return float(VALUES[name])


def main():
    wall = value("wall")
    rib = value("rib")
    base_h = value("base_h")
    outer_x = value("outer_x")
    outer_y = value("outer_y")
    inner_x = value("inner_x")
    evidence_inner_y = value("evidence_inner_y")
    keypad_x = value("keypad_cut_x")
    keypad_z = value("keypad_cut_z")
    latch_boss_d = value("latch_boss_d")
    reed_length = value("reed_length")
    reed_d = value("reed_diameter")
    reed_fit = value("reed_fit_clearance")
    magnet_x = value("magnet_x")
    magnet_y = value("magnet_y")
    magnet_z = value("magnet_z")
    wire_channel = value("wire_channel")
    lid_overhang = value("lid_overhang")
    twist_clear_d = value("twist_lid_stem_clear_d")
    cover_t = value("service_cover_t")
    slide = value("slide_clearance")
    service_y0 = value("service_y0")
    service_inner_y = value("service_inner_y")
    service_reed_offset = value("service_reed_offset")
    service_deck_z = value("service_deck_z")
    deck_t = value("deck_t")
    powerbank_z = value("powerbank_z")
    floor_t = value("floor_t")
    cover_bottom_z = value("cover_bottom_z")
    front_reed_center_y = value("front_reed_center_y")
    front_reed_depth = value("front_reed_depth")
    service_reed_depth = value("service_reed_depth")

    # Keypad opening, from base(): x centred, z spans base_h/2 +/- keypad_cut_z/2.
    open_x0 = outer_x / 2 - keypad_x / 2
    open_x1 = outer_x / 2 + keypad_x / 2
    open_z0 = base_h / 2 - keypad_z / 2
    open_z1 = base_h / 2 + keypad_z / 2

    # The documented pad is a 4x4 membrane keypad mounted rotated; the used band is
    # 3 rows x 4 columns (BREADBOARD.md:170 and :200-207). Its body is not measured.
    # The service deck runs behind the opening, so compute the clear insertion depth.
    deck_rear_y = service_y0 + slide + (service_inner_y - 2 * slide)
    wall_inner_y = outer_y - wall
    keypad_clear_depth = wall_inner_y - deck_rear_y
    deck_z0 = service_deck_z
    deck_z1 = service_deck_z + deck_t
    deck_behind_opening = deck_z0 < open_z1 and deck_z1 > open_z0
    powerbank_top_z = floor_t + powerbank_z

    # Rear latch site: second entry in latch_sites = [outer_x/2 - 55, outer_y - wall/2].
    latch_x = outer_x / 2 - 55
    latch_radius = latch_boss_d / 2
    keypad_to_latch = open_x0 - (latch_x + latch_radius)

    # Rear-wall LED apertures use d=5.3 at x=14 and x=outer_x-14.
    led_d = 5.3
    led_clear_left = open_x0 - (14 + led_d / 2)
    led_clear_right = (outer_x - 14 - led_d / 2) - open_x1

    # Front reed/magnet: magnet hangs from the lid plate, reed channel top at
    # base_h - 7 + reed_diameter + reed_fit_clearance.
    reed_top = base_h - 7 + reed_d + reed_fit
    magnet_bottom = base_h - magnet_z
    reed_gap = magnet_bottom - reed_top
    front_reed_y0 = wall
    front_reed_y1 = wall + front_reed_depth - wall + 0.1
    front_magnet_y0 = front_reed_center_y - magnet_y / 2
    front_magnet_y1 = front_reed_center_y + magnet_y / 2
    front_overlap = min(front_reed_y1, front_magnet_y1) - max(front_reed_y0, front_magnet_y0)

    # Service reed/magnet: cover magnet hangs from the cover plate at cover_bottom_z.
    service_reed_top = base_h - service_reed_offset + reed_d + reed_fit
    service_magnet_bottom = cover_bottom_z - magnet_z
    service_gap = service_magnet_bottom - service_reed_top
    service_magnet_center_y = (service_y0 + slide) + ((service_inner_y - 2 * slide) - 2 - magnet_y / 2)
    service_magnet_y0 = service_magnet_center_y - magnet_y / 2
    service_magnet_y1 = service_magnet_center_y + magnet_y / 2
    service_reed_y0 = outer_y - service_reed_depth - 0.1
    service_reed_y1 = service_reed_y0 + service_reed_depth - wall + 0.2
    service_overlap = min(service_reed_y1, service_magnet_y1) - max(service_reed_y0, service_magnet_y0)

    # Lid keyhole edge margin: assert wall/2 + lid_overhang >= clear_d/2 + wall.
    keyhole_margin = (wall / 2 + lid_overhang) - (twist_clear_d / 2 + wall)

    # Wiring: only power pair + service reed pair cross the divider.
    crossing_wires = 4
    wire_od = 1.4  # 24 AWG with insulation, typical; UNVERIFIED for the user's wire
    bundle_area = crossing_wires * math.pi * (wire_od / 2) ** 2
    channel_area = wire_channel ** 2

    checks = [
        ("keypad opening clear of rear latch boss", keypad_to_latch, 0.5),
        ("keypad opening clear of left LED aperture", led_clear_left, 0.5),
        ("keypad opening clear of right LED aperture", led_clear_right, 0.5),
        ("front reed-to-magnet vertical gap", reed_gap, 0.1),
        ("service reed-to-magnet vertical gap", service_gap, 0.1),
        ("front magnet/reed Y overlap", front_overlap, 1.0),
        ("service magnet/reed Y overlap", service_overlap, 1.0),
        ("lid keyhole edge margin", keyhole_margin, 0.0),
        ("wire channel area / 4-wire bundle", channel_area / bundle_area, 2.0),
    ]

    blocked = []
    if deck_behind_opening and keypad_clear_depth < 5.0:
        blocked.append(
            f"keypad through-mount: deck z {deck_z0:.2f}..{deck_z1:.2f} sits "
            f"{keypad_clear_depth:.2f} mm behind the {keypad_x:.1f} x {keypad_z:.1f} opening; "
            f"a body inserted from outside cannot enter. Only the upper "
            f"{open_z1 - deck_z1:.2f} mm band is deck-free for a ribbon. "
            f"Required body depth = measured thickness."
        )
    blocked.append(
        "keypad envelope: documented part is a 4x4 membrane pad, rotated, used band 3x4; "
        "body and button field are not in the repo. 70 x 32 mm is an assumption."
    )
    blocked.append(
        "USB-C and microSD: no wall opening. Access requires lid + service cover removal and "
        "lifting the board out of the cradle; port edge and height are unmeasured."
    )
    blocked.append(
        f"power-bank compartment: z {floor_t:.2f}..{powerbank_top_z:.2f} lies behind the lower "
        f"{powerbank_top_z - open_z0:.2f} mm of the keypad opening; power-bank Y position is free."
    )
    blocked.append(
        "magnet pull-in distance, switch lever travel, printed mass and ABS shrinkage require "
        "the loose parts, a scale and the shrink coupon."
    )

    print(f"outer_x={outer_x:.2f} outer_y={outer_y:.2f} inner_x={inner_x:.2f} "
          f"evidence_inner_y={evidence_inner_y:.2f} base_h={base_h:.2f}")
    print(f"keypad opening: x {open_x0:.2f}..{open_x1:.2f} ({keypad_x:.2f} wide), "
          f"z {open_z0:.2f}..{open_z1:.2f} ({keypad_z:.2f} tall)")
    print(f"keypad clear depth behind wall: {keypad_clear_depth:.2f} mm "
          f"(deck rear y={deck_rear_y:.2f}, wall inner y={wall_inner_y:.2f})")
    print(f"rear latch centre x={latch_x:.2f}, boss radius={latch_radius:.2f}, "
          f"clearance to opening={keypad_to_latch:.2f} mm")
    print(f"front reed top z={reed_top:.2f}, magnet bottom z={magnet_bottom:.2f}, "
          f"gap={reed_gap:.2f} mm, Y overlap={front_overlap:.2f} mm")
    print(f"service reed top z={service_reed_top:.2f}, magnet bottom z={service_magnet_bottom:.2f}, "
          f"gap={service_gap:.2f} mm, Y overlap={service_overlap:.2f} mm")
    print(f"wire channel {wire_channel:.1f} x {wire_channel:.1f} = {channel_area:.1f} mm^2, "
          f"{crossing_wires} wires at {wire_od} mm OD = {bundle_area:.2f} mm^2")
    print(f"service cover thickness={cover_t:.2f} mm")
    print()
    failed = 0
    for label, actual, required in checks:
        ok = actual >= required
        failed += 0 if ok else 1
        print(f"{'PASS' if ok else 'FAIL'}  {label:<44} actual={actual:8.2f} required>={required:6.2f}")
    print()
    for item in blocked:
        print(f"BLOCKED  {item}")
    print()
    print(f"{len(checks) - failed}/{len(checks)} derived checks pass; {len(blocked)} interface(s) blocked on measurement.")
    if failed:
        raise SystemExit(f"{failed} interface check(s) failed")


if __name__ == "__main__":
    main()
