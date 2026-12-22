# Technical Report — 26MSDFR022 Tamper-Evident Forensic Enclosure

**Course:** 1DFIS 2026 (ACTIVITY MNF)  
**Submission code:** 26MSDFR022  
**Repository:** https://github.com/hambubs/TAMPER-EVIDENT-FORENSIC-ENCLOSURE  
**Licence:** MIT (see `LICENSE`)

---

## 1. Abstract

This project is a portable evidence enclosure that produces an independently verifiable access history
for a stored mobile device. An ESP32-S3 inside a printed enclosure senses **lid opening** (reed switch),
**internal light** (LDR), **evidence presence** (four independent corner switches) and **motion**
(MPU6050-compatible IMU). Every event is written to an append-only SHA-256 hash chain on a microSD
card and tagged with an HMAC-SHA256 value. A standalone Python verifier (`verify/verify.py`)
recomputes the chain from the CSV and detects edits, deletions, reordering, truncation and rollback.
A serial dashboard (`interface/dashboard.py`) displays live state for bench bring-up.

The enclosure has a rear print-in-place hinge pinned with 1.75 mm filament, a front magnetic latch
that closes the reed switch, a light-tight lid with no aperture over the LDR, and a rear 2-pin
power-only feedthrough (no USB data path into the sealed box).

---

## 2. System architecture

```
              +-----------------------------+
   keypad --->|  ESP32-S3 (240 MHz, 3.3 V)  |---> microSD (SPI)  /custody.csv + NVS anchor
   switches ->|                             |---> red/green LEDs
   reed ----->|  event state machine        |---> serial dashboard (bench only)
   LDR ------>|  SHA-256 chain, HMAC-SHA256 |
   MPU ------>|  RTC (DS3231, timestamps)   |
              +-----------------------------+
                          |
                          v
             verify/verify.py (offline, no device needed)
```

| Layer | File | Role |
|---|---|---|
| Firmware | `firmware/src/main.cpp` (1078 lines) | sensing, custody state machine, hash chain, serial console |
| Build config | `firmware/platformio.ini` | ESP32-S3 DevKitC-1, 16 MB QIO flash, 8 MB octal PSRAM |
| Offline verifier | `verify/verify.py` (100 lines) | recomputes SHA-256 chain + HMAC, checks sequence and anchor |
| Demo data | `verify/demo_*` | valid log, tampered log, anchor snapshot, timeline plot |
| Dashboard | `interface/dashboard.py` (600 lines) | live serial view, roll/pitch from gravity, relative yaw |
| Hardware docs | `hardware/*.md` | wiring, bring-up checklist, measurement table, enclosure spec |
| Enclosure spec | `hardware/EVIDENCE_BOX.md` | dimensions, stack-up, clearances |

---

## 3. Hash-chain record format

Each microSD record has 18 CSV fields:

```
seq,boot_count,uptime_ms,utc,event,actor,custody_from,custody_to,lid,evidence_present,
light_mv,ax,ay,az,reset_reason,prev_hash,entry_hash,hmac
```

- `entry_hash = SHA256("DFIS2|" + first_16_fields)` — built in `logEvent()`.
- Row 1 uses `prev_hash = SHA256("DFIS-26MSDFR022-GENESIS-v2")`.
- `hmac = HMAC-SHA256(key, entry_hash)` — the key lives in `firmware/include/secrets.h`, which is
  git-ignored (`secrets.example.h` shows the expected fields).
- After each append the pair `(seq, entry_hash)` is checkpointed in ESP32 NVS, giving a rollback
  reference that does not depend on the SD card itself.

Tamper properties: editing any field breaks its own `entry_hash` and every later `prev_hash` link;
deleting or reordering rows breaks `seq` continuity; truncating or replacing the SD card is caught
by the NVS anchor (`PASS_WITH_SD_AHEAD` means the SD has valid records beyond the anchor).

---

## 4. Sensing logic

| Sensor | GPIO | Logic |
|---|---|---|
| Lid reed | 5 | internal pull-up; LOW = magnet present = lid closed, HIGH = lid open |
| Internal light | 6 (analog AO) | GL5528 module; supporting indicator only, never a tamper verdict alone |
| Evidence corners | 42, 41, 40, 39 | one roller switch each, pressed = LOW; `1111` = fully seated, partial mask **fails closed** |
| Motion | I²C 0x69 (SDA 8, SCL 9) | polled at 20 Hz; motion records are rate-limited and do not latch custody hold |
| RTC | I²C 0x68 (SDA 8, SCL 9) | DS3231 timestamps; coin cell not fitted until charger is verified |
| Keypad | rows 14–17, cols 2/18/21 | 12 keys (A/B/admin PINs, transfer keys) |
| MicroSD | CS 10, MOSI 11, SCK 12, MISO 13 | FAT32, only device on the bus |
| LEDs | green 4, red 47 | 330 Ω series, ~3.9 mA at 3.3 V |

Custody flow: A/B/admin PINs authorise handover; lid open, evidence removal, light and motion are
logged as `*_AUTHORIZED` events; `CUSTODY_COMMIT` closes a transfer; `AUTH_FAIL` counts failures.

---

## 5. Enclosure design

### 5.1 Overall geometry

- Outer size **166 × 86 × 59.2 mm** (base 58.0 mm + lid 1.2 mm), wall 1.2 mm, floor 1.2 mm, corner
  radius 3.0 mm. Overall height 59.2 mm.
- Vertical stack (z, mm): floor 0–1.2 · electronics bay 1.2–17.2 (16.0 mm clear) · switch plate
  17.2–18.4 · switch cups/body 18.4–28.4 · lever 28.4–30.4 · evidence plate 30.4–31.6 · evidence
  envelope 31.6–47.6 (155 × 75 × 16 mm assumed) · latch/reed zone 49.0–53.0 · magnet face 53.8 ·
  lid lip 54.4–58.0 · lid 58.0–59.2.
- Five printed parts: `base`, `lid_print`, `switch_platform_print`, `evidence_platform_print`,
  `reed_holder_print`, plus a test coupon `hinge_coupon` (see §7 for paths).

### 5.2 Rear hinge (opposite the latch)

- Four knuckles, 12 mm each, 0.4 mm axial gaps, **span 49.2 mm** at x 108.8–158 (rear-right).
- Pin **⌀1.75 mm filament** (nominal), bore **⌀2.05 mm** = 1.75 + 0.30 clearance.
- Barrel ⌀7.0 mm with the axis **3.5 mm outside the rear wall** (y 89.5, z 58.0) so the knuckles never
  cross the interior; base owns knuckles 0 and 2, lid owns 1 and 3 (interleaved).
- The hinge sits right-of-centre so the rear keypad-ribbon drop (x 68–98) crosses no knuckle.
- Pin is trimmed flush and CA-wicked at both bore ends so the lid cannot be pinned out.

### 5.3 Magnetic latch (front-left) and reed

- A latch on the hinge side cannot hold a lid closed, so the magnet-and-reed pair is on the **front
  lip**, x centre 35: magnet boss 24 × 7.9 × 4.2 mm (x 23–47, y 1.6–9.5), underside **z = 53.8**.
- Magnet 20 × 5 × 2 mm sits in a 20.6 × 5.6 × 2.2 mm pocket (0.3 mm/side epoxy, 0.2 mm roof).
- Reed 16 × 3 mm (assumed) in a solvent-welded holder 18 × 6.7 × 4 mm at x 26–44, y 1.2–7.9,
  z 49.0–53.0, channel 3.6 mm, glass centre z ≈ 51.1. Face-to-glass target gap **1.2 mm**.
- The holder is deliberately shallow (y ≤ 7.9) so it never overhangs the evidence edge (y ≥ 8),
  which would block vertical insertion of the evidence phone.

### 5.4 Light path

- The LDR module sits **under** the evidence-plate tongue and looks **up** through a 10 × 4 mm slot
  (x 54–64, y 3–7). Open lid → ambient light reaches the sensor; closed lid → dark.
- There is deliberately **no hole in the lid**: an aperture in the lid would admit light while closed
  and invert the lid-open signal. The lid is light-tight over the whole evidence area.
- Sensor wires drop through a dedicated notch (x 55–63) in the switch plate and ledge.

### 5.5 Power feedthrough

- Rear slot **12 × 8 mm** at x centre 23.2, z 2.5–10.5. It passes a 2-pin JST-XH plug only
  (housing 5.75 × 7.0 mm, fit UNVERIFIED) — no USB plug can mate, so the sealed box has no data path.
- The ESP32 `5V` pin measured 59 mV on USB power and is not used as a 5 V source. The box is powered
  from the single external 5 V feed; the 5 V pin of a level-shifted SD module may share that feed.

### 5.6 Keypad and wiring slots

- Keypad 76 × 69 mm on the lid top, 30 × 4 mm ribbon slot at the rear (x 68–98, y 77–81).
- Matching ribbon notches in both platforms and a gap in the perimeter ledge; the front notch is
  shared with the two reed leads (21 mm ribbon + 2 × 1.2 mm leads ≤ 30 mm).

### 5.7 Print settings (ABS)

0.24 mm layer · 0.6 mm line · 5 walls · 35 % gyroid · 5 top / 4 bottom · 260/265 °C nozzle · 110 °C
bed · no support · 15 mm brim. A previous v2 slice measured **97.820 g** (current hinge revision not
yet re-sliced). Solid volume of the current parts is **95.5 cm³** (≈ 99 g solid ABS).

---

## 6. Verification evidence (run 2026-12-21/22)

### 6.1 Mesh checks — all six STLs

| Part | Watertight | Bodies | Volume (mm³) | Extents (mm) |
|---|---|---|---|---|
| base | yes | 1 | 54 811 | 166 × 93 × 61.5 |
| lid_print | yes | 1 | 20 776 | 166 × 93 × 7.7 |
| switch_platform_print | yes | 1 | 8 195 | 162 × 80 × 4.2 |
| evidence_platform_print | yes | 1 | 8 352 | 160 × 80 × 11.2 |
| reed_holder_print | yes | 1 | 262 | 18 × 6.7 × 4.0 |
| hinge_coupon | yes | 1 | 3 148 | 50 × 24 × 8.0 |

Verified with `trimesh.load(..., process=True)`: `is_watertight == True`, `body_count == 1`.

### 6.2 Collision checks — 12 part pairs

Every pair was intersected in CAD and the result was **empty geometry** (zero volume):
lid/base · evidence plate/base · evidence plate/switch plate · switches/lid · evidence/lid ·
evidence/base · reed/lid · reed/base · reed/evidence · evidence/evidence plate ·
evidence plate/lid · evidence plate/switches.

### 6.3 Offline verifier

```
python verify/verify.py verify/demo_custody.csv \
  --key-hex 000102...1e1f --anchor-json verify/demo_anchor.json
PASS_WITH_SD_AHEAD: 5 valid record(s) beyond anchor

python verify/verify.py verify/demo_tampered.csv --key-hex ... --anchor-json ...
{ "ok": false, "result": { "kind": "hash_mismatch", "line": 1, "seq": 1,
  "detail": "expected b908ff8f..., found 1fe5f5c4..." } }
```

### 6.4 Bench bring-up (ESP32-S3 on COM6)

- Firmware builds and flashes (`pio run -e esp32-s3-devkitc-1 -t upload --upload-port COM6`).
- Stage 1 IMU test streamed live over COM6: acceleration ≈ (−251…−260, −76…−83, 886…893) mg,
  magnitude **926–934 mg**, period 100 ms (**20 Hz**), gyro raw counts changing.
  `MPU_STATUS=ID_UNVERIFIED_REGISTER_READ_OK` — register reads work; chip ID remains unverified.
- Uploads succeed over the CH343 bridge; the main firmware application banner is still silent on
  COM6 (diagnostic stages print normally). Open issue — see §8.

---

## 7. Reproducibility

```powershell
copy firmware\include\secrets.example.h firmware\include\secrets.h   # edit locally, git-ignored
pio run -e esp32-s3-devkitc-1
pio run -e esp32-s3-devkitc-1 -t upload --upload-port COM6
python interface\dashboard.py --port COM6
python verify\verify.py verify\demo_custody.csv --key-hex <64 hex> --anchor-json verify\demo_anchor.json
```

The repository contains only deliverables: firmware, verifier, dashboard, docs and renders. CAD
sources and print STLs are kept privately and are not part of this repository.

---

## 8. Limitations and UNVERIFIED items

| Item | Status |
|---|---|
| Filament actual diameter and printed bore fit | **UNVERIFIED** — print `hinge_coupon` first |
| Reed–magnet pull-in gap (1.2 mm target) and 1.0 mm lateral offset | **UNVERIFIED** — bench pull-in test before gluing |
| Reed glass 16 × 3 mm and magnet 20 × 5 × 2 mm | user-supplied dimensions; not yet caliper-verified |
| JST-XH housing passing the 12 × 8 slot | **UNVERIFIED** — dry fit before sealing |
| Main firmware serial banner on COM6 | open bug — app silent after ROM boot; diagnostic stages print |
| Keypad and microSD | not yet wired/bench-tested |
| Sliced mass of the hinge revision | not re-sliced; previous 97.820 g |
| Physical print, fit and drop test | not yet performed |
| IMU chip identity | register reads OK; `WHO_AM_I` not confirmed |
| Evidence envelope 155 × 75 × 16 mm | assumed |

---

## 9. Conclusion

The sensing, custody state machine, hash-chain logging, offline verifier and enclosure geometry are
implemented and internally verified: the demos reproduce the expected PASS and tamper verdicts, the
ESP32-S3 streams live IMU data at 20 Hz, and the exported enclosure parts are watertight,
non-colliding solids. The remaining work is physical: print the coupon and parts, verify the lid
latch geometry on the bench, wire the keypad and SD card, and resolve the main-firmware serial
silence.
