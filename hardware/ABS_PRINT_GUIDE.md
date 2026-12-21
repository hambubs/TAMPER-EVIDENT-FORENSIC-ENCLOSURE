# Printing the enclosure in ABS — 26MSDFR022

This public repository contains the enclosure report and PNG views, not CAD or STL files.
The values below are historical design/slicing estimates; they are not approved for printing
until the real switches, keypad, modules and printer are measured and a hinge/coupon is tested.

## 1. Historical planned parts

| Planned part | Sliced estimate (g) | Estimated time | Intended orientation |
|---|---:|---|---|
| base | 54.380 | 3 h 07 m | open side up |
| lid | 22.120 | 1 h 24 m | top face down, bosses up |
| switch platform | 10.150 | 1 h 01 m | pegs up |
| evidence platform | 10.210 | 1 h 01 m | underside up, tubes up |
| reed holder | 0.960 | 7 m | channel open up |
| **total** | **97.820** | ≈ 6 h 41 m | |

The earlier Orca estimate used 15 mm outer brim and 2-loop skirt. The estimate is retained as
project history; the repository does not include the G-code or STL source for re-slicing.

## 2. Historical process settings

| Setting | Value |
|---|---|
| Nozzle / first layer | 260 °C / 265 °C |
| Bed (first layer) | 110 °C |
| Layer height | 0.24 mm |
| Line width | 0.6 mm |
| Wall loops | 5 |
| Sparse infill | 35 % gyroid |
| Top / bottom shells | 5 / 4 layers |
| Support | off |
| Skirt / brim | 2 loops / 15 mm outer-only |

These values came from a live printer preset and are UNVERIFIED for another printer or filament
batch. Do not reuse them as a build instruction without measuring the actual bed, nozzle, filament
and shrinkage.

## 3. Part-first build plan

- First print a coupon of the hinge, screw boss or lid interface — not the full box.
- The hinge coupon should test pin clearance, axial play and repeated-cycle strength.
- Measure the real switch body, lever, terminal pitch and operating travel before sizing cups.
- Measure the real keypad/ribbon and module heights before fixing box bay height.
- Print the base only after those measurements.
- Add the lid, plate and reed holder only after the base and measured assemblies fit.

## 4. What this document does not prove

Sliced mass is not weighed mass. A slicer cannot certify fit, strength, creep or light-tightness.
Physical print, screw retention, hinge life and reed/magnet gap remain UNVERIFIED.
