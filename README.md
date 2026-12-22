# 26MSDFR022 — portable exhibit monitor

A tamper-evident access history for a stored mobile device. An ESP32-S3 inside a printed
enclosure senses lid opening, internal light, evidence presence and motion, and writes each
event into an append-only SHA-256 hash chain on a microSD card. An independent Python verifier
(`verify/`) detects edits, deletions, reordering, truncation, rollback or HMAC tampering.

![Assembly](hardware/evidence_box_assembly.png)
![Open](hardware/evidence_box_open.png)
![Exploded](hardware/evidence_box_exploded.png)

## What the system does

- **Evidence presence.** Four roller switches on GPIO42/41/40/39 read LOW when each corner is
  pressed. `1111` means fully seated evidence; `0001–0111` means partial support and fails closed.
- **Lid open/close.** Reed on GPIO5 with internal pull-up: LOW when the lid magnet holds the reed
  closed, HIGH when the lid is open.
- **Internal light.** GL5528 module on GPIO6, mounted under the evidence platform. `LIGHT` is only
  a supporting indicator; it is never accepted alone as a tamper verdict.
- **Motion.** MPU6050-compatible IMU on I²C `0x69`, polled at 20 Hz. Motion records are
  rate-limited and do not latch the custody hold.
- **Custody.** A/B/admin PINs, keypad transfer, HMAC-SHA256 log tagging, NVS checkpoint and an
  independent offline verifier.

Each microSD record has 18 CSV fields:

`seq,boot_count,uptime_ms,utc,event,actor,custody_from,custody_to,lid,evidence_present,
light_mv,ax,ay,az,reset_reason,prev_hash,entry_hash,hmac`

The firmware hashes `SHA256(b"DFIS2|" + first_16_fields)`. Row 1 uses
`SHA256(b"DFIS-26MSDFR022-GENESIS-v2")` as the initial previous hash.

## Firmware record format

`logEvent()` (`firmware/src/main.cpp:313`) builds the prefix, hashes it, adds HMAC-SHA256, appends
the line to `/custody.csv`, then checkpoints `(seq, entry_hash)` in NVS:

```cpp
String prefix = String(nextSeq) + "," + String(bootCount) + "," + ...
                + "," + previousHash;
String entryHash = sha256Text("DFIS2|" + prefix);
String tag = hmacText(entryHash);
String line = prefix + "," + entryHash + "," + tag;
File file = SD.open(LOG_PATH, FILE_APPEND);
file.print(line); file.print("\n"); file.flush(); file.close();
prefs.putString("anchor", String(nextSeq) + "," + previousHash);
```

## Offline verifier

`verify/verify.py` recomputes hashes and HMAC values from the CSV, checks sequence numbers and
previous-hash links, and optionally compares an NVS anchor JSON. Demo verification:

```powershell
python verify/verify.py verify/demo_custody.csv \
  --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f \
  --anchor-json verify/demo_anchor.json
# PASS_WITH_SD_AHEAD: 5 valid record(s) beyond anchor
```

The demo key is for demonstration only. It is not used as the production credential.

## Build and run

```powershell
copy firmware\include\secrets.example.h firmware\include\secrets.h
# Edit secrets.h locally; it is ignored by Git.

pio run -e esp32-s3-devkitc-1
pio run -e esp32-s3-devkitc-1 -t upload --upload-port COM6
python interface/dashboard.py --port COM6
```

The dashboard in `interface/dashboard.py` has roll/pitch from static gravity and relative yaw from
gyro integration. Yaw is not compass-derived and drifts.

## Project files

| Path | Purpose |
|---|---|
| `firmware/` | ESP32-S3 firmware and PlatformIO configuration |
| `hardware/` | Wiring, measurement, printing and enclosure-report documents; three assembly PNGs |
| `verify/` | Offline SHA-256/HMAC verifier and a deterministic demonstration log |
| `interface/` | USB serial dashboard and static web page |
| `REPORT.md` | Technical report: design, verification evidence, limitations |
| `README.md` | Project overview |
| `LICENSE` | MIT licence |

## Enclosure

The proposed enclosure is a 166 × 86 × 58 mm ABS box with five planned printed parts: base, lid,
switch plate, evidence plate and reed holder. It uses four M3 × 6 screws rather than a latch or
press-fit closure. Full proposed dimensions and assembly steps are in
`hardware/EVIDENCE_BOX.md`; the three PNGs are the only enclosure-artifact deliverables in this
public repository.

The earlier estimated print mass was 97.820 g, with a 2.18 g margin under a 100 g target. That
value is an earlier slicer estimate, not a measured printed mass, and not enough to approve a
physical print or fit.

## Hardware pin map

| GPIO | Signal |
|---:|---|
| 1 | free |
| 2, 18, 21 | keypad columns C1–C3 |
| 4 | green LED, 330 Ω |
| 5 | reed, LOW = closed |
| 6 | LDR AO |
| 8, 9 | I²C SDA/SCL |
| 10–13 | SD CS/MOSI/SCK/MISO |
| 14–17 | keypad rows R1–R4 |
| 39–42 | evidence corners |
| 47 | red LED, 330 Ω |

## Remaining wiring work

1. Fit and identify the keypad ribbon, then confirm each of 12 keys and the actual ribbon exit
   edge before adding it to the lid.
2. Confirm the real ESP32-S3 USB-C position and every module envelope/height, especially the
   header + Dupont plug stack. The proposed 16 mm bay clear height is not certified until measured.
3. Wire the reed with one lead to GPIO5 and one to GND. No resistor network; internal pull-up.
4. Wire SW1–SW4 C terminals to GPIO42/41/40/39 and each NO terminal to GND. NC remains open.
5. Wire the GL5528 module VCC/GND/AO to 3.3 V, GND and GPIO6; leave DO open. Calibrate in the
   final box with `LDR DARK`, `LDR LIGHT`, then `LDR APPLY`.
6. Wire green LED GPIO4 and red LED GPIO47 through measured 330 Ω resistors to GND.
7. Confirm SD module VCC: 5 V only for a regulator/level-shifter module; bare breakout = 3.3 V.
8. Keep the evidence phone isolated: no USB data, charging or direct connection to the ESP32.

## Printing and hinge status

Five mechanical parts are described in the report:

- Base shell
- Lid
- Switch platform
- Evidence platform
- Reed holder

The lid currently uses four M3 screws. No screw or hinge geometry is published in this public
repository.

A printable in-place hinge is not being claimed yet. A practical path is:

1. Print a small hinge coupon first.
2. Use a 2–3 mm hinge pin or separate wire rod, not fused plastic as the pin.
3. Prototype 0.2–0.4 mm radial clearance per side and 0.3–0.6 mm axial clearance.
4. Test 50 opening/closing cycles for wear and slippage.
5. Replace the coupon if the pin-hole diameter, print shrinkage or wall flex is not measured.

The real hinge geometry remains UNVERIFIED until a coupon and the real printer/filament are
measured. A separate pair of standard metal hinges is the lower-risk alternative.

## Verification

| Check | Result |
|---|---|
| Demo custody log | PASS; 5 rows beyond the anchor |
| Tampered custody demo | Rejected by hash mismatch |
| Breadboard pin netlist | The earlier 67-row check was removed from this public repository |

## UNVERIFIED limitations

- Keypad and ribbon measurements.
- ESP32 clone, USB-C plug, module footprints and top-height stack.
- Switch lever height, terminal pitch, travel and force.
- Evidence envelope dimensions and weight.
- Reed glass, magnet grade and actual closing gap.
- LED and LDR physical dimensions and orientation.
- M3 screw pilot, hinge geometry, shrinkage, fit and light-tightness.
- Weighed printed mass.

These values are not catalogue substitutions: confirm them by measurement before final assembly.
