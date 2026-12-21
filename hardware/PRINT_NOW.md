# PRINT NOW — current compact evidence enclosure

Use only these current G-code files. **Print the interface coupon first**; the
full enclosure is not a fit or latch-strength test.

- Material/profile: `wol3d ABS` / `abs_functional`
- Nozzle: **0.6 mm**; layer height: **0.24 mm**
- Sliced ABS enclosure total: **93.780 g** (brim included)
- Interface coupon total: **18.000 g** (excluded from enclosure mass)
- These are slicer estimates, not weighed masses. Physical fit and light sealing remain unverified.

## 1. Interface coupon — print and test first

1. **`simple_abs_slice/coupon_base/plate_1.gcode`** — 12.490 g
2. **`simple_abs_slice/coupon_lid_print/plate_1.gcode`** — 5.510 g

Before printing the enclosure, verify the coupon lid seats, the clip catches the
rib without forcing, the USB opening admits the actual plug, and repeated latch
cycles produce no root crack or delamination.

## 2. Enclosure — print only after the coupon passes

1. **`simple_abs_slice/base/plate_1.gcode`** — 47.950 g
2. **`simple_abs_slice/platform_print/plate_1.gcode`** — 14.400 g
3. **`simple_abs_slice/lid_print/plate_1.gcode`** — 18.570 g
4. **`simple_abs_slice/keypad_backer/plate_1.gcode`** — 6.790 g
5. **`simple_abs_slice/keypad_bezel/plate_1.gcode`** — 2.810 g
6. **`simple_abs_slice/reed_bracket_print/plate_1.gcode`** — 1.650 g
7. **`simple_abs_slice/ldr_tray_print/plate_1.gcode`** — 1.610 g

### Optional, not required for the enclosure

**`simple_abs_slice/electronics_platform_print/plate_1.gcode`** — 8.400 g loose wiring deck, **excluded** from the 93.780 g total.


## After printing — physical acceptance checks

1. Weigh each printed part and the complete assembled enclosure; sliced mass is only an estimate.
2. Fit the lid lip and both clips without forcing. Measure engagement and note any crack or warp.
3. Confirm the measured switch bodies (21 × 6 × 10 mm) and 3 mm terminals seat in the towers,
   and that each lever actuates its own independent corner input.
4. Verify the 20 × 5 × 2 mm magnet pocket and reed closure at the modelled 1.2 mm gap.
5. Fit the measured 31 × 14 mm LDR module and verify the USB-C plug reaches the receptacle.
6. Close the box and inspect the lid seam, LED holes and USB inlet for light leaks before
   recording final LDR dark/bright calibration values.

Full SHA-256 hashes are in `PRINT_MANIFEST.json`
