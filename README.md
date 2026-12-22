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
![Open view](images/open_view.png)
![Exploded](images/exploded.png)
![Dashboard](images/dashboard.png)

## Deliverables

| Deliverable | Where |
|---|---|
| Enclosure (design, geometry, assembly) | `REPORT.docx`, section 5, and `images/` |
| Firmware (sensing, sensor fusion, custody state machine, hash chain) | `firmware/main.cpp` |
| Offline verifier (integrity and rollback check) | `verify.py` |
| Host dashboard (live serial view) | `dashboard.py`, `static/index.html` |
| Demonstration log and anchor | `demo_custody.csv`, `demo_anchor.json`, `demo_tampered.csv` |
| Licence | `LICENSE` (MIT) |

## How everything works together

```
 sensors ──► ESP32-S3 sensor fusion ──► SHA-256 hash chain + HMAC-SHA256 ──► microSD /custody.csv
 (reed, LDR, 4 corner switches,         custody state machine                         │
  IMU, RTC, keypad)                              │                                   ▼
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
   - Intent — 12-key keypad (rows 14–17, columns 2/18/21) for A/B/admin PINs and handover actions.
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
5. **Dashboard.** `dashboard.py` reads the serial diagnostics at 115200 baud, fuses them into one
   live state and serves a browser UI (`static/index.html`, default
   `http://127.0.0.1:8765`). It shows lid reed, evidence mask, light breach/LDR mV, motion class,
   RTC time, keypad, IMU identity, SD/LED status and orientation (roll/pitch from gravity when
   static, relative gyro yaw — not a compass heading). It is a bench tool, not part of the evidence
   chain.

## Quick start

```powershell
# firmware
copy firmware\secrets.example.h firmware\secrets.h   # then edit locally; secrets.h is git-ignored
cd firmware
pio run -e esp32-s3-devkitc-1

# offline verifier
python verify.py demo_custody.csv --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f --anchor-json demo_anchor.json
# PASS_WITH_SD_AHEAD: 5 valid record(s) beyond anchor

python verify.py demo_tampered.csv --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f --anchor-json demo_anchor.json
# ok=false, hash_mismatch at line 1

# live dashboard (bench only)
pip install -r requirements.txt
python dashboard.py --port COM6
# or without hardware, synthetic demo stream:
python dashboard.py --demo --http 8765
```

The demo key above is for demonstration only and is not a production credential.

## Repository layout

```
README.md  REPORT.docx  LICENSE  requirements.txt
firmware/  main.cpp  platformio.ini  secrets.example.h
verify.py  dashboard.py  static/index.html
demo_custody.csv  demo_anchor.json  demo_tampered.csv
images/    architecture.png  assembly.png  open_view.png  exploded.png
           demo_custody_timeline.png  dashboard.png
```

## Licence

MIT — see `LICENSE`. Copyright 2026 Sahil Thanveer Rai.
