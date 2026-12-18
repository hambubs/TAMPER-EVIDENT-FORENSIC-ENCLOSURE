# Verification record — 26MSDFR022

Scope: the **compact single-chamber box** (`hardware/simple_evidence_box.scad`), its firmware and
its wiring. This file supersedes the earlier ADXL345/EOLR/two-parallel-switch verification notes.
The untouched `PRINT_LIGHT_100G/` package remains the compliant fallback and is not covered here.

Rule used throughout: a PASS below means a **derived or measured** result. It never means physical
fit, strength or light-tightness, none of which has been tested on a printed part.

## 1. Enclosure — verified by derivation and mesh inspection

Command: `python hardware/simple_box_checks.py`
Result: **ALL DERIVED COMPACT-BOX CHECKS PASSED** (44 derived checks, 12 collision checks).

| Quantity | Result | How it was obtained |
|---|---:|---|
| Base / overall / bezel-top height | 45 / 46.2 / 47.88 mm | SCAD parameters |
| Evidence headroom above a 155 × 75 × 16 mm phone | 9.80 mm | `base_h − (platform_z + platform_t + evidence_z)` |
| Lever tip below platform underside | 17.50 vs 17.80 mm limit | tower plate 5.5 + body 10 + lever 2 |
| Switch body clearance in tower | 0.60 mm per axis | 24 × 9 mm tower − 2 × 1.2 mm wall − 21 × 6 mm body |
| Clip hook engagement / axial play | 0.60 / 0.05 mm | rib 0.8 projection vs 0.9 ledge |
| Magnet face to reed glass | 1.20 mm | 40.80 − (36.60 + 3.00) |
| Reed channel floor / open top | 0.60 mm / 0.00 mm | no printable 0.2 mm roof remains |
| LDR module top below lid | 1.20 mm | 45.0 − 43.8 |
| LDR weld flange below lid lip | 0.40 mm | 41.4 − 41.0 |
| Cradle header-tail clearance | 2.40 mm | ledge 3.6 − floor 1.2 |
| Cradle ledge underlap on board | 0.65 mm | 1.0 ledge − 0.35 clearance |
| ESP32 centre offset in X | 0.00 mm | cradle centred on the USB inlet |
| ESP32 rear board edge to wall | 1.51 mm | 84.8 − 83.29 |
| USB inlet centre vs receptacle centre | 0.00 mm | both derived from `cradle_ledge_z` |
| USB inlet vs 8.25 mm plug shell | 2.75 mm total clearance | 11 − 8.25 |
| Solid volume / conservative ABS bound | 83 807.85 mm³ / 87.16 g | mesh volume × 1.04 g/cm³ |

Mesh quality (all parts): **0 degenerate triangles, 0 non-manifold edges**, positive volume, inside
the 205 × 220 mm bed. Base: 47 105.39 mm³, 3 512 triangles.

Three genuine mesh/print defects were found and fixed in this audit:

1. **Zero-volume boss contact** — switch screw bosses touched their plate on a plane only, leaving
   separate mesh components and 16 degenerate triangles. They are now full-height pillars standing
   on the floor, which also makes them printable (a suspended boss would have been extruded into
   air inside the tower cavity) and gives ~4 mm of screw engagement.
2. **Coplanar tower/wall faces** — towers placed at exactly `wall_t` shared faces with the rounded
   inner wall; a 0.1 mm overlap removed all 16 degenerates.
3. **Zero-volume clip-rib contact** — the rib hulls ended exactly on the outer wall face; both hull
   slabs now reach 0.05 mm into the wall.

`collision_lid_base` and `collision_coupon` still report −0.000 mm³ with 208/112 triangles. These
are **seating-contact artifacts, not fit passes**. Fit is established only by a printed coupon.

4. **Zero-volume lid contact** — the lid lip and magnet boss ended exactly at `z=45.0`, leaving
   `lid.stl`/`lid_print.stl` as 3 disconnected shells with duplicate coincident faces. Both now
   overlap the lid shell by 0.1 mm; the 17 Dec mesh result is 1204 triangles, 0 degenerate,
   0 non-manifold, 1 connected shell.

Light sealing is **not** verified or claimed. See `hardware/LIGHT_SEAL_AUDIT.md` for the exact
external openings and `hardware/LIGHT_SEAL_KIT.md` for the required physical isolation and
closed-box darkness test.

## 2. Enclosure — verified by slicing (not by printing)

Commands: `python hardware/slice_simple_box.py --tag abs`, `python hardware/slice_coupons.py`
Profile: the user's own `abs_functional` + `wol3d ABS` presets, flattened verbatim by
`orca_bundle.py`; **no process or filament value was overridden**.

| Part | Sliced ABS |
|---|---:|
| base | 47.910 g |
| lid_print | 17.750 g |
| keypad_backer | 6.790 g |
| keypad_bezel | 2.810 g |
| platform_print | 14.400 g |
| reed_bracket_print | 1.650 g |
| ldr_tray_print | 1.610 g |
| **Total (brim included)** | **92.9200 g** |
| Interface coupons (excluded) | 17.940 g |

`MASS_100G_CLAUSE=PASS`, margin **7.080 g**. This is Orca's `total filament used [g]` **including
brim**, not a weighed part; the 87.16 g mesh bound is the lower estimate and 92.920 g the
pessimistic one. Two print-orientation rules are mandatory: slice `platform_print`, not `platform`
(the 0.6 mm skin would otherwise be a 96 × 24 mm bridge), and slice `lid_print` (the 76 × 69 keypad
opening would otherwise be a bridge). The rear USB-C inlet needs one 11 mm bridge; ≤0.5 mm sag is
acceptable against 1.375 mm of plug side clearance but must be inspected.

## 3. Firmware — verified by compilation and code audit

Command: `E:\pio_core\penv\Scripts\pio.exe run` in `firmware/`
Result: **SUCCESS** — RAM 7.8 % (25 408 B of 327 680), Flash 6.4 % (416 412 B of 6 553 600).

Pin map: reed 5, LDR `AO` 6, independent evidence corners GPIO39/40/41/42, SDA 8, SCL 9, SD 10/11/12/13, keypad
rows 14–17 and columns 2/18/21, green 4, red 47. GPIO1 free, GPIO48/buzzer disabled.

Audit fixes applied in this pass:

- **Boot record ordering.** `logSimple("BOOT")` now runs before `setupMpu()`. Previously an absent
  MPU6050 called `enterLogFault()`, which cleared `logHealthy` and so suppressed the very boot
  entry needed to diagnose the fault.
- **Persistent hold cause.** `enterHold()` and `enterLogFault()` write the reason to NVS; setup
  restores it, and a specific fault raised during boot is no longer overwritten by a generic
  `LOG_FAULT`/`TAMPER_LATCHED` label. `ADMIN_ACK` clears it.
- **Motion is log-only.** At 20 Hz a 120 mg sample delta is 0.12 × 9.81 × 0.05 = **0.059 m/s** of
  velocity change, which ordinary carrying exceeds, so `enterHold("MOTION")` would have latched
  false tamper and written misleading evidence. `MOTION` is now a rate-limited (10 s) log record.
  Lid, evidence chain and calibrated light remain the hold triggers.
- I²C conflict designed out: MPU6050 `AD0` to 3.3 V → `0x69`, DS3231 keeps `0x68`, and the firmware
  refuses to fall back to `0x68`.

**Not verified:** the full firmware has never been flashed with modules attached. Sensor, keypad,
SD and custody behaviour on hardware is untested.

## 3a. Motion trace — raw samples only, build and parser tests pass

- Diagnostic build: `stage09_motion_trace` **SUCCESS**, RAM 7.4% (24,216 B), Flash 5.1% (332,792 B).
- Parser tests: **5/5 PASS** in `diagnostics/tests/test_motion_trace.py`.
- Replay evidence: a two-sample capture parses into CSV and reports
  `claim=RAW_MOTION_TRACE_ONLY PATH_POSITION_HEADING_DISTANCE_VELOCITY_UNAVAILABLE`.

No path, position, heading, distance or velocity is estimated. The gyro registers are optional,
read-only and tagged `UNVERIFIED`.

## 3b. Four-corner switch, LDR polarity and refresh fixes — built and parser-tested

- All 10 diagnostic environments build **SUCCESS** after the shared header/loop changes.
- Live COM6 capture after uploading `stage05_switches`: banner `STAGE05_FOUR_SWITCHES`,
  `MPU_ADDR=0x69 WHO_AM_I=0x74`, `RTC_STATUS=ACK_AT_0x68`, initial mask `0000`, and
  `MPU_LINES=51 OVER_5.00s RATE=10.0Hz` (previously 2 Hz).
- LDR diagnostic now uses the measured polarity (covering raises `LDR_MV`) and reports `UNKNOWN`
  until the observed span is >=200 mV. New live capture reached only 75 mV span at ambient light,
  so LDR responsiveness and dark/bright polarity still require a cover/uncover test.
- Switch mapping is now SW1=bit0, SW2=bit1, SW3=bit2, SW4=bit3 (GPIO42/41/40/39). The previously
  flashed `stage05_two_switches` program ignored SW3/SW4 and used the legacy SW1=bit1/SW2=bit0
  order, which explains inaccurate masks.
- Parser/orientation tests: 7/7 PASS (`interface/test_dashboard.py`), 5/5 PASS
  (`diagnostics/tests/test_motion_trace.py`), 5/5 PASS (`diagnostics/tests/test_switch_verify.py`).
- **Not yet verified:** individual press/release of SW1–SW4, all-four `1111`, and multi-corner
  partial masks on the new four-switch program; LDR cover/uncover on the new polarity logic.

## 4. Wiring — verified against the firmware, not against the bench

Command: `python hardware/breadboard_checks.py`
Result: **ALL BREADBOARD NETLIST CHECKS PASSED** over 64 netlist rows and 12 firmware GPIO
constants; keypad rows/columns read from the firmware as [14, 15, 16, 17] / [2, 18, 21].

The checker fails if any of these regress: AD0 tied to 3.3 V and `MPU_ADDR = 0x69`; no ADXL345
anywhere; the four switches forming one **series** path with no bypass to GND; no EOLR network;
5 V going only to the ESP32 `5V` pin, SD VCC and the 470 µF capacitor; nothing loading the board's
`5V` pin; and the documented no-connects (keypad C4, LDR `DO`, DS3231 `BAT`/`SQW`/`32K`, MPU
`INT`/`XCL`/`XDA`, GPIO1, GPIO48, evidence phone USB).

LED current is computed, not assumed: (3.3 − 2.0)/330 = **3.94 mA** per LED.

Documents rewritten to match: `WIRING.md`, `FOLLOW_THIS_WIRING.md`, `BREADBOARD.md`,
`breadboard_netlist.csv`. The ADXL345/EOLR diagrams and their generators were moved to
`hardware/superseded_wiring/` so they cannot be used as build instructions by mistake.

## 5. Bare-board recovery — measured on hardware

ESP32-S3 QFN56 rev v0.2, 8 MB PSRAM, 16 MB flash, MAC `44:bd:8d:69:cf:f0`, flash voltage 3.3 V.
Stable heartbeat; `SCAN` → `FOUND=0` with nothing attached; GPIO4 HIGH measured **3.37 V**. AUTO
GPIO test uploaded for pins 4, 47, 1, 2, 5–18, 21 (4 s HIGH / 4 s LOW each).

**Measured limitation:** the pin labelled `5V` reads **59 mV** when the board is USB-powered. It is
not a supply output on this CH343 USB-C clone and must stay unloaded.

Until the bare-board and GPIO results are re-confirmed, the external 5 V module, rail link,
MPU6050, LEDs/resistors, reed and SD VCC stay disconnected, and modules are re-added one at a time.

## 6. BLOCKED — requires physical parts or measurements

1. **Print the 17.94 g interface coupon first.** Clip engagement, 0.30 mm lip fit, ABS shrinkage
   and warp are unknown; no fit or strength claim is made without it.
2. **Four lever switches.** Only two roller switches are on hand. Body 21 × 6 × 10 mm, 9.5 mm hole
   pitch and 2 mm lever height are ASSUMED, and the tower/platform heights derive from them.
   Evidence weight and switch operating/release forces are unmeasured.
3. **LDR module plan size** (31 × 14 mm assumed). Measure, edit `ldr_mod_x`/`ldr_mod_y`, then print
   `ldr_tray_print`. Use a right-angle header or soldered wires; a vertical 10 mm header hits the lid.
4. **Header pin-tail length** against the 2.4 mm cradle clearance (1.4 mm assumed).
5. **Reed/magnet pair**: 16 × 3 mm glass, 20 × 5 × 2 mm magnet, magnetisation axis, and
   pull-in/drop-out at the modelled 1.2 mm gap are all unmeasured.
6. **Solvent-weld trials** for the reed and LDR brackets (92 mm² and 85 mm² weld faces).
7. **Rear USB-C inlet** against the real cable: receptacle height, plug overmold, 11 mm bridge and
   foam light seal. The DXF fixes the PCB outline, not this clone's connector.
8. **Keypad** body thickness, button field and ribbon exit; the 1.6 mm pad is assumed.
9. **Light-tightness** at the lid seam, LED holes and inlet, plus LDR dark/bright millivolts and a
   successful `LDR DARK`/`LDR LIGHT`/`LDR APPLY` calibration (>200 mV span).
10. **Printed mass** on a scale, and a full seal/handover/ACK/power-cut test on hardware.
