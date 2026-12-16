# Measurement table — fill this in, one number per row

Print `shrink_coupon.stl` and `fit_coupon.stl` first, then measure with calipers (0.01 mm
resolution). Do not estimate or copy catalogue values. Every blank row keeps that interface
UNVERIFIED. **Do not print `base.stl` until section A and the mounting decision are complete** —
the current keypad opening is blocked by the service deck (`INTERFACE_AUDIT.md` F1).

Session: date __________  filament __________  nozzle ______ °C  bed ______ °C

## A. Keypad — measure before printing `base.stl`

| # | Item | Current assumption | Measured (mm) | Pass rule |
|---:|---|---:|---:|---|
| 1 | Keypad body width | 70.0 | | > 0 |
| 2 | Keypad body height | 32.0 | | > 0 |
| 3 | Button-field width (outer buttons) | — | | record |
| 4 | Button-field height (outer buttons) | — | | record |
| 5 | Keypad body thickness | — | | record |
| 6 | Ribbon exit edge and width | — | | record |

Rule: the wall needs a **ribbon slot, not a 70 × 32 window**. Set the slot size/position from rows
5–6; set any bezel opening to the button field + 1.0 mm total. The current 70 × 32 cut is blocked
by the service deck sitting 0.30 mm behind it (`INTERFACE_AUDIT.md` F1), and its lower half faces
the power-bank compartment.

Mounting decision (circle one): **external adhesive + ribbon slot** / **internal bezel**.
Internal mounting is currently impossible: the deck leaves 0.30 mm of insertion depth.

## B. Board and card access

| # | Item | Current assumption | Measured (mm) | Pass rule |
|---:|---|---:|---:|---|
| 7 | ESP32 length × width | 62.74 × 25.40 | × | matches Espressif drawing |
| 8 | USB-C port: which short edge | unknown | | record edge |
| 9 | USB-C port centre height above board underside | — | | > 0 |
| 10 | SD module body L × W × H | 42 × 24 × ? | × × | defines cradle and access |
| 11 | Card-slot face and centre distance from module edge | — | | record face + distance |
| 12 | Card protrusion when inserted | — | | record |
| 13 | Power bank L × W × H | 105 × 55 × 25 | × × | ≤ 165 × 61 × 27.0 (under-deck height 27.0) |

## C. Magnets, reeds, switches

| # | Item | Current assumption | Measured (mm) | Pass rule |
|---:|---|---:|---:|---|
| 14 | Reed length × diameter | 16 × 3.0 | × | fits 16.4 × 3.4 pocket |
| 15 | Magnet L × W × H | 20 × 5 × 2 | ✓ ✓ | fits 5.6 × 20.6 × 2.2 pocket |
| 16 | Largest gap at which the reed still closes | — | | ≥ 0.74 (service) |
| 17 | Switch body L × W × H / pin length | 21 × 6 × 10 / 3 | ✓ body | fits 21.6 × 6.6 × 10 body; 3 mm pins pass through plate |
| 18 | Lever travel: released / actuated height | — | / | actuates before tray bottoms out |

Test 16 with the actual reed and magnet, not a datasheet. Test 18 by pressing the lever with
the tray inverted under light finger load.

## D. ABS shrinkage (PLA: leave blank)

| # | Item | Nominal | Measured (mm) | Scale |
|---:|---|---:|---:|---:|
| 19 | Shrink coupon X | 100.00 | | 100.00 / measured |
| 20 | Shrink coupon Y | 60.00 | | 60.00 / measured |
| 21 | Shrink coupon Z | 10.00 | | 10.00 / measured |

Pass: 0.991 ≤ S ≤ 1.010 (0.4–0.9 % documented band). Apply one S to every part; never scale
only the lid or only the base.

## E. Printed mass

| # | Part | Slicer PLA | Slicer ABS | Printed (g) | Pass |
|---:|---|---:|---:|---:|---|
| 22 | base | 32.87 | 29.09 | | ≤ 45 |
| 23 | outer_lid | 21.65 | 20.16 | | ≤ 30 |
| 24 | service_deck | 9.23 | 7.22 | | ≤ 15 |
| 25 | service_cover | 6.91 | 6.43 | | ≤ 12 |
| 26 | evidence_tray | 3.54 | 2.74 | | ≤ 8 |
| 27 | twist_latch, each | 0.38 | 0.32 | | ≤ 2 |
| 28 | **Total, two latches** | **74.96** | **66.28** | | **≤ 100** |

Pass rule per row is a sanity bound, not a specification; the total ≤ 100 g is the requirement.
A row far outside its bound indicates a slicer/profile error or wet filament.

## F. Mechanical function

| # | Test | Pass condition | Result |
|---:|---|---|---|
| 29 | Bayonet insertion and 90° turn (use `fit_coupon.stl` part A: bore + entry slot + chamber) | inserts by hand, turns 90°, cross-pin captured under the chamber roof, resists lift | |
| 30 | Lid lift with both latches locked | no lift; must rotate to open | |
| 31 | Reed gap, front, assembled | 0.60 mm design; reed closes | |
| 32 | Reed gap, service cover, assembled | 0.74 mm design; reed closes | |
| 33 | Base flatness after cooling | ≤ 0.5 mm corner lift on a straight edge | |
| 34 | PCB seat | no rock; corners clear 2 mm reliefs | |
| 35 | Evidence switch actuation | either roller pressed → GPIO7 LOW | |

Record the number, not "OK", wherever a number applies. A failed row is a measurement to act on,
not a reason to change several parameters at once.
