# Measurement table — evidence box v2

One caliper reading per row, in millimetres unless stated. Do not estimate or copy catalogue
values. A blank means **UNVERIFIED** and must not be turned into a PASS. The v2 box has no snap or
press fits, so there is no fit coupon: the printed-part rows in section D are checked on the
printed parts themselves. Every "model" value below is a constant in `hardware/evidence_box.scad`.

Session: date __________  filament __________  nozzle ______ mm  layer ______ mm
Bed ______ °C  hot-end ______ °C

## A. Keypad and ribbon — required before the lid is final

| # | Item | Model value | Measured (mm) | Pass / note |
|---:|---|---:|---:|---|
| 1 | Keypad sticker width | 76 (user input) | | record; distinguish body from button field |
| 2 | Keypad sticker depth | 69 (user input) | | record; distinguish body from button field |
| 3 | Keypad thickness | 1.6 assumed | | visual only; sits on the flat lid top |
| 4 | Ribbon width | 21 assumed; slot 30 | | record |
| 5 | Ribbon thickness | slot 4.0 | | record |
| 6 | Ribbon exit edge | rear modelled (`ribbon_side = "rear"`) | | **set front/rear**; front is `"front"` |
| 7 | Ribbon exit centre offset from box centre-line | 0 assumed (slot x 68..98) | | record signed offset |
| 8 | Ribbon reaches the ESP32 header pins without a PCB? | unknown | | yes/no; record if a controller PCB is in the way |

The keypad is a sticker on a flat lid — there is no aperture or bezel to fit. The only geometry
it drives is the **30 × 4 mm lid slot** (and the matching notches in both platforms and the ledge).
Rows 4–7 decide whether `ribbon_side` must be changed to `"front"` before slicing.

## B. Electronics bay

Bay clear height above the floor: **16.0 mm**. Switch pin tips hang to **14.2 mm above the floor**
inside the four cup footprints (x 14..38 and 128..152, y 13.5..22.5 and 63.5..72.5). Every module
must stay below 14.2 mm above the floor to be safe everywhere.

| # | Item | Model value | Measured (mm) | Pass / note |
|---:|---|---:|---:|---|
| 9 | Fitted ESP32-S3 board L × W | 25.4 × 62.74 reference | × | record the fitted clone |
| 10 | ESP32 USB-C edge | rear modelled | | record edge |
| 11 | USB-C receptacle centre height above PCB underside | 6.83 reference | | record |
| 12 | USB-C receptacle outer W × H | unverified | × | record |
| 13 | USB plug shell W × H | slot 12 × 7 at z 2.5..9.5 | × | record; plug must pass the rear slot |
| 14 | USB plug overmold / strain relief diameter | unverified | | record; sits outside the wall |
| 15 | Header + Dupont plug stack above the floor | 12.5 assumed; **max 14.2** | | record on the fitted board; sets the margin to the pin tips |
| 16 | microSD module L × W × H | 42 × 24 assumed | × × | record |
| 17 | microSD card-slot face | unknown | | record; keep it reachable with the platform lifted |
| 18 | microSD card protrusion when inserted | unknown | | record |
| 19 | DS3231 module L × W × H | 38 × 22 assumed | × × | record |
| 20 | DS3231 coin-cell / top-component height | unknown | | record against 14.2 mm limit |
| 21 | MPU6050 board L × W | 22 × 17 assumed | × | record |
| 22 | IMU chip face and axis directions | unknown | | mark box +X/+Y orientation on the floor plan |
| 23 | ESP32 header pin-tail length below PCB | 1.4 typical | | record; sits on tape/standoffs on the flat floor |

## C. Sensors, LEDs, switches and evidence

| # | Item | Model value | Measured (mm) | Pass / note |
|---:|---|---:|---:|---|
| 24 | LDR module PCB L × W | 31 × 14 measured | × | confirm the fitted module |
| 25 | LDR highest component below the tongue | **max 10.0** (12.0 at rest − 2.0 travel) | | record; module is glued under the 1.2 mm tongue |
| 26 | LDR sensor position on its PCB | unknown | | record offset from module edge; must see the 10 × 4 slot (x 54..64, y 3..7) |
| 27 | LDR photoresistor face direction | unknown | | record; firmware auto-detects light/dark direction |
| 28 | Reed glass length × diameter | 16 × 3.0 assumed | × | record; channel is 3.6 × 20 |
| 29 | Reed lead exit direction / bend allowance | channel open at both ends | | record; leads turn down at x = 162 |
| 30 | Magnet L × W × H | 20 × 5 × 2 measured | × × | pocket 5.6 × 20.6 × 2.2 |
| 31 | Reed closes at face-to-glass gap | 1.2 modelled | | largest gap that still closes (lid closed) |
| 32 | Reed opens at face-to-glass gap | 1.2 modelled | | smallest gap that still opens (lid lifted) |
| 33 | LED body diameter | 5.0 nominal; hole 5.1 | | record, both LEDs |
| 34 | LED flange diameter × thickness | 6.0 × 1.2; recess 6.0 × 1.0 | × | record |
| 35 | LED body length | boss 4.2 + lid 1.2 = 5.4 | | record; leads exit inside the boss |
| 36 | Switch body L × W × H | 21 × 6 × 10 measured | × × | confirm all four are the same type |
| 37 | Switch lever height above body | 2.0 assumed | | released; sets evidence-plate height |
| 38 | Switch terminal row / pitch | 9.5 pitch assumed; windows 4.4 × 4.0 | | record; orientation does not matter |
| 39 | Switch operating travel | ≤ 2.0 assumed (guide travel 2.0) | | press to actuation and to stop |
| 40 | Switch operating force | unverified | | record if a scale is available |
| 41 | Evidence object L × W × H | 155 × 75 × 16 assumed | × × | record actual envelope; sets plate height only, not plan |

Do not rely on catalogue pull-in curves for rows 31/32: test the actual reed and magnet and
record the largest closing gap and the smallest opening gap. The 1.2 mm model is an untested
midpoint; `reed_gap` in the SCAD is the one parameter to change.

## D. Printed-part acceptance (on the printed parts, no coupon)

| # | Check | Model value | Result |
|---:|---|---:|---|
| 42 | Base outer 166 × 86, height 58 | 166 × 86 × 58 | ______ × ______ × ______ |
| 43 | Lid lip enters base with play | 0.30 clearance per side | pass / bind / fail |
| 44 | Switch body sits in cup | 0.30 clearance per side | pass / bind / fail |
| 45 | Guide peg Ø4 enters Ø5.4 bore, drops 2.0 mm | peg 3.0 above plate, bore 3.0 | pass / bind / travel ____ |
| 46 | Evidence plate rests flat on all four levers | contact plane z = 30.4 | rock / no rock |
| 47 | Reed glass lies in 3.6 channel, glass 0.4 below wall tops | 3.6 × 20 channel, 4.0 tall | pass / bind |
| 48 | Magnet fits 5.6 × 20.6 × 2.2 pocket, face flush at z = 53.8 | 5.6 × 20.6 × 2.2 | pass / bind |
| 49 | USB-C plug enters rear slot | 12 × 7 at x centre 23.2, z 2.5..9.5 | pass / bind / fail |
| 50 | Ribbon passes lid slot and both plate notches | 30 × 4 lid, 30 × 7 plates | pass / bind |
| 51 | LED body enters Ø5.1 hole, flange sits in Ø6.0 recess | 5.1 / 6.0 × 1.0 | pass / bind |
| 52 | M3 × 6 screw drives into Ø2.5 × 5.0 pilot, lid clamps | 4.8 mm engagement | holds / spins / cracks |

Rows 42–52 are observations from printed ABS, not values inferred from the slicer. Printing
cannot certify ABS creep, light-tightness or the reed/magnet gap.

## E. Shrinkage and mass

Sliced masses are from `hardware/enclosure_abs_slice_results.json` (Orca, `abs_functional` +
`wol3d ABS`, 1.04 g/cm³). Record the weighed value; the target is 100 g or less **on paper**
until row 60 is weighed.

| # | Item | Sliced (g) | Weighed (g) | Note |
|---:|---|---:|---:|---|
| 53 | Printed length / width / height (outer) | 166.0 / 86.0 / 59.2 | | from row 42 + lid; shrinkage check |
| 54 | base | 54.380 (part 52.43 + brim 1.95) | | |
| 55 | lid_print | 22.120 (part 20.17 + brim 1.95) | | |
| 56 | switch_platform_print | 10.150 (part 8.19 + brim 1.96) | | |
| 57 | evidence_platform_print | 10.210 (part 8.25 + brim 1.96) | | |
| 58 | reed_holder_print | 0.960 (part 0.56 + brim 0.40) | | |
| 59 | **total as sliced (15 mm brim + skirt)** | **97.820** | | target ≤ 100.000 g |
| 60 | Total weighed on a scale | | | parts as printed |
| 61 | Five parts without brim/skirt | 89.59 | | re-summed from the G-code E moves |

Solid-volume bound: 91.079 cm³ × 1.04 g/cm³ = 94.72 g. The sliced total is higher only because
the live `abs_functional` preset adds a **15 mm outer brim** and a 2-loop skirt (8.22 g across the
five plates; `brim_type = outer_only`, `brim_width = 15`). Whether the brim prints is the measured
total; the part-only figure (89.59 g) is what the parts weigh without it.
