# 26MSDFR022 — Tamper-Evident Forensic Enclosure

A portable evidence enclosure that records an independently verifiable access history for a stored
mobile device. An ESP32-S3 inside the enclosure senses lid opening, internal light, evidence
presence, motion, time and operator intent, fuses them in a fail-closed custody state machine, and
writes each event into an append-only SHA-256 hash chain on a microSD card. A standalone Python
verifier detects edits, deletions, reordering, truncation or rollback, and a host-side dashboard
shows the live serial state.

**Full technical report:** [`REPORT.docx`](REPORT.docx)

![Architecture](images/architecture.png)
![Assembly](images/assembly.png)
![Open lid](images/assembly_open.png)
![Rear view](images/rear_view.png)
![Open view](images/open_view.png)
![Exploded](images/exploded.png)
![Assembly animation](images/assembly_animation.gif)
![Dashboard](images/dashboard.png)

## Deliverables

| Deliverable | Where |
|---|---|
| Enclosure (design, geometry, assembly) | `REPORT.docx`, section 5, and `images/` (three-part hinged box with floor locating rails and rear USB-C service port) |
| Firmware (sensing, sensor fusion, custody state machine, hash chain) | `firmware/main.cpp` |
| Offline verifier (integrity and rollback check) | `verify.py` |
| Host dashboard + ESP command portal | `dashboard.py`, `static/index.html` |
| Tests (chain integrity + browser E2E) | `tests/test_verify_chain.py`, `tests/e2e/` |
| Licence | `LICENSE` (MIT) |

## How everything works together

```
 sensors ──► ESP32-S3 sensor fusion ──► SHA-256 hash chain + HMAC-SHA256 ──► microSD /custody.csv
 (reed, LDR, 4 corner switches,         custody state machine                         │
  IMU, RTC, 4x4 keypad)                              │                                   ▼
                                                  │                         NVS anchor (seq, hash)
                                                  │                                   │
                                                  ▼                                   ▼
                                       dashboard.py (serial, diagnostic)      verify.py (offline)
```

1. **Sensing.** Each physical quantity is measured by a different principle.
   - Lid position — reed switch on GPIO5 (internal pull-up, LOW = lid closed).
   - Evidence presence — four corner switches on GPIO42/41/40/39; `1111` means fully seated,
     a partial mask (`0001–0111`) fails closed and is logged as `EVIDENCE_PARTIAL_MASK`.
   - Internal light — GL5528 LDR module on GPIO6 (analog). Supporting evidence only; it is never
     accepted alone as a tamper verdict.
   - Motion — MPU6050-compatible IMU at I²C `0x69`, polled at 20 Hz. Motion records are
     rate-limited and ordinary carrying does not latch a hold.
   - Time — DS3231 RTC at I²C `0x68`; a lost-power flag is logged.
   - Intent — **4×4 keypad** (rows GPIO14/15/16/17, columns GPIO2/18/21/7) for A/B/admin PINs and handover actions.

2. **Sensor fusion and custody logic.** The firmware fuses the sensors into one custody state:
   a handover is opened by a PIN, lid and evidence transitions are only accepted as
   `*_AUTHORIZED` events during that handover, and every state change is written as an event row.
   Hold reasons are stored in NVS so they survive reboot with their cause; 3 wrong PINs start a
   60 s lockout.

3. **Logging.** Every microSD row has 18 fields:
   `seq,boot_count,uptime_ms,utc,event,actor,custody_from,custody_to,lid,evidence_present,light_mv,ax,ay,az,reset_reason,prev_hash,entry_hash,hmac`
   with `entry_hash = SHA256("DFIS2|" + first 16 fields)`, row 1 seeded from
   `SHA256("DFIS-26MSDFR022-GENESIS-v2")`, and `hmac = HMAC-SHA256(key, entry_hash)`.
   Each append also checkpoints `(seq, entry_hash)` in ESP32 NVS.

4. **Verification.** `verify.py` recomputes the chain and HMAC offline and compares the result with
   the NVS anchor — the device never has to be trusted.

5. **Custody console.** `dashboard.py` reads the serial telemetry at 115200 baud and serves a
   browser console (`static/index.html`, default `http://127.0.0.1:8765`) that turns the raw
   sensors into one working operator interface:
   - **Custody state** — the big state hero mirrors the device state machine with what it means
     and the exact next action; contextual buttons (`Start handover`, `Cancel`, `Confirm custody`)
     are enabled only for the states that accept them; auth-window countdown, auth failures (n/3)
     and lockout countdown come from device telemetry.
   - **Transport classification** — derived by math from state + lid + motion:
     sealed + reed closed + `STABLE` → `SEALED AT REST`; sealed + delta classifier `HANDLED` →
     `IN TRANSPORT`; `IMPACT_POSSIBLE` → `TRANSPORT · IMPACT`; hold → `HOLD — FAIL CLOSED`.
   - **Credentials & PIN entry** — an on-screen 4×4 pad injects key presses through the same
     firmware handler as the physical keypad (`KEY <char>`); typed digits are masked client-side.
     Policy card: 6-digit PINs, salted SHA-256 in NVS, roles A/B/ADMIN, 3 fails → 60 s lockout.
     PINs are set at build time in `firmware/secrets.h`; the console can never read them.
   - **Setup & calibration wizard** — four gated steps: (1) sensor health gate (run `HEALTH`,
     per-subsystem chips), (2) DS3231 clock sync from the host clock, (3) LDR calibration
     (DARK → LIGHT → APPLY with live mV/span), (4) arm (enabled when steps 1–3 are green).
   - Live fusion cards, orientation cube, command portal and serial log remain for bench use.

6. **ESP command portal.** The dashboard UI includes a whitelisted command console
   (`POST /api/command`): the browser can send `STATUS`, `PINS`, `HEALTH`, `I2CSCAN`,
   `LDR DARK/LIGHT/APPLY/STATUS`, `ANCHORJSON`, keypad tests and `TIME <epoch>` (RTC sync from the
   host clock). The firmware holds routine telemetry for 1.5 s while a command is served so the
   reply arrives as a clean block; telemetry-formatted lines are filtered from replies. Flash,
   reset and file-write commands are not accepted over the portal.

## Hardware Pin Map

### USB-C Service Port
| Function | Pin | Notes |
|---|---|---|
| UART TX (CH343) | GPIO43 | ESP32-S3 USB CDC (Serial) |
| UART RX (CH343) | GPIO44 | ESP32-S3 USB CDC (Serial) |
| Keypad Col 4 | GPIO7 | 4th column for 4×4 matrix |

### Sensors & Actuators
| Function | Pin | Notes |
|---|---|---|
| Green LED | GPIO4 | |
| Reed switch (lid) | GPIO5 | LOW = closed (magnet present) |
| LDR AO (GL5528) | GPIO6 | 12-bit ADC, 3.3 V reference |
| Evidence SW1 (corner 1) | GPIO42 | INPUT_PULLUP, LOW = pressed |
| Evidence SW2 (corner 2) | GPIO41 | INPUT_PULLUP, LOW = pressed |
| Evidence SW3 (corner 3) | GPIO40 | INPUT_PULLUP, LOW = pressed |
| Evidence SW4 (corner 4) | GPIO39 | INPUT_PULLUP, LOW = pressed |
| I²C SDA | GPIO8 | DS3231 (0x68) + MPU6050 (0x69) |
| I²C SCL | GPIO9 | |
| SD CS | GPIO10 | SPI microSD |
| SD MOSI | GPIO11 | |
| SD SCK | GPIO12 | |
| SD MISO | GPIO13 | |
| Red LED | GPIO47 | |
| Buzzer | GPIO48 | Disabled by default (`ENABLE_BUZZER=false`) |
| Keypad Col 4 | GPIO7 | Shared with USB-C service port |

### Keypad 4×4 Matrix
| Row / Col | Col 0 (GPIO2) | Col 1 (GPIO18) | Col 2 (GPIO21) | Col 3 (GPIO7) |
|---|---|---|---|---|
| **Row 0 (GPIO14)** | `1` | `2` | `3` | `A` |
| **Row 1 (GPIO15)** | `4` | `5` | `6` | `B` |
| **Row 2 (GPIO16)** | `7` | `8` | `9` | `C` |
| **Row 3 (GPIO17)** | `*` | `0` | `#` | `D` |

- **Scan method:** Rows driven LOW (OUTPUT), columns read with INPUT_PULLUP
- **Debounce:** 50 ms, scan period 25 ms
- **Keys used:** `0–9` for PIN entry, `#` = submit/confirm, `*` = start handover / cancel, `A/B/C/D` reserved

## Serial Commands (CH343 UART @ 115200)

| Command | Purpose |
|---|---|
| `TIME <unix_epoch>` | Set RTC from host (e.g., `TIME 1734950400`) |
| `STATUS` | Print fused state: STATE, HOLD, CUSTODIAN, SEQ, LID, EVIDENCE, MASK, LIGHT, LDR_CAL, LOG |
| `PINS` | Raw pin diagnostics: REED, LID, LDR_MV, LDR_CAL, LDR_DIR, EVIDENCE_MASK, MPU, RTC, LOG |
| `MPU` | IMU status: OK, MG XYZ, DELTA_MG, thresholds |
| `LDR DARK` | Capture dark reference (median of 21 samples), persist to NVS |
| `LDR LIGHT` | Capture bright reference (median of 21 samples), persist to NVS |
| `LDR APPLY` | Recompute thresholds from stored DARK/LIGHT; persist if span ≥ 200 mV |
| `LDR STATUS` | Print current mV, stored refs, span, calibration state, ON/OFF thresholds |
| `I2CSCAN` | Scan I²C bus, list all ACKing addresses |
| `HEALTH` | One-line health: REED, LDR_MV, LDR_CAL, RTC, MPU, SD, KEYPAD, EVIDENCE_MASK, LOG |
| `ANCHORJSON` | Print `{"seq":N,"entry_hash":"..."}` for `verify.py --anchor-json` |
| `EXPORT` | Stream entire `custody.csv` to serial (for capture) |
| `KPTEST`–`KPTEST5` | Keypad matrix diagnostics (row/col drive-read maps, 8-pin monitor) |
| *(telemetry)* | Every 500 ms the firmware streams `STAGE=` (with `FAILS`, `LOCKOUT_S`, `WINDOW_S`, `LID`, `EVIDENCE`), `REED=`, `CHAIN=`, `MOTION_CLASS=`, `LDR_MV=`, `SWITCH_MASK=`, `LEDS`, `RTC_STATUS=` and `CUSTODY_RTC_TIME=` lines — these are what the console fuses |

**Portal whitelist:** the browser may send `STATUS`, `PINS`, `MPU`, `HEALTH`, `I2CSCAN`, `ANCHORJSON`, `LDR DARK/LIGHT/APPLY/STATUS`, `KPTEST…`, `KEY <0-9|A-D|*|#>` and `TIME <epoch>`. Everything else is rejected with `command not allowed`.

`KEY` runs the exact firmware handler as a physical press, so the on-screen pad can drive the custody flow from the bench; the physical keypad remains the operator interface on the sealed box. The console can never read PINs (salted hashes live only in device NVS) or touch the evidence chain — export the log and verify offline with `verify.py`.

### LDR Calibration Procedure
1. Close lid in darkness → send `LDR DARK`
2. Open lid under target lighting → send `LDR LIGHT`
3. Send `LDR APPLY` — computes `ON` (75%) and `OFF` (55%) thresholds, persists to NVS
4. Verify with `LDR STATUS` — `CAL=1` means enforced; `SPAN` must be ≥ 200 mV

**UNVERIFIED:** The GL5528 module AO polarity (whether resistance increases or decreases with light) is not known until measured; the firmware handles both by comparing DARK vs LIGHT and setting direction automatically.

## Custody Flow Quick-Start

### 1. Provision (first boot, or after NVS clear)
```
# Device boots to PROVISIONING (green LED off, red LED off)
# Ensure: lid CLOSED, evidence FULLY seated (4 corners), log healthy
# Enter ADMIN PIN (default 999999) on keypad → press #
# State: SEALED (green LED on)
```

### 2. Sender Handover (transfer from current custodian to receiver)
```
# Current custodian (A or B) initiates:
*                         # start handover (SENDER_AUTH, 60 s window)
<sender PIN> #            # e.g., 111111# for A, 222222# for B
# State: RECEIVER_AUTH (60 s window)

# Receiver authenticates:
<receiver PIN> #          # other party's PIN
# State: AUTHORIZED_SEALED (60 s window)
```

### 3. Receiver Opening & Closing
```
# Receiver opens lid:
# Lid OPEN → LID_OPEN_AUTHORIZED logged
# State: AUTHORIZED_OPEN (60 s window)

# Receiver closes lid:
# Lid CLOSED → LID_CLOSED_PENDING logged
# State: CLOSED_PENDING_CONFIRM (60 s window)
```

### 4. Confirm Custody Transfer
```
# Receiver confirms transfer:
#                           # CUSTODY_COMMIT logged
# State: SEALED (new custodian = receiver)
```

### 5. Cancel / Timeout
- `*` during SENDER_AUTH / RECEIVER_AUTH / AUTHORIZED_SEALED → `TRANSFER_CANCEL`, back to SEALED
- Any state timeout (60 s) → `AUTH_OR_TRANSFER_TIMEOUT` or `TRANSFER_INCOMPLETE` → back to SEALED or HOLD

### 6. Recovery Hold (tamper / fault)
- Any unauthorized lid/evidence/light event → `RECOVERY_HOLD` (red LED on)
- Requires ADMIN PIN (`999999#`) + stable closed+present to clear → `ADMIN_ACK` → SEALED
- 3 failed PIN attempts → 60 s `LOCKOUT_START`

## Dashboard Usage

```powershell
# Install dependencies
pip install -r requirements.txt

# Live dashboard (serial COM6, HTTP 8765)
python dashboard.py --port COM6 --http 8765

# Demo mode (no hardware, synthetic tilt stream)
python dashboard.py --demo --http 8765
```

Open browser at `http://127.0.0.1:8765`. The UI shows:
- **Enclosure orientation** — 3D box with roll/pitch/yaw (gravity static tilt + gyro-relative yaw)
- **Fused sensor state** — MPU accel/gyro, motion class, RTC, light breach, LDR mV/span, reed, evidence switches, LDR calibration, keypad, MPU identity, SD/LEDs
- **Recent serial output** — diagnostic log (not hash-chained)

**Orientation notes:**
- Roll/pitch use gravity while static gate passes (MOTION_CLASS=STABLE, |a| 800–1250 mg)
- During handling all three axes are gyro-propagated (not gravity-verified)
- Yaw is integrated from raw gyro and zeroed during stationary calibration — **relative yaw, drifts, not a compass heading**
- WHO_AM_I=0x74 module; gyro scale 131 LSB/(°/s) is MPU-6050 register-map assumption (**UNVERIFIED**)

## Offline Verification

```powershell
# Export log from device: send EXPORT command over serial, capture to custody.csv
# Get anchor: send ANCHORJSON command, save as anchor.json
# Get HMAC key: from NVS (or secrets.h if known)

python verify.py custody.csv --key-hex <64 hex characters> --anchor-json anchor.json
```

**verify.py arguments:**
| Argument | Required | Description |
|---|---|---|
| `log` | Yes | Path to `custody.csv` |
| `--key-hex` | No | 64-hex-char HMAC key (32 bytes) |
| `--anchor-json` | No | JSON file with `{"seq": N, "entry_hash": "..."}` |
| `--json` | No | Machine-readable JSON output |

**Exit codes:** `0` = PASS, `1` = FAIL (with failure details in JSON)

**What it checks:**
- Sequential sequence numbers (no gaps)
- Hash chain continuity (`prev_hash` links)
- Entry hash recomputation (`SHA256("DFIS2|" + prefix)`)
- HMAC verification (if key provided)
- Anchor match (if provided) — detects rollback/truncation

## Tests

```powershell
# 1. Chain-integrity tests (no hardware): valid chain, HMAC, tamper, delete,
#    truncate, fork, reorder, empty log — 10 cases against verify.py.
python tests/test_verify_chain.py

# 2. Browser E2E (dashboard must be running on :8765; use --demo for hardware-free run)
python dashboard.py --demo --http 8765      # terminal 1
npx playwright test                          # terminal 2 (runs tests/e2e/*.spec.ts)
npx playwright show-report                   # HTML report
```

- `tests/test_verify_chain.py` — pins the host verifier to the firmware hash contract
  (`SHA256("DFIS2|" + first 16 fields)`, genesis seed, HMAC over the entry-hash hex).
- `tests/e2e/portal.spec.ts` — command portal UI, whitelist rejection, demo telemetry
  (stage pill, evidence mask, RTC card).
- `tests/e2e/dashboard.spec.ts` — dashboard structure, live connection, sensor cards,
  gyro re-zero, custody stage, log auto-scroll, orientation cube, console errors, API health.

## Repository Layout

```
README.md  REPORT.docx  LICENSE  requirements.txt
firmware/  main.cpp  platformio.ini  secrets.example.h  secrets.h (git-ignored)
verify.py  dashboard.py  static/index.html
images/    architecture.png  assembly.png  assembly_open.png  rear_view.png
           open_view.png  exploded.png  assembly_animation.gif  dashboard.png
```

## Licence

MIT — see `LICENSE`. Copyright 2026 Sahil Thanveer Rai.