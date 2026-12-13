# Lightweight enclosure acceptance specification — 26MSDFR022

## Grounded manufacturing inputs

- Printer: Creality Ender 3, Klipper, direct drive, 0.6 mm hardened nozzle. [src: CrackTheUncrackable/SUMMARY.md:5-12; docs/hardware/PRINTER_HARDWARE_REFERENCE.md:5-9]
- Orca printable area: 205 x 220 mm. [src: Orca user machine JSON, printable_area; CrackTheUncrackable/SUMMARY.md:52]
- Functional PLA process: 0.28 mm layer height, 0.6 mm line widths. [src: Orca user process functional_pla.json:23,26,58]
- Black PLA density recorded by Orca: 1.24 g/cm^3. [src: Temp/opencode/orca_slice_probe_datadir/plate_1.gcode:6856]
- Component envelopes, latch clearances and PCB clearances are inherited from custody_vault_snap.scad. Clone dimensions and physical fits remain UNVERIFIED until measured/coupon-tested.

## Required geometry

1. The outer lid shall contain no snap fingers or snap hooks. Two identical bayonet twist latches shall retain it. Each latch shall have a cross-pin, base entry slot and locking chamber; a smooth friction-only stem is not acceptable.
2. The base, lid, service deck, service cover and evidence tray shall use thin panels and/or ribs instead of the former full-thickness solid slabs.
3. Nominal extrusion-derived values shall be expressed as formulas: wall = 1 x 0.6 mm; reinforced rib = 3 x 0.6 mm; two-layer skin = 2 x 0.28 mm; three-layer panel = 3 x 0.28 mm; four-layer deck = 4 x 0.28 mm. These are CAD nominal values, not measured printed dimensions.
4. Reed pockets shall have local bosses deeper than the thin enclosure wall. Magnet cups shall leave a closed skin and shall not require the lid/cover panel itself to be 3 mm thick.
5. Two evidence microswitch bodies shall have separate pockets on opposite sides of the tray centreline. Either switch must be able to indicate evidence presence through the existing parallel GPIO7 circuit.
6. Existing PCB cradle envelopes and non-overlap rules shall be retained. PCB and slide fits remain coupon-validated assumptions.
7. The complete enclosure consists of base, outer lid, service deck, service cover, evidence tray and two twist latches. The fit coupon is not part of the assembled enclosure.
8. Every exported enclosure STL shall have zero degenerate triangles, zero non-manifold edges and positive signed volume.
9. Assembled solid-intersection exports shall have zero triangles/volume, excluding intentional seating contact. Required checks are lid/base, cover/lid, swivel/lid, latch/base, tray/base, deck/base and cover/base. A separate positive retention test shall lift the lid 1 mm against the locked bayonet handles and must produce a non-empty, positive-volume contact mesh.
10. Total enclosure STL solid volume shall be <= 80,000 mm^3. Conservative geometric mass bound: 80.0 cm^3 x 1.24 g/cm^3 = 99.2 g. This excludes purge, skirt and print failures and is not a substitute for an Orca slice. Current measured solid volume is 68,192.63 mm^3 (solid bound 84.56 g).
11. The final OrcaSlicer estimate for all enclosure parts shall be <= 100 g. If it exceeds 100 g, geometry shall be revised rather than hiding material by choosing an implausible infill setting. Current sliced masses: 74.96 g PLA trial, 66.28 g ABS `abs_functional`.
12. Every part, not only the lid, shall fit the 205 x 220 mm printable area. STL freshness shall be checked against the SCAD source before acceptance. Physical strength, bayonet torque, switch actuation, reed closure and fit remain UNVERIFIED until the coupon and assembly are printed and measured.
13. Material. PLA at nominal scale is the default path. ABS shall not be printed at nominal scale: 0.4-0.9 % shrinkage over the 166.2 mm base is 0.66-1.50 mm, larger than every designed clearance. ABS requires `shrink_coupon.stl` (100 x 60 x 10 mm) to be printed and measured; one scale factor derived as nominal/measured shall be applied to every enclosure part before slicing, and the mass budget re-verified. [src: CrackTheUncrackable/SUMMARY.md:23 (0.4-0.9 %); measurement procedure hardware/ABS_PRINT_GUIDE.md]
14. Keypad interface. The current 70 x 32 mm through-window is an inherited assumption, not a measured envelope. It is blocked by the service deck 0.30 mm behind it, and its lower 16.84 mm faces the power-bank compartment; a one-piece body cannot be inserted. The interface shall be re-derived from the measured pad (MEASUREMENT_TABLE.md rows 1-6). External mounting with a ribbon slot is the default candidate, subject to confirming the pad's backing; any internal mounting shall demonstrate a clear insertion path and a retention lip. `base.stl` shall not be released until this clause is satisfied. [src: hardware/INTERFACE_AUDIT.md F1; BREADBOARD.md:170,200-207]
