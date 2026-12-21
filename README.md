# 26MSDFR022 — Forensic Custody Vault

Parametric screwless enclosure, ESP32-S3 firmware, offline verifier, two-breadboard wiring and electrical/mechanical checks for the MNF Dec-2026 activity.

## Current deliverables

- `hardware/custody_vault_light.scad` — **current lightweight enclosure**: rib/grid base and lid, removable service deck, guided service cover, two-pocket evidence tray, two quarter-turn latches and fit coupon. No flexing lid snaps.
- `PRINT_LIGHT_100G/` — current lightweight print package and SHA-256 manifest. Solid volume is 68,192.63 mm³ including two latches; Orca-sliced mass is **74.96 g in PLA** and **66.28 g in ABS**, both under the 100 g budget. The conservative solid bound at 1.24 g/cm³ is 84.56 g. Physical fit and weighed mass still require printing.
- `hardware/simple_evidence_box.scad` — **current compact single-chamber design**: 166 x 86 x 45 mm base, 1.2 mm walls, keypad lid, four corner lever switches in series under a platform, reed/magnet, LDR module and two LEDs. Orca ABS is **93.780 g** across seven parts (brim included), meeting the 100 g target on paper. The lid prints top-face-down (`lid_print`) and the platform skin-down (`platform_print`); the reed and LDR brackets are separate solvent-welded parts. The revised latch has not been printed or physically verified. The 245 g solid-wall predecessor is archived as `simple_evidence_box_solid_245g.scad`.
- `hardware/LIGHTWEIGHT_ENCLOSURE_SPEC.md` — testable manufacturing and acceptance requirements for the Ender 3 / 0.6 mm nozzle / Orca workflow.
- `hardware/custody_vault_snap.scad`, `hardware/snap_stl/` and `PRINT_READY_STL/` — former snap-finger design, retained only as history after the reported PLA snap failure.
- `hardware/custody_vault.scad` and `hardware/stl/` — superseded screw/insert design; retained only as design history.
- `hardware/FOLLOW_THIS_WIRING.md` — condensed fixed-power, pin-by-pin bench checklist.
- `hardware/BREADBOARD.md` — detailed two-breadboard placement and wiring procedure for the photographed components.
- `hardware/superseded_wiring/` - old ADXL345/EOLR diagrams and their generators, retained only as history; do not wire from them.
- `hardware/dual_breadboard_layout.svg` / `.png` — two-board placement and common-supply diagram.
- `hardware/breadboard_schematic.svg` / `.png` — module and resistor connectivity.
- `hardware/breadboard_netlist.csv` — complete 64-row connection list, including all resistors, capacitors and intentional no-connects.
- `hardware/WIRING.md` — pin map, power rules and bench bring-up (MPU6050 0x69, reed, four-series switches, LDR AO).
- `hardware/lightweight_enclosure_checks.py` — lightweight volume budget, manifold/degenerate checks and zero-triangle collision acceptance.
- `hardware/snap_fit_checks.py` — historical snap-design layout and tolerance checks.
- `hardware/verify_stl.py` — mesh degeneracy, manifold, bounds and signed-volume validator.
- `diagnostics/` - cumulative upload-and-test programs for MPU6050, RTC, LDR, reed, switch chain, keypad, LEDs and SD; each leaves unrelated GPIOs as inputs.
- `interface/` - localhost HTML custody dashboard with live sensor fusion and a 3D box view (static gravity roll/pitch plus relative gyro yaw; not compass heading); host Python + pyserial, no framework.
- `firmware/` — PlatformIO ESP32-S3 firmware.
- `verify/verify.py` — independent SHA-256/HMAC/sequence/anchor verifier.
- `verify/test_verify.py` — adversarial verifier tests.
- `analysis/custody_analysis.m` — MATLAB timeline and threshold-support plots.

## Two-breadboard placement

- **Breadboard A:** ESP32-S3 across the centre groove, ADXL345, DS3231 and microSD.
- **Breadboard B:** EOLR divider, LDR divider, keypad connector, evidence switch and LED resistors.
- Feed **3.3 V** and **GND** to the left rail pair on each board and bridge A-to-B with two same-polarity jumpers.
- Leave the right rail pairs unused.
- The microSD's 5 V input is a direct jumper from ESP32 `5V`, only for the verified regulated/level-shifted module.
- Follow `hardware/BREADBOARD.md`; do not guess the keypad ribbon or microswitch terminals.

## Before printing

Print `PRINT_LIGHT_100G/fit_coupon.stl` first. It now tests the bayonet **bore, entry slot and locking chamber** — insert the latch printed alongside it, turn it 90°, and check that the cross-pin is captured under the chamber roof — plus the 90-degree PCB entry relief, roller-switch platform and thin-skin magnet cup. **For ABS, print `shrink_coupon.stl` first and measure it**, then scale all parts as described in `hardware/ABS_PRINT_GUIDE.md`. Follow `PRINT_LIGHT_100G/PRINT_ORDER_AND_HASHES.txt`, use a fresh Orca project, and add `twist_latch.stl` **twice**. The coupon cannot certify filament, printer shrinkage, bayonet torque or layer adhesion.

**Do not print `base.stl` yet.** The documented 4×4 membrane keypad is mounted rotated, the 70 × 32 mm opening is an inherited assumption, and the service deck sits 0.30 mm behind it (`hardware/INTERFACE_AUDIT.md` F1). Measure the pad, then choose the mounting method; external mounting with a ribbon slot avoids the deck. Rows 1–6 of `hardware/MEASUREMENT_TABLE.md` clear this block.

Current measured lightweight geometry:

| Item | Value |
|---|---:|
| Base solid volume | 28,612.49 mm³ |
| Complete enclosure solid volume, including two latches | 65,099.14 mm³ |
| Conservative solid-mass bound at 1.24 g/cm³ | 80.72 g |
| Base height | 50.00 mm |
| Nominal wall / reinforced rib | 0.60 / 1.80 mm |
| Lid and service-cover skin | 0.56 mm |
| PCB side clearance | 0.35 mm per side |
| PCB entry relief | 90°, 2.00 mm radius |
| Swivel/lid axial clearance | 0.40 mm |
| Evidence-switch total XY pocket allowance | 0.40 mm, UNVERIFIED fit |

The mass figure is a density-based geometric bound, not the final Orca estimate or a weighed print. The ESP32-S3 source size is the official **62.74 × 25.40 mm** Espressif DevKitC-1 v1.1 dimension. Other module envelopes remain explicit `ASSUMED` parameters until the user's clones are measured.

## Checks

```powershell
python hardware/design_calculations.py
python hardware/breadboard_checks.py
python hardware/lightweight_enclosure_checks.py
python hardware/export_lightweight.py
python -m unittest -v test_verify.py   # run inside verify/
```

Regenerate every lightweight mesh and diagnostic after editing the SCAD:

```powershell
python hardware/export_lightweight.py
python hardware/lightweight_enclosure_checks.py
```

The exporter uses Python `subprocess` arguments so OpenSCAD's quoted `part="…"` definitions are not damaged by PowerShell. Empty collision exports are accepted only for diagnostic collision parts; the separate retention export must be non-empty.

## Simple solid box (separate, not 100 g)

`hardware/simple_evidence_box.scad` is the compact single-chamber design that now meets the 100 g
target on paper. It is separate from the 100 g lightweight vault package and must not be substituted
into `PRINT_LIGHT_100G/`.

- 166 × 86 mm footprint, 45 mm base, 46.2 mm overall, 47.88 mm bezel top; 1.2 mm walls/floor/lid.
- Printed side clips front and rear; no screws in the lid path. The revised (19 Dec) clips are
  2.4 mm thick with volumetric 0.6 mm body / 0.5 mm flange overlaps into the lid and an 8 mm root
  buttress; the catch rib moved to z=20–24 mm with a 1.0 mm lower projection and a solid
  0.80 mm minimum section, giving 0.80 mm hook engagement under a flat underside with
  0.05 mm axial clearance.
- Keypad 76 × 69 mm through-opening with a glued 0.96 mm backer, 1.68 mm bezel and front-edge
  22 × 1.6 mm ribbon slot.
- Four 24 × 9 mm corner switch towers around the measured 21 × 6 × 10 mm switch body; 1.8 mm plate.
- Platform 160 × 80 × 1.2 mm printed skin-down; 0.5 mm lever clearance.
- Reed bracket and LDR module tray are separate solvent-welded parts; magnet pocket is rectangular.
- Orca ABS total **93.780 g**: base 47.950, lid_print 18.570, platform_print 14.400,
  keypad_backer 6.790, keypad_bezel 2.810, reed_bracket_print 1.650, ldr_tray_print 1.610.
- The lid must be sliced as `lid_print` (visible top face down) and the platform as
  `platform_print` (phone-side skin down). The reed bracket and LDR tray print as separate parts.
- A 50 × 40 mm interface coupon (`coupon_base` + `coupon_lid_print`, 18.000 g ABS) exists for lip,
  clip, switch plate and USB-gauge checks, but physical fit still requires printed parts.

```powershell
python hardware/export_simple_box.py
python hardware/simple_box_checks.py
python hardware/enclosure_fit_matrix.py
python hardware/slice_simple_box.py --tag abs
python hardware/slice_coupons.py
python hardware/render_simple_box.py
```

See `hardware/SIMPLE_BOX_SPEC.md` for assumptions, mass conflict and the list of BLOCKED
measurements. Physical fit, strength, light-tightness and switch/reed actuation remain unverified.

## Firmware

1. Edit `firmware/include/secrets.h`: replace all demonstration PINs and optionally add temporary NTP credentials.
2. Build and upload with PlatformIO.
3. On first boot, credentials are converted to salted hashes in NVS and a random HMAC key is generated in NVS. The key is not printed.
4. Set the RTC with NTP or the serial command `TIME <unix_epoch_seconds>`, then disable Wi-Fi.
5. Provision with the lid closed and evidence seated: enter the Admin PIN + `#`.
6. Handover: `*`, current custodian PIN + `#`, receiving custodian PIN + `#`, open/replace/close evidence, receiver `#` to commit.
7. `STATUS` prints non-secret state; `ANCHORJSON` prints the current anchor in verifier format; `EXPORT` prints the evidence log.

The firmware writes a complete SD record before atomically updating the NVS sequence/hash anchor. A logging failure blocks new custody transfers. PINs, salts, credential hashes and HMAC keys are not written to the log.

## Independent verification

```powershell
python verify/verify.py custody.csv --key-hex <64_hex_characters> --json
```

Optional anchor JSON:

```json
{"seq": 42, "entry_hash": "<64_hex_characters>"}
```

The verifier detects sequence gaps, broken links, payload/hash edits, wrong-key HMACs, truncation and anchor forks. A valid unique SD tail beyond the anchor is reported as `PASS_WITH_SD_AHEAD`.

## Important limitations

- The STLs are geometrically validated and print-ready as mesh files, but physical fit, clip strength and print tolerances remain unverified until the coupon and enclosure are printed and assembled.
- Actual ESP32-S3 clone header behaviour, MPU6050-compatible 0x74 identity, DS3231 RTC bus 0x57 extra device, Catalex SD regulator/level shifter, DS3231 charging circuit, switch corner geometry and measured LDR values require bench confirmation.
- **The accelerometer/gyro is an orientation and event instrument, not a navigation instrument.** It records timestamped samples, gravity-relative roll/pitch tilt while at rest, tilt changes, handling/impact-threshold events, and gyro-integrated yaw relative to a stationary calibration zero. It cannot establish absolute compass heading, position, path, direction of travel in a map frame, distance or velocity: absolute heading needs a magnetometer or external reference, the fitted gyro identity (`WHO_AM_I=0x74`) and assumed `131 LSB/(deg/s)` scale are unverified, and relative yaw drifts. No external reference (GPS, map, camera) exists in this design.
- A PIN is role attribution, not proof of human identity.
- HMAC on an unfused development board is not production-grade key protection.
- The system is tamper-evident, not tamper-proof. Unpowered physical access can leave no electronic observation; numbered seals and photographs remain necessary.
