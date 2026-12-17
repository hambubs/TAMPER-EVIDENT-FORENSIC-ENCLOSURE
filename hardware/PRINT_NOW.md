# PRINT NOW — current compact evidence enclosure

Use only these current G-code files. No adhesion-test coupons are required for this build.

- Material/profile: `wol3d ABS` / `abs_functional`
- Nozzle: **0.6 mm**; layer height: **0.24 mm**
- Sliced ABS total: **92.920 g** (Orca filament used, brim included)
- This is not a weighed mass. Physical fit and light sealing remain unverified.

## Print order and exact files

1. **`simple_abs_slice/base/plate_1.gcode`** — 47.910 g
2. **`simple_abs_slice/platform_print/plate_1.gcode`** — 14.400 g
3. **`simple_abs_slice/lid_print/plate_1.gcode`** — 17.750 g
4. **`simple_abs_slice/keypad_backer/plate_1.gcode`** — 6.790 g
5. **`simple_abs_slice/keypad_bezel/plate_1.gcode`** — 2.810 g
6. **`simple_abs_slice/reed_bracket_print/plate_1.gcode`** — 1.650 g
7. **`simple_abs_slice/ldr_tray_print/plate_1.gcode`** — 1.610 g

## After printing — physical acceptance checks

1. Weigh each printed part and the complete assembled enclosure; sliced mass is only an estimate.
2. Fit the lid lip and both clips without forcing. Measure engagement and note any crack or warp.
3. Confirm the measured switch bodies (21 × 6 × 10 mm) and 3 mm terminals seat in the towers,
   and that each lever actuates its own independent corner input.
4. Verify the 20 × 5 × 2 mm magnet pocket and reed closure at the modelled 1.2 mm gap.
5. Fit the measured 31 × 14 mm LDR module and verify the USB-C plug reaches the receptacle.
6. Close the box and inspect the lid seam, LED holes and USB inlet for light leaks before
   recording final LDR dark/bright calibration values.
7. Complete every light-seal step in `LIGHT_SEAL_KIT.md`. The printed parts are not light-tight
   without physical sealing, and `LIGHT_SEAL_AUDIT.md` lists every open path.

Full SHA-256 hashes are in `PRINT_MANIFEST.json`.
