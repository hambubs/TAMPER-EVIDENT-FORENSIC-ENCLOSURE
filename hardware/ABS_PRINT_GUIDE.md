# Printing the enclosure in ABS — 26MSDFR022

Grounded in the live Orca profiles and the measured printer state. Anything not measured is marked
**UNVERIFIED**. Do not treat the ABS mass as a weighed result.

## 1. What changes versus PLA

| Item | PLA trial | ABS (`abs_functional` + `wol3d ABS`) | Source |
|---|---:|---:|---|
| Sliced mass, all parts + 2 latches | 74.96 g | **66.28 g** | Orca slice, 11 Dec 2026 |
| Layer height | 0.28 mm | 0.20 mm | Orca profile dump |
| Walls | 2 | 4 | Orca profile dump |
| Sparse infill | 5 % gyroid | 25 % gyroid | Orca profile dump |
| Nozzle / first layer | 220 / 225 °C | **250 / 255 °C** | `wol3d ABS.json` |
| Bed | 60 °C | **100 °C** | `wol3d ABS.json` |
| Part fan | 35 % min | **0 %** (30 % overhang only) | `wol3d ABS.json` |
| Density | 1.24 g/cm³ | **1.04 g/cm³** | `wol3d ABS.json` |
| Flow ratio | 0.98 | **0.926** (provenance UNVERIFIED) | `SUMMARY.md:18` |
| Brim | none | **auto, 12 mm, 0.4 mm gap** | `abs_functional`, `abs_standard` |

Sliced mass scales with density and flow; it is not a measurement. A printed part may differ by a few
percent from the slicer estimate.

## 2. Non-negotiable prerequisites

1. **Dry the filament: 80 °C for 4–6 h.** The bed-drying trick cannot do this — bed air caps near
   70 °C and the magnetic sheet must stay ≤70–80 °C. Use a filament dryer or an oven.
   [src: `SUMMARY.md:22`, `docs/hardware/FILAMENT_DRYING.md`]
2. **Chamber soak: bed 100 °C, door fully closed, 30–45 min before starting.** Measured chamber
   proxy reached 45.37 °C only after ~40–45 min; the 45–50 °C band is the ABS target.
   [src: `SUMMARY.md:21`]
3. **Hotend rating.** 250 °C sustained requires an all-metal hotend. A PTFE-lined hotend degrades
   near 250 °C. The repo does not record which hotend is fitted — **UNVERIFIED, check before printing.**
   If it is PTFE-lined, cap at 240 °C and accept lower layer strength, or print in PLA.
4. **Ventilation.** ABS emits styrene fumes. Print in a ventilated room, never in a bedroom.

## 3. Shrinkage: measure, do not guess

ABS shrinks 0.4–0.9 % [src: `SUMMARY.md:23` citing `material-abs.md:19`]. On the 166.2 mm base that
is **0.66–1.50 mm**, which is larger than every designed clearance (0.30–0.40 mm).

Procedure:

1. Print `light_stl/shrink_coupon.stl` with the exact ABS profile you will use.
2. Measure with calipers, jaws on the flat end faces:
   - X gauge: nominal **100.00 mm**
   - Y gauge: nominal **60.00 mm**
   - Z tower: nominal **10.00 mm**
3. Compute `S = nominal / measured` per axis.
4. In Orca, select **all** enclosure parts and set scale to `S × 100 %`. Scale X, Y and Z
   separately if they differ by more than 0.1 %.
5. Re-slice. The parts must all use the same scale or the bayonet will not align.

Worked example: measured X = 99.30 mm → S = 100/99.30 = **1.00705** → scale **100.705 %**.
That is a 0.70 % shrink, inside the documented 0.4–0.9 % band.

## 4. Warp risk on the thin panels

The lid and service cover are **0.56 mm** skins. At 0.20 mm layers that is three layers, and a
173 × 157 mm three-layer ABS plate is the most warp-prone part in the set. This is a material/geometry
mismatch, not a slicer setting.

- Print the **fit coupon and shrink coupon first**. If the coupon's 0.56 mm magnet-cup floor lifts at
  the corners, the lid will lift worse.
- Keep the door closed for the whole print and let the part cool **inside** the enclosure to below
  ~40 °C before removing it. Opening the door hot is the usual cause of corner lift.
- Brim is 12 mm with a 0.4 mm gap, so it detaches without welding to the part.

If the lid warps anyway, the defensible options are: print the enclosure in PLA (Tg ≈ 60 °C is
adequate indoors and the fit is already verified), or commission a thickened ABS variant
(lid/cover ≈ 1.4 mm) and re-run the collision and mass checks. Do not silently scale Z to hide warp.

## 5. Print order

Items 1–2 are print-safe now. **Item 3 is blocked** by the keypad interface (`INTERFACE_AUDIT.md`
F1): the 70 × 32 mm opening is an assumption and the service deck sits 0.30 mm behind it. Do not
print the base until the pad is measured and the ribbon slot is modelled.

1. `shrink_coupon.stl` — measure, compute S.
2. `fit_coupon.stl` — bayonet bore + entry slot + locking chamber, PCB entry, switch pocket, magnet cup.
3. `base.stl` (29.09 g ABS at nominal scale).
4. `outer_lid.stl` (20.16 g).
5. `service_deck.stl` (7.22 g).
6. `service_cover.stl` (6.43 g).
7. `evidence_tray.stl` (2.74 g).
8. `twist_latch.stl` **× 2** (0.32 g each). Printed handle-down, the 3 mm cross-pin is a 5 mm cantilever at z ≈ 9.4 mm; enable supports under the pin or print the latch on its side, and inspect the pin for droop before using it in the coupon.

Total **66.28 g** at nominal scale; ≈ **67.9 g** after a 0.8 % uniform scale (volume × S³).

## 6. Acceptance after printing

| Check | Pass condition |
|---|---|
| Coupon X/Y/Z | measured values give one consistent scale |
| Bayonet | latch inserts, turns ~90°, locks; no force fit |
| Lid lift | locked latches prevent lift until rotated open |
| PCB cradle | ESP32 sits without rocking; 90° entry relief clears corners |
| Reed pockets | 3 mm reed slides in; magnet closes it through the wall |
| Switch pockets | roller switch actuates over its full travel |
| Base flatness | no corner lift above 0.5 mm on a straight edge (ABS warp check) |

Any failure is a measurement, not an opinion: record the number before changing the model.
