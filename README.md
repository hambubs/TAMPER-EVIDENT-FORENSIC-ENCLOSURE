# 26MSDFR022 — portable exhibit monitor

A tamper-evident access history for a stored mobile device. An ESP32-S3 inside a printed
enclosure senses lid opening, internal light, the presence of the phone and motion, and writes
each event into an append-only SHA-256 hash chain on a microSD card. An independent Python
verifier (`verify/`) detects any edit, deletion, reordering, truncation, rollback or HMAC tamper
in that log without trusting the device that wrote it.

![Assembly](hardware/evidence_box_assembly.png)
![Open](hardware/evidence_box_open.png)
![Exploded](hardware/evidence_box_exploded.png)

## What the system does

- **Evidence presence.** Four roller switches (GPIO42/41/40/39) read LOW only when the phone
  pushes on all four levers through a printed evidence plate. `1111` = evidence accepted,
  `0001–0111` = `EVIDENCE_PARTIAL_MASK` (a fault, never silently accepted).
- **Lid open/close.** A single reed (GPIO5, internal pull-up) sits in a wall-mounted holder; a
  magnet is epoxied in the lid above. `LID_OPEN` / `LID_CLOSED` are the authoritative events.
- **Internal light.** A GL5528 module on GPIO6, glued under the evidence plate and looking through
  a 10 × 4 mm slot. `LIGHT` is a supporting indicator; the firmware never accepts it as a tamper
  verdict on its own, and the box is not light-tight by construction.
- **Motion.** An IMU at `0x69` is polled at 20 Hz. `MOTION` is rate-limited to one record per 10 s
  and never latches into a hold — ordinary carrying exceeds the 120 mg sample-to-sample delta.
- **Custody.** Two 6-digit PINs (A, B) plus an admin PIN. Two-person handover (sender + receiver)
  authorised by the keypad (rows 14/15/16/17, cols 2/18/21). HMAC-SHA256 over each entry_hash
  with a 32-byte key held in NVS.
- **Verifiable log.** Each line is 18 fields:
  `seq,boot_count,uptime_ms,utc,event,actor,custody_from,custody_to,lid,evidence,light_mv,
  ax,ay,az,reset_reason,prev_hash,entry_hash,hmac`.
  Hash chain: `SHA256(b"DFIS2|" + first_16_fields)` with `GENESIS = SHA256(b"DFIS-26MSDFR022-GENESIS-v2")`
  as the prev_hash on row 1.

## How the firmware records a row

`logEvent()` (`firmware/src/main.cpp:313`) builds the 16-field prefix, hashes it with SHA-256,
HMACs the lowercase hex digest, appends to `/custody.csv` on the SD card, then atomically
checkpoints `(seq, entry_hash)` into NVS so a power cut cannot lose a committed row:

```cpp
String prefix = String(nextSeq) + "," + String(bootCount) + "," + ...
                + "," + previousHash;                                       // 16 fields
String entryHash = sha256Text("DFIS2|" + prefix);
String tag = hmacText(entryHash);
String line = prefix + "," + entryHash + "," + tag;                          // 18 fields

File file = SD.open(LOG_PATH, FILE_APPEND);
if (!file) { enterLogFault("SD_OPEN_FAILED"); return false; }
size_t written = file.print(line); written += file.print("\n");
file.flush(); file.close();
if (written != line.length() + 1) { enterLogFault("SD_SHORT_WRITE"); return false; }

previousHash = entryHash;
prefs.putString("anchor", String(nextSeq) + "," + previousHash);
```

`onEvidenceMaskChanged()` (`firmware/src/main.cpp:719`) and `onMotion()` (`firmware/src/main.cpp:753`)
are the two policy-driven call sites: the first fires on every corner transition and fails closed
on any partial mask, the second rate-limits `MOTION` so ordinary carrying does not generate SD wear.

## How the verifier works

`verify/verify.py` recomputes the hash chain offline from the raw CSV bytes — it never trusts the
device that wrote the file. `digest_prefix()` (`verify/verify.py:32`) recomputes
`SHA256(b"DFIS2|" + first_16_fields)`; `verify_rows()` (`verify/verify.py:37`) walks the chain,
checking the prev_hash link, the recomputed entry_hash, and the HMAC against the supplied key.
An optional `--anchor-json` re-checks the NVS-committed checkpoint and reports whether the SD
card is ahead of the last checkpointed row (expected after a power cut before the NVS write).

```python
def verify_rows(rows, key=None, anchor=None):
    expected_prev = GENESIS
    for index, row in enumerate(rows):
        ...
        if row[15] != expected_prev:
            kind = "unknown_genesis" if index == 0 else "broken_link"
            return False, Failure(kind, line, seq, ...)
        expected_hash = digest_prefix(raw_line)
        if row[16] != expected_hash:
            return False, Failure("hash_mismatch", line, seq, ...)
        if key is not None:
            expected_mac = hmac.new(key, row[16].encode("ascii"),
                                    hashlib.sha256).hexdigest()
            if not hmac.compare_digest(row[17], expected_mac):
                return False, Failure("hmac_mismatch", line, seq, ...)
        expected_prev = row[16]
```

## Build and run

```powershell
git clone <repo>
cd DFIS_26MSDFR022
cp firmware/include/secrets.example.h firmware/include/secrets.h
# edit secrets.h: DEMO_PIN_A/B/ADMIN (6 digits), optional NTP_SSID/PASSWORD

# Firmware: env esp32-s3-devkitc-1, QIO+opi flash, octal PSRAM (N16R8)
pio run -e esp32-s3-devkitc-1
pio run -e esp32-s3-devkitc-1 -t upload --upload-port COM6

# Real-time dashboard (relative yaw, not compass)
python interface/dashboard.py --port COM6

# Offline integrity verification
python verify/verify.py verify/demo_custody.csv \
    --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f \
    --anchor-json verify/demo_anchor.json
# -> PASS_WITH_SD_AHEAD: 5 valid record(s) beyond anchor
```

The dashboard's orientation function (`interface/dashboard.py:278`) fuses gravity tilt with a
relative gyro yaw — gravity gives roll/pitch from the static accel reference, the gyro integrates
yaw zeroed at calibration. While moving, yaw is `GYRO_PROPAGATED` (drifting). While still, it is
re-anchored as `ACCEL_STATIC_TILT_GYRO_RELATIVE_YAW`. There is no compass.

## Repository layout

| Path | What it is |
|---|---|
| `firmware/` | `src/main.cpp` (the only firmware source), `platformio.ini` (env `esp32-s3-devkitc-1`, QIO+opi flash, octal PSRAM), `include/secrets.example.h` (template; copy to `secrets.h` which is git-ignored) |
| `verify/` | `verify.py` (offline chain + HMAC verifier), `test_verify.py`, `demo_custody.csv`, `demo_tampered.csv`, `demo_anchor.json`, `make_demo.py`, `demo_custody_timeline.png` |
| `interface/` | `dashboard.py` (real-time tilt/yaw/motion visualisation over USB), `static/index.html`, `test_dashboard.py`, `requirements.txt` |
| `diagnostics/` | Per-module staged bring-up (`upload_stage.py 1..8`), serial watch, motion trace, raw stage sources (`stage01..stage09`) |
| `analysis/` | `custody_analysis.m` (MATLAB analysis) |
| `recovery/` | Bare-board GPIO recovery firmware (`src/main.cpp`) |
| `hardware/` | `evidence_box.scad` (v2 CAD), `export_enclosure.py`, `slice_evidence_box.py`, `render_evidence_box.py`, `evidence_box_checks.py`, `enclosure_stl/` (31 STLs), `enclosure_abs_slice_results.json`, `WIRING.md`, `FOLLOW_THIS_WIRING.md`, `BREADBOARD.md`, `breadboard_netlist.csv`, `breadboard_checks.py`, `EVIDENCE_BOX.md` (v2 spec), `MEASUREMENT_TABLE.md`, `ABS_PRINT_GUIDE.md`, `BRING_UP_CHECKLIST.md`, ESP32-S3 reference PDF/DXF/PNG |

`archive/` is local-only and git-ignored — it holds superseded designs and test artefacts.

## What has been verified

| Check | Command | Result |
|---|---|---|
| Derived geometry + mesh integrity (13 derived rules, 5 watertight parts, 17 collision modules, point probes, sliced mass) | `python hardware/evidence_box_checks.py` | `ALL DERIVED EVIDENCE-BOX CHECKS PASSED` |
| Orca ABS slice total ≤ 100 g (`abs_functional` + `wol3d ABS`, 0.24 mm layer, 35 % gyroid) | `python hardware/slice_evidence_box.py --tag abs` | base 54.380, lid 22.120, switch plate 10.150, evidence plate 10.210, reed holder 0.960 g; **total 97.820 g** |
| Breadboard netlist (67 rows) vs firmware pin constants | `python hardware/breadboard_checks.py` | `ALL BREADBOARD NETLIST CHECKS PASSED` |
| Verifier unit tests | `python -m unittest -v test_verify.py` (in `verify/`) | **10 passed** |
| Dashboard unit tests | `python -m unittest -v test_dashboard.py` (in `interface/`) | **11 passed** |
| Diagnostics stage tests (motion trace, switch records) | `python -m unittest discover -s diagnostics/tests` | **10 passed** |
| Demo custody log verification | `python verify/verify.py verify/demo_custody.csv --key-hex … --anchor-json verify/demo_anchor.json` | `PASS_WITH_SD_AHEAD: 5 valid record(s) beyond anchor` |
| Tamper demo (one byte changed) | `python verify/verify.py verify/demo_tampered.csv --key-hex …` | `hash_mismatch` at line 1 (expected) |

Sliced mass is not weighed mass, and a slicer cannot certify fit, strength or creep. The
`evidence_box_checks.py` PASS list proves derived geometry and mesh integrity only; every
physical fit, the M3 pilot retention, the lid lip clearance, and the reed/magnet gap are
UNVERIFIED until measured (see `hardware/MEASUREMENT_TABLE.md`).

## Hardware summary

The enclosure is 166 × 86 × 58.0 mm base (overall 59.2 mm with the lid), five printed parts
(`base`, `lid_print`, `switch_platform_print`, `evidence_platform_print`, `reed_holder_print`),
no snap fits, no press fits, no support material, no printed module cradles. The lid closes on
four M3 × 6 screws into 2.5 mm pilot holes; the only separately bonded part is the 0.96 g reed
holder, solvent-welded to the right inner wall. The vertical stack, formulas and the LED / LDR /
magnet / ribbon / corbel geometry are documented in `hardware/EVIDENCE_BOX.md`.

Pin map (the breadboard netlist is machine-checked against this):

| GPIO | Signal |
|---:|---|
| 1 | free |
| 2, 18, 21 | keypad columns C1–C3 (C4 open) |
| 4 | green LED (330 Ω series) |
| 5 | reed (internal pull-up, LOW = closed) |
| 6 | LDR `AO` |
| 8, 9 | I²C SDA / SCL (MPU6050 at `0x69`, DS3231 at `0x68`) |
| 10–13 | microSD SPI2 (CS, MOSI, SCK, MISO) |
| 14, 15, 16, 17 | keypad rows R1–R4 |
| 39, 40, 41, 42 | evidence corner switches 4–1 (LOW = pressed) |
| 47 | red LED (330 Ω series) |

Two GPIO caveats from the bench bring-up (`hardware/BRING_UP_CHECKLIST.md`):

- The board's `5V` pin reads **59 mV** when powered from USB. It is not a 5 V output on this clone.
- The fitted IMU returned `WHO_AM_I=0x74`; the MPU-6050 register map is an assumption, not a
  measured identity.

## Limitations (what remains UNVERIFIED)

- **Keypad** is treated as a 76 × 69 × 1.6 mm sticker with a 21 mm ribbon exiting the lid
  (`ribbon_side = "rear"` in `evidence_box.scad`); change it to `"front"` before slicing if the
  real ribbon exits at the front. Body thickness and ribbon width are ASSUMED.
- **ESP32 clone outline, USB-C position, header + Dupont plug stack** (~12.5 mm assumed). The bay
  is 16.0 mm clear; the switch pin tips hang to 14.2 mm above the floor inside the four cup
  footprints, so any module taller than 14.2 mm in those footprints must move.
- **microSD / DS3231 / MPU6050 outlines, heights, SD card-slot face, LED body/flange sizes, LDR
  component height, sensor position and orientation** under the evidence-plate tongue.
- **Switch lever height** (2.0 ASSUMED), terminal pitch (9.5 ASSUMED), operating travel
  (≤ 2.0 ASSUMED) and force — only two roller switches are on hand.
- **Evidence envelope** (155 × 75 × 16 ASSUMED) and weight.
- **Reed glass size** (16 × 3.0 ASSUMED), pull-in/drop-out gap (1.2 mm modelled target), magnet
  grade and magnetisation axis — test the fitted pair before sealing.
- **M3 × 6 pilot Ø2.5 retention in ABS** (4.8 mm thread engagement), **0.3 mm lip clearance**, and
  **light-tightness** (the box is not light-tight by construction; see EVIDENCE_BOX.md §10).
- **Printed mass (weighed), ABS shrinkage, physical fit, ABS creep** — none is proved by a slicer
  or a derived check.

Nothing in this list is a hardware defect; it is a list of values that were never measured and
must be replaced with a caliper reading or a bench observation before the system is sealed.
