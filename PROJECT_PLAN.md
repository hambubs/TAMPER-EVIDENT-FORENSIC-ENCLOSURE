# 26MSDFR022 — Mobile Device Interface Tampering Detection System

> **Implementation update (10 Dec 2026):** the current build uses an ADXL345, 12-key two-person custody transfer, removable service deck and sealed electronics cover. The authoritative implementation files are `README.md`, `VERIFICATION.md`, `hardware/`, `firmware/`, `verify/` and `analysis/`. Older design sections below remain planning history.

> **Activity:** MNF / DFIS mini-project, December 2026
> **Domain:** A — Mobile Device Forensics
> **Student:** Sahil Thanveer RA · **Register:** 26MSDFR022 · **S. No.:** 22
> **Course grounding:** *Mobile and Network Forensics* (Sem 1, L-T-P-E 1-0-0-3, 30 h, 2 credits, CA:ESE 50:50) and *Mobile and Network Forensics Lab* (0-0-2-0, 36 h, 1 credit, CA 100)
> **Plan status:** v1.1, 3 Dec 2026 · **Submission date: UNVERIFIED** — confirm with faculty before using the calendar in §6.
> **v1.1 input:** independent embedded-hardware research pass (ESP-IDF v6.1.1 docs, NIST SP 800-86, FIPS 180-4, RFC 5905, Semtech SX1278). Adopted changes are summarised in §0.1.

---

## 0. The one-paragraph pitch

When a phone is seized, its evidential value depends on being able to show that nobody accessed it between seizure and examination. This project builds a portable ESP32-S3 **exhibit monitor**: it senses enclosure opening, SIM/SD-tray removal, USB connection and physical movement, then writes each event into an append-only **SHA-256 hash chain** with a calibrated timestamp. An independent Python verifier detects any edit, deletion, reordering, truncation or rollback of that log. The result is a tamper-evident **access history for a stored mobile device** — not a phone-unlocking tool.

That framing is deliberate: it turns a generic sensor exercise into a mobile-forensics instrument, which is what the "strong forensic relevance" band of the rubric is asking for.

### 0.1 What the research pass changed

| # | Change | Why it matters |
|---:|---|---|
| 1 | **Build the verifier before the hardware** | The integrity half of the demo exists even if parts arrive late; test all seven failure classes on synthetic chains first |
| 2 | **Hall sensor as the primary lid sensor; reed as fallback** | Hall is solid-state and bounce-free; reed is passive and cheapest. Buy whichever is in stock — do not wait for a specific part |
| 3 | **MPU6050 may be end-of-life — confirm stock; ADXL345 is the fallback** | The vendor product page returned 404; do not design around an unavailable part |
| 4 | **`f_sync` after every append + reset-reason/brownout logging** | Makes power-loss recovery deterministic instead of flaky |
| 5 | **Skip Secure Boot, Flash Encryption and secure elements** | Zero rubric marks, high brick risk, hours of eFuse provisioning; mention as stretch only |
| 6 | **Cut the full 54-run matrix to 6 scenarios if the deadline tightens** | 54 runs is a lot for one student in December; the MVP still covers every failure class |
| 7 | **Declare sensor-wire-cut and out-of-coverage access as limitations** | They are false negatives the design cannot detect; saying so earns credibility |

---

## 1. What is actually being marked

### 1.1 Your row, verbatim from the sheet

| Field | Value |
|---|---|
| S. No. | 22 |
| Register Number | 26MSDFR022 |
| Student Name | SAHIL THANVEER RA |
| Project Domain | A — Mobile Device Forensics |
| Project Title | **Mobile Device Interface Tampering Detection System** |
| Project Objective | Detect selected physical interface or enclosure-state changes and preserve tamper alerts |
| Additional project-specific items | Relevant sensor module (e.g., MPU6050, DHT22, reed switch or accelerometer); **sensor calibration and timestamp routine** |
| Expected Deliverables | Working ESP32-S3 prototype; circuit/block diagram; complete source code; sample timestamped evidence dataset; forensic analysis and interpretation; integrity/validation demonstration where applicable; project report; demonstration video; viva |

Source: `VISHNU ACTIVITY MNF_1DFIS_DEC_2026.xlsx`, Sheet1, row 23.

### 1.2 The nine deliverables

1. Working ESP32-S3 prototype
2. Circuit / block diagram
3. Complete source code
4. Sample timestamped evidence dataset
5. Forensic analysis and interpretation
6. Integrity / validation demonstration
7. Project report
8. Demonstration video
9. Viva

### 1.3 The 15-mark rubric

| Criterion | Marks | Excellent band (what you must hit) |
|---|---:|---|
| Problem Definition | 2 | Clear problem, objectives and **strong forensic relevance** |
| Hardware Design | 3 | Fully functional integration and **sound design** |
| Programming | 4 | Complete, reliable implementation and **successful demonstration** |
| Evidence Acquisition and Analysis | 4 | Accurate acquisition, preservation, **integrity validation** and **meaningful forensic interpretation** |
| Documentation and Viva | 2 | Comprehensive documentation and confident technical explanation |
| **Total** | **15** | |

Source: same sheet, cells J2:N7.

**Reading of the rubric:** 8 of the 15 marks are in Programming + Evidence. A beautiful enclosure with a weak log scores badly. A breadboard with a rigorous, demonstrably tamper-evident log scores well. Spend your time accordingly.

---

## 2. Forensic framing: from "sensor project" to "exhibit integrity"

### 2.1 The real problem

A seized mobile device passes through several hands: seizing officer → evidence locker → transport → examiner. Existing controls (sealed bags, locker keys, signatures) record **who was authorised**, not **what physically happened to the device**. A custodian can open a bag, eject a SIM tray, plug in a cable, or move the phone, then reseal it. If the device is later found altered, there is no independent record of when the access occurred.

The instrument fills that gap: it is a **black-box access recorder for the exhibit**, independent of the phone's own locks.

### 2.2 Threat model

| Element | Definition |
|---|---|
| **Asset** | The integrity of the seized mobile device and the credibility of its access history |
| **Adversary** | Someone with physical access to the storage container — not a nation-state attacker |
| **Capabilities** | Open the container, remove the SIM/SD tray, connect/disconnect USB, lift or move the device, cut power, remove the SD card |
| **Goal** | Access the device, or alter the access record, without it being noticed |
| **Out of scope** | Unlocking the phone, extracting content, defeating encryption, network attacks |
| **Trust boundary** | The ESP32-S3, its firmware and its SD card are assumed honest at acquisition time; the verifier is run on a separate host |

### 2.3 Research question

> Can a low-cost microcontroller produce a **time-anchored, tamper-evident** record of physical access to a mobile device that survives reboot and power loss, and whose modification is detectable **without trusting the recording device**?

### 2.4 What this project is not

- Not a phone-unlocking, jailbreak or forensic-extraction tool.
- Not a content logger — it records **physical events**, never personal data.
- Not a certified instrument — it is **tamper-evident**, not tamper-proof, and the report must say so.
- Not covert surveillance — it is used on a device you own or are authorised to handle.

---

## 3. Scope

**In scope**

- Four sensing channels: enclosure, tray, USB, motion.
- Append-only hash-chained event log on microSD.
- Calibration routine and timestamp/uncertainty routine.
- Independent Python verifier with explicit failure classes.
- A 54-run test matrix (18 scenarios × 3 repeats) producing the evidence dataset.
- Report, demo video, viva preparation.

**Out of scope (state this in the report)**

- Cellular/IMSI interception, app-data extraction, cloud artefacts.
- RF/wireless monitoring (that is Domain B).
- Custom PCB fabrication; a dev board + breadboard/perfboard is acceptable.
- Long-term field deployment.

**Stretch (only if the core is finished)**

- Firmware hash logged at boot.
- OLED status display.
- Battery operation with brown-out detection.

---

## 4. System design

### 4.1 Block diagram

```
   PROTECTED ENCLOSURE (project box holding a test phone)
   ┌──────────────────────────────────────────────────────┐
   │  [Reed switch + magnet]  ── lid/seam open/closed     │
   │  [Micro switch]          ── SIM/SD tray present      │
   │  [VBUS divider]          ── USB cable present        │
   │  [MPU6050, I2C]          ── motion / orientation     │
   └───────────────┬──────────────────────────────────────┘
                   │ GPIO / I2C
            ┌──────▼───────┐
            │  ESP32-S3    │──► buzzer + LED (local alert, latched)
            │  firmware    │──► microSD: boot_<id>.csv + head.txt
            └──────┬───────┘
                   │ USB serial (export / ACK / status)
            ┌──────▼───────┐
            │ PC verifier  │  recomputes chain, compares anchor
            │  (Python)    │  PASS / hash_mismatch / broken_link /
            └──────────────┘  seq_gap / truncated / rollback / fork
```

### 4.2 Sensing channels

| Ch | Sensor | Event | Forensic meaning | Known limitation |
|---|---|---|---|---|
| CH1 | Reed switch **or Hall sensor** + magnet on lid | `TAMP` when the magnetic circuit opens | Enclosure was opened | A strong external magnet can spoof either; reed adds contact bounce, Hall needs a continuous 3.3 V supply |
| CH2 | Micro switch on tray | `TAMP` when tray leaves seat | SIM/SD tray was removed | Switch placement must not block the tray |
| CH3 | Resistive divider on USB VBUS | `TAMP` on cable insert, `NORM` on removal | A host was connected to the device | Does not identify the host |
| CH4 | MPU6050 accelerometer/gyro | `TAMP` on motion/impact above threshold | Device was lifted, moved or dropped | Vibration can cause false positives |

**Sensor choice (CH1):** a reed switch is passive — zero quiescent current — and the cheapest option. A **digital Hall switch** (A3144/OH3144 class) is solid-state and bounce-free but draws continuous current and needs a 3.3 V rail; its open-collector output needs a pull-up. Do **not** substitute a *linear* Hall sensor (SS49E class) — it outputs an analog voltage and needs an ADC threshold, so it is not a drop-in replacement. Either the reed or the digital Hall switch satisfies the objective; buy whichever is in stock, and the firmware debounces both.

**Design note:** the sheet says "selected physical interface or enclosure-state changes". Four channels is enough to be credible and still buildable in the time available. If the deadline moves earlier, cut to CH1 + CH3 (the strongest two) and document the cut.

### 4.3 Pin map

Constraints below are **verified from the ESP32-S3 datasheet v2.2** (see Appendix A). Verify the exposed pins against your specific board's schematic — DevKitC-1 clones differ.

| Function | GPIO | Direction | Why this pin |
|---|---:|---|---|
| I2C SDA (MPU6050) | 8 | I/O | Safe; not strapping, not USB, not UART0, not in-package flash/PSRAM |
| I2C SCL (MPU6050) | 9 | Output | Same |
| Reed switch | 4 | Input, pull-up | Safe; active LOW when magnet present |
| Tray micro switch | 5 | Input, pull-up | Safe; active LOW when tray seated |
| USB VBUS sense | 6 | Input | Safe digital input from divider |
| Buzzer | 7 | Output | Safe |
| Status LED | 21 | Output | Safe; avoids the onboard RGB LED pin on many boards |
| microSD CS | 10 | Output | Safe |
| microSD MOSI | 11 | Output | Safe |
| microSD CLK | 12 | Output | Safe |
| microSD MISO | 13 | Input | Safe |

**Pins deliberately avoided**

| Pins | Reason |
|---|---|
| GPIO0, 3, 45, 46 | Strapping pins — affect boot mode / VDD_SPI / JTAG at reset |
| GPIO19, 20 | USB Serial/JTAG interface (USB D−/D+) |
| GPIO39–42 | JTAG interface |
| GPIO43, 44 | UART0 TX/RX (serial console) |
| GPIO26–32 | SPI flash pins on common modules — verify your board |
| GPIO33–37 | Octal PSRAM data/DQS on N16R8-class modules |
| ADC2 channels | Unusable while Wi-Fi is active — use ADC1 or digital inputs for analog sensing |

**VBUS divider design (formula, not a fixed value):**

```
Vout = Vbus × R2 / (R1 + R2)
```

Choose R1/R2 so that `Vout` at 5.0 V is comfortably below 3.3 V (leave margin for tolerance and transients). Measure the actual resistors with a multimeter and store the measured ratio in the calibration file. Add a clamp (e.g., 3.3 V zener) if the board pin is not 5 V tolerant — the ESP32-S3 GPIOs are 3.3 V devices.

**Power precaution:** SD cards draw current spikes during writes. Put a bulk capacitor across the SD module's 3.3 V/GND (start around 100 µF and size it from the observed transient — this is a design choice, not a datasheet constant) and keep the ground return short. If the board browns out during writes, power the SD module from a separate 3.3 V regulator.

### 4.4 Evidence record format

One ASCII line per record, `\n` terminated:

```
seq,boot_id,uptime_us,utc_ms,sync_age_ms,type,channel,value,flags,ref,prev_hash,hash
```

| # | Field | Type | Meaning |
|---:|---|---|---|
| 1 | `seq` | uint32 | Strictly increasing, starts at 1 per chain (not per boot) |
| 2 | `boot_id` | 16 hex | Random 64-bit value generated on first boot, stored in NVS |
| 3 | `uptime_us` | uint64 | Monotonic microseconds since boot |
| 4 | `utc_ms` | int64 | UTC milliseconds; `0` if never synced |
| 5 | `sync_age_ms` | uint32 | Age of the last NTP sync at event time; `0xFFFFFFFF` if never |
| 6 | `type` | enum | `BOOT`, `TAMP`, `NORM`, `CAL`, `ACK`, `SYNC`, `ERR`, `RECOVER` |
| 7 | `channel` | uint8 | 0 = system, 1–4 = sensing channels |
| 8 | `value` | int32 | Channel-specific integer (switch state, motion magnitude, cal version) |
| 9 | `flags` | 4 hex | Bit 0 = UNSYNCED, bit 1 = LATCHED, bit 2 = RECOVERED, rest reserved |
| 10 | `ref` | 64 hex | Auxiliary artefact hash (firmware, calibration file) or 64 zeros |
| 11 | `prev_hash` | 64 hex | Previous record's `hash`, or the genesis value |
| 12 | `hash` | 64 hex | `SHA256("DFIS1|" + fields 1–11 as stored)` |

**The single most important implementation rule:** the verifier must hash the **raw stored bytes** of fields 1–11, not a re-serialized version. Read the line, split at the last comma, hash the prefix exactly as it sits in the file. This removes every JSON-canonicalization and float-formatting bug from the design.

**Genesis:**

```
GENESIS = SHA256("DFIS-26MSDFR022-GENESIS-v1")
```

Domain separation (`"DFIS1|"`) prevents these bytes from being valid in another protocol.

**Example (hashes shortened for readability):**

```
1,9f3c2a7b41d05e88,0000000000123456,1764800000123,00000042,BOOT,00,0,0001,<64hex>,<genesis>,<hash>
2,9f3c2a7b41d05e88,0000000010456789,1764800000134,00000053,TAMP,01,1,0002,<64hex>,<hash1>,<hash2>
```

### 4.5 Hash chain and anchor

```
hash_n = SHA256("DFIS1|" + prefix_n)
prefix_n = seq,boot_id,uptime_us,utc_ms,sync_age_ms,type,channel,value,flags,ref,prev_hash
```

**Verification algorithm (implement once in Python, mirror it on-device for self-test):**

1. Read genesis.
2. For each line: split at last comma; recompute hash over the prefix; compare.
3. Check `prev_hash` equals the previous line's `hash` (genesis for the first line).
4. Check `seq` increments by exactly 1.
5. Check the last `seq`/`hash` against the external anchor.
6. Report the **first** failure with line number, seq, expected and actual values.

**Failure classes**

| Class | Cause |
|---|---|
| `hash_mismatch` | A field in a record was edited |
| `broken_link` | A record was deleted, inserted or reordered |
| `seq_gap` | A record is missing (sequence jump) |
| `truncated` | File is shorter than the anchor |
| `rollback` | File's last seq is lower than the anchor's seq |
| `fork` | Anchor seq exists but its hash differs |
| `unknown_genesis` | Wrong or missing genesis value |

**The anchor problem (say this in the viva):** a hash chain alone cannot detect **tail truncation** — delete the last five lines and the remaining chain is still internally valid. Fix: write `head.txt` after each record with `seq,hash,utc_ms`, atomically (`head.tmp` → flush → rename). Mirror the anchor over serial on every boot and on `EXPORT`, so the host log holds a second copy. The report must state that without an external anchor, tail truncation is undetectable.

### 4.6 Timestamp and uncertainty routine

The sheet explicitly asks for a "timestamp routine". This is where most marks are won or lost.

| Step | Implementation |
|---|---|
| Monotonic base | `esp_timer_get_time()` — microseconds since boot, unaffected by wall-clock changes |
| Wall clock | NTP at boot and periodically; record `sync_uptime_us`, `utc_ms`, round-trip time |
| Per-event UTC | `utc_ms = sync_utc_ms + (uptime_us − sync_uptime_us) / 1000` |
| Sync age | `sync_age_ms = (uptime_us − sync_uptime_us) / 1000` |
| Drift | Compare NTP elapsed vs monotonic elapsed over a ≥30 min window; store `drift_ppm` |
| Uncertainty | `uncertainty_ms = sync_age_ms × |drift_ppm| / 10^6 + rtt_ms / 2` |
| Never synced | `utc_ms = 0`, `sync_age_ms = 0xFFFFFFFF`, flag `UNSYNCED` |
| Reboot | New `boot_id`; uptime resets; chain continues from the persisted head |
| Backfill | **Never.** Unsynced events keep `utc_ms = 0` and are interpreted from monotonic order |

**Why this is defensible:** you are not claiming millisecond accuracy. You are recording the clock's **provenance and uncertainty** per event, which is exactly what a forensic report should do. The drift measurement and the unsynced flag become analysis results, not hidden assumptions.

### 4.7 Calibration routine

| Item | Method | Stored in `calibration.json` |
|---|---|---|
| IMU bias | N samples at rest; mean and standard deviation per axis; reject the run if motion is detected | Offsets, noise floor, sample count, timestamp |
| Switch bounce | Actuate each switch N times; measure bounce duration; set debounce above the observed maximum | Max bounce, chosen debounce, test count |
| VBUS divider | Measure R1/R2 with a multimeter; compute the actual ratio; compare ADC reading to a multimeter reference | Measured resistances, ratio, reference voltage |
| Clock | ≥30 min NTP-vs-monotonic comparison | Drift ppm, window length, RTT |
| Chain | Hash `calibration.json` and log a `CAL` record with `ref = cal_hash` | Cal file hash |

All counts and windows above are **starting design parameters**, not datasheet constants. Record the final values and the reason for each in the report. The key forensic property is that **calibration is itself chained** — you can prove which calibration produced which records.

### 4.8 Storage, power loss and recovery

- microSD, FAT32, one file per boot: `/evidence/boot_<boot_id>.csv`.
- Append, then `fflush` + `fsync` before the next record (or a documented batch policy with an exposure window). In ESP-IDF, consider `CONFIG_FATFS_IMMEDIATE_FSYNC` so every `f_write`/`f_close` is flushed.
- Log `esp_reset_reason()` in the `BOOT` record, including `ESP_RST_BROWNOUT` — a brownout is itself evidence of a power event.
- Enable the task and interrupt watchdogs. A hung SD write must reset the device, not hang silently.
- `head.txt` updated atomically after each record.
- NVS backup of `seq`/`hash` (write frequency is a wear trade-off — document it).
- **Boot recovery:** read `head.txt`; verify the last complete line. If the head is missing/corrupt, scan backwards for the last valid line. If neither is usable, start a new chain and log `RECOVER` with the reason.
- **Partial last line** (power cut mid-write): discard it and log `RECOVER` on the next boot. This is a tested scenario, not an accident.

### 4.9 Tamper-alert latching

The objective says **preserve tamper alerts**. A log entry is not enough if the device reboots and the buzzer stops.

- `tamper_latched` flag in NVS + RTC memory.
- Set on any `TAMP` event; buzzer/LED continue until acknowledged.
- Cleared only by `ACK <operator-initials>`, which writes an `ACK` record **first**, then clears the latch.
- An `ACK` cannot be silent: it is a chained record with an operator ID.

This is a small feature that directly answers the "preserve tamper alerts" clause and gives you something concrete to demo.

### 4.10 Design decision log (use this in the viva)

| # | Decision | Why |
|---|---|---|
| D1 | Frame as **exhibit integrity**, not generic sensing | Makes forensic relevance explicit (2-mark criterion) |
| D2 | CSV + raw-byte hashing, not JSON | No canonicalization ambiguity on an MCU; the verifier hashes exactly what is stored |
| D3 | Hash chain + external anchor, not a blockchain | Sufficient, explainable, buildable; the anchor solves the truncation gap |
| D4 | NTP + monotonic timer, not an RTC | Cheaper; uncertainty is measured and documented; an RTC is an optional upgrade |
| D5 | microSD, not internal flash only | Removable evidence medium; easier acquisition and hashing |
| D6 | PlatformIO + Arduino framework | Reproducible builds and unit tests; the same framework the sheet allows. The sketch remains Arduino-IDE compatible if faculty require it |
| D7 | Four channels, not one | Covers enclosure **and** interfaces; still buildable before the deadline |

---

## 5. Bill of materials

| # | Item | Qty | Purpose | Price status |
|---:|---|---:|---|---|
| 1 | ESP32-S3 DevKitC-1 (N16R8 or N8R8) | 1 | Controller | **₹900** — KB inventory note dated 2026-08-11; vendor-dependent |
| 2 | MPU6050 GY-521 **or ADXL345** | 1 | Motion/orientation | UNVERIFIED — MPU6050 vendor page returned 404 (possible EOL); confirm stock first |
| 3 | Reed switch (glass, NO) **or digital Hall switch (A3144/OH3144 class)** + small magnet | 2 sets | Lid/seam detection | UNVERIFIED — buy whichever is in stock; a linear SS49E is not a substitute |
| 4 | Micro switch (SPDT) | 2 | Tray detection | UNVERIFIED |
| 5 | Resistors for divider | 1 set | VBUS sensing | UNVERIFIED |
| 6 | microSD SPI module + 8–32 GB card (FAT32) | 1 | Evidence storage | UNVERIFIED |
| 7 | Active buzzer | 1 | Local alert | UNVERIFIED |
| 8 | LED + resistor | 2 | Status | UNVERIFIED |
| 9 | Breadboard + jumper wires | 1 set | Prototype | UNVERIFIED |
| 10 | Project box (the "protected enclosure") | 1 | Physical demo | UNVERIFIED |
| 11 | USB-C data cable | 1 | Power + serial | UNVERIFIED |
| 12 | Multimeter | 1 | Calibration | UNVERIFIED |
| 13 | Optional: INA219, DS3231, OLED | — | Stretch only | UNVERIFIED |

**Budget rule:** the only figure I can verify is the ₹900 board price from the KB. Fill every other price from the actual vendor at order time and put the dated quote in the report appendix. Do not present an invented total.

**Ordering priority if stock is tight:** board → reed switch → microSD module → micro switch → MPU6050 → buzzer/LED. CH1 + CH3 alone already satisfy the objective.

---

## 6. Build plan

**Deadline is UNVERIFIED.** The calendar below assumes submission at the end of December 2026. If the actual date is earlier, use the cut-down path at the end of this section.

**Sequencing rule: verifier first, sensors second.** A passing chain on synthetic data plus a recorded failure transcript is already evidence for the Integrity criterion — and it is the part that survives a late-parts week.

### Week 1 — 3–9 Dec: define and procure

| Day | Task | Output |
|---|---|---|
| 1 | Confirm submission date, demo slot and rubric interpretation with faculty | Written confirmation |
| 1 | Check lab stock; order missing parts today | Order confirmation |
| 2 | Validate toolchain: PlatformIO `espressif32` + blink + serial on the ESP32-S3 | Screenshot / serial log |
| 3 | Draw block diagram, pin map and threat model | `docs/design.md` |
| 4 | Freeze the record schema and verifier spec | `docs/schema.md` |
| 5 | Write the Python verifier + tests for all seven failure classes on synthetic chains | `verify.py`, seven passing failure tests |
| 6–7 | Breadboard switches and divider; I2C scan when the IMU arrives | Photos, scan output |

### Week 2 — 10–16 Dec: build

| Task | Output |
|---|---|
| Firmware modules: `sensors`, `timebase`, `chain`, `storage`, `cli` | Compiling firmware |
| Run the failure matrix on synthetic chains **before** wiring every sensor | Seven FAIL transcripts for the demo video |
| Calibration routine + first `CAL` record | `calibration.json` + chain entry |
| One hour of baseline logging; count false positives | Baseline dataset |
| First end-to-end `EXPORT` + verifier PASS | Verifier transcript |
| Draft report §3–4 (design, implementation) | Draft |

### Week 3 — 17–23 Dec: test and analyse

| Task | Output |
|---|---|
| Run the full test matrix (18 scenarios × 3) | `TEST_MATRIX.csv` filled |
| Tamper tests: edit, delete, reorder, truncate, rollback | Verifier failure transcripts |
| Fix bugs; re-run affected scenarios | Regression log |
| Analysis: event counts, detection latency, false positives, clock uncertainty | Analysis chapter |
| Draft report §5–7 (testing, analysis, integrity) | Draft |

### Week 4 — 24–30 Dec: package

| Task | Output |
|---|---|
| Freeze the dataset; SHA-256 manifest of every artefact | `MANIFEST.sha256` |
| Complete and proofread the report | PDF |
| Record the 3-minute demo video + a backup take | MP4 |
| Viva rehearsal against the question bank | Rehearsal notes |
| Submit with at least one day of buffer | Submission receipt |

### If the deadline is earlier

Cut to the **MVP**: CH1 (reed) + CH3 (USB), hash chain + anchor + verifier, 6 scenarios (N-01, T-01, T-04, I-01, I-02, I-03). Drop CH2/CH4, the OLED and the firmware hash. Document the cut in the report as a scope decision, not a failure.

---

## 7. Test and evidence dataset

The full matrix is in `TEST_MATRIX.csv` (18 scenarios × 3 repeats = 54 runs).

**If the deadline tightens:** run the 6-scenario MVP (N-01, T-01, T-04, I-01, I-02, I-03). It still covers a normal run, two tamper channels and four failure classes. Document the cut as a scope decision, not a failure.

**Dataset hygiene**

- One folder per run: `runs/<scenario>/<run>/` containing the chain CSV, `head.txt`, `calibration.json`, a photo, and the ground-truth note.
- Ground truth is recorded **by hand, independently of the device**: wall-clock start/end, scenario ID, operator, what was actually done.
- Never edit a raw run. Analysis works on copies.
- At freeze time, hash every artefact into `MANIFEST.sha256` and include the manifest in the report appendix.

**What "good" looks like**

- Every scripted tamper produces exactly the expected event(s), with no unexplained extras.
- The verifier passes on all untampered runs and fails on the correct record for every tampered run.
- False positives are counted honestly and explained (magnet spoof, vibration, connector wiggle).
- Clock uncertainty is reported per run, not hidden.

---

## 8. Rubric mapping

| Criterion | Marks | Evidence you will point to | Where |
|---|---:|---|---|
| Problem Definition | 2 | Exhibit-integrity problem, threat model, research question, explicit non-goals | Report §1–2; viva Q1–3 |
| Hardware Design | 3 | Block diagram, pin map with datasheet justification, BOM, calibration data, working breadboard, photos | Report §3; demo video 0:20–0:50 |
| Programming | 4 | Modular firmware, self-test, error handling, recovery, live successful demo | Repo + demo video 0:50–1:20 |
| Evidence Acquisition and Analysis | 4 | 54-run dataset, ground truth, chain verification, tamper-failure classes, interpretation, limitations | Report §5–7; demo 1:20–2:50 |
| Documentation and Viva | 2 | Complete report, video, confident answers, decision log | Report + viva |

---

## 9. Report outline

1. **Abstract** — problem, method, result, limitation (half page).
2. **Introduction** — seizure-to-examination gap; aim; objectives; scope.
3. **Background** — mobile forensic lifecycle (syllabus Module 1), exhibit integrity, tamper-evident logging, hash chains. Cite Altheide & Carvey (2020) and Lessard & Kessler (2022) from the syllabus reading list.
4. **Requirements and design** — functional/non-functional requirements, threat model, block diagram, pin map, BOM, design decisions.
5. **Implementation** — firmware architecture, record schema, chain construction, timestamp routine, calibration, storage/recovery, latching.
6. **Testing and results** — test matrix, dataset, false positives, detection latency, power-loss recovery.
7. **Forensic analysis and interpretation** — what an access record means, how to read it, what it cannot prove, uncertainty.
8. **Integrity validation** — verifier design, failure classes, live tamper demonstration, anchor limitations.
9. **Discussion and limitations** — threats to validity, cost, scalability, future work.
10. **Conclusion**.
11. **References** — syllabus books + datasheets + standards (FIPS 180-4 for SHA-256).
12. **Appendices** — A: code listing; B: calibration sheet; C: ground-truth log; D: chain export + manifest; E: verifier output.

---

## 10. Demo video shot list (3 minutes)

| Time | Shot |
|---|---|
| 0:00–0:20 | The problem: a seized phone in a box; who touched it? |
| 0:20–0:50 | Hardware tour: board, sensors, SD, enclosure; block diagram overlay |
| 0:50–1:20 | Live tamper: open lid, eject tray, plug USB → events appear on serial/LED |
| 1:20–1:50 | Export the chain; verifier says **PASS** |
| 1:50–2:20 | Edit one byte → verifier reports `hash_mismatch` at the exact seq |
| 2:20–2:45 | Delete a line → `broken_link`; truncate the tail → `truncated` vs anchor |
| 2:45–3:00 | What it proves and what it does not; one-sentence conclusion |

Record a backup take. Keep the terminal font large enough to read on a phone.

---

## 11. Viva question bank

1. **Why a hash chain instead of a plain log?** A plain log can be edited silently. Linking each record to its predecessor makes edits, deletions and reordering detectable without a secret key.
2. **What can your chain not detect?** Tail truncation without an external anchor; a full rewrite with a recomputed chain; firmware compromise; theft of the whole device. Each has a stated mitigation or is declared out of scope.
3. **Why SHA-256?** Standard 256-bit digest (FIPS 180-4), hardware-accelerated on the ESP32-S3, and verifiable by anyone without key management.
4. **Why not a MAC or signature?** A MAC needs a secret on the device, which an attacker with physical access may extract. A signature needs a key pair and secure provisioning. The chain gives tamper-evidence; authenticity would be the next step.
5. **How do you trust the timestamps?** NTP at boot, a monotonic timer, sync age, measured drift and a per-event uncertainty. Unsynced events are flagged and never backfilled.
6. **What happens on reboot or power loss?** New `boot_id`, uptime resets, the chain continues from the persisted head, and a partial last line is discarded and logged as `RECOVER`.
7. **How do you prove the sensor was calibrated?** A `CAL` record whose `ref` is the hash of `calibration.json`; the calibration is itself in the chain.
8. **Why these GPIOs?** They avoid the strapping pins, USB, UART0 and the in-package flash/PSRAM pins, per the ESP32-S3 datasheet.
9. **What are your false positives and false negatives?** Magnet spoof and vibration cause false positives; a carefully positioned magnet or a disconnected sensor causes false negatives. Both are tested and reported.
10. **How would you attack your own device?** Cut power mid-event, edit the SD file, replace it with an older copy, or reflash the firmware. The first three are tested; the fourth is a declared limitation.
11. **What is the evidential weight?** It is a tamper-evident access log, not a certified instrument. It corroborates seals, photographs and chain-of-custody forms.
12. **Why not just a lock?** A lock records authorisation, not an access history. This records when and through which interface access occurred.
13. **What is your sampling rate and what can you miss?** Switches are interrupt-driven; the IMU is polled. A very short contact bounce or a sub-threshold movement can be missed; the chosen thresholds and the residual risk are documented.
14. **What does it cost?** The board is ₹900 (KB, Aug 2026); the rest is costed from vendor quotes at order time. The design targets a low-cost, reproducible build.
15. **Ethics and legality?** Only devices you own or are authorised to handle; no content capture; data minimisation; disclosure to the owner; chain-of-custody documentation.

---

## 12. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Parts arrive late | Medium | High | Order day 1; start with lab stock; MVP path ready |
| SD module browns out | Medium | High | Bulk capacitor; separate 3.3 V regulator; test power-loss recovery |
| Pin conflict on the specific board | Medium | Medium | Verify the board schematic; avoid the documented pin groups; keep the pin map in one header |
| Chain canonicalization bug | Medium | High | Hash raw stored bytes; cross-test Python vs firmware on identical records |
| Clock drift / no NTP | High | Medium | Report uncertainty; flag unsynced; optional RTC as stretch |
| False positives | High | Medium | Debounce, thresholds, calibration, honest reporting |
| Magnet spoof | Medium | Medium | Declared limitation; test T-08; recommend a sealed enclosure |
| Deadline moves earlier | Medium | High | MVP cut-down path in §6 |
| Report written last | High | High | Draft §3–4 in week 2, §5–7 in week 3 |
| MPU6050 unavailable / EOL | Medium | Medium | ADXL345 fallback; confirm stock before ordering; do not design around a single part |
| 54-run matrix eats the calendar | High | Medium | 6-scenario MVP path; log the cut as a scope decision |
| Secure Boot attempt bricks the board | Low | High | Skip it; document as future work only |
| Hung SD write freezes the device | Medium | High | `f_sync` after append; task + interrupt watchdogs; brownout logging |
| Over-scoping the enclosure | Medium | Medium | Project box, not custom fabrication |

---

## 13. Ethics and legal handling

- Instrument only a device you own or have **written authorisation** to handle. The demo uses a spare/dummy phone.
- Record **physical events only** — no messages, contacts, images, accounts or location.
- If a real phone is used, disclose the monitoring to its owner and document consent.
- Follow the programme's chain-of-custody teaching (PO2 / CO4): label, seal, hash, log every transfer.
- Do not describe the device as "court-admissible" or "certified". Say **tamper-evident** and discuss evidential weight.
- Keep the raw dataset read-only after freeze; analyse copies.

---

## 14. Limitations

- **Not tamper-proof.** A determined attacker with physical access to the ESP32-S3 and SD card can reflash the firmware or rewrite the chain. The anchor and the seal raise the cost; they do not eliminate the risk.
- **Tail truncation** is undetectable without the external anchor (`head.txt` + serial/host copy).
- **Clock accuracy** depends on NTP availability. Without it, only monotonic ordering is reliable; UTC is flagged invalid.
- **Sensor coverage** is limited to four channels. A careful attacker can access the device without triggering them (e.g., through a seam the reed switch does not span).
- **Sensor-wire cut is a false negative.** A disconnected switch or Hall sensor reads as "no event"; the design cannot distinguish a cut wire from a calm enclosure. A supervised loop (end-of-line resistor) would be the fix, but it is out of scope here.
- **Firmware authenticity is not proven.** Without Secure Boot, a reflashed device can produce a chain that verifies. The chain proves the log was not edited after the fact — not that the firmware that wrote it was genuine.
- **The anchor is only as good as its second copy.** If both the SD card and the serial host log are lost, tail truncation is undetectable.
- **Magnet spoofing** of the reed switch is possible and is tested as a known weakness.
- **Single prototype, lab conditions.** No field trial, no long-duration reliability data, no environmental testing.
- **MPU6050 register-level configuration is UNVERIFIED in this plan.** Read the vendor datasheet/register map at implementation time; do not copy register values from a blog.
- **Prices other than the ₹900 board are UNVERIFIED.** Use dated vendor quotes.
- **The submission date is UNVERIFIED.** The calendar in §6 is an assumption.

---

## Appendix A — Verified constants and sources

| Constant | Value | Source | Status |
|---|---|---|---|
| ESP32-S3 programmable GPIOs | 45 | Espressif *ESP32-S3 Series Datasheet* v2.2, p. 4 | VERIFIED |
| Strapping GPIOs | GPIO0, GPIO3, GPIO45, GPIO46 | Same, p. 32 | VERIFIED |
| Strapping defaults | GPIO0 weak pull-up (1); GPIO3 floating; GPIO45 weak pull-down (0); GPIO46 weak pull-down (0) | Same, p. 32 | VERIFIED |
| Boot mode | GPIO0=1 → SPI boot; GPIO0=0 and GPIO46=0 → joint download boot | Same, p. 33 | VERIFIED |
| ADC restriction | ADC2 channels cannot be used simultaneously with Wi-Fi | Same, p. 59 | VERIFIED |
| GPIO restrictions | GPIO0/3/45/46 strapping; GPIO19/20 USB Serial/JTAG; GPIO39–42 JTAG; GPIO43/44 UART0; GPIO33–37 high data lines | Same, §2.3.4 "Restrictions for GPIOs and RTC_GPIOs" | VERIFIED |
| ADC hardware | Two 12-bit SAR ADCs, 20 analog channels | Same, p. 59 | VERIFIED |
| Octal PSRAM pins | GPIO33–GPIO37 (DQ4–DQ7, DQS/DM) | Same, p. 31 | VERIFIED |
| SHA-256 hardware acceleration | Present on ESP32-S3 (AES/SHA/RSA) | KB: `docs/pqc_puf_validation_esp32s3.md` §4.3, citing Espressif TRM | VERIFIED (secondary) |
| SHA-256 digest length | 256 bits / 32 bytes | FIPS 180-4 (definitional) | VERIFIED |
| ESP32-S3 kit price | ₹900 | KB: `docs/pqc_puf_validation_esp32s3.md` §4.1, inventory note dated 2026-08-11 | VERIFIED (point-in-time; vendor-dependent) |
| MPU6050 register values | — | Not in KB; vendor datasheet not retrieved | **UNVERIFIED** |
| All other component prices | — | — | **UNVERIFIED** |
| Submission date | — | Not stated in the sheet or syllabus | **UNVERIFIED** |

**Standards and platform sources used in v1.1**

| Source | What it supports | Status |
|---|---|---|
| NIST SP 800-86 (2006), doi:10.6028/NIST.SP.800-86 | Forensic integration process and data sources | VERIFIED (document identity) |
| NIST FIPS 180-4 (2015), doi:10.6028/NIST.FIPS.180-4 | SHA-256 is a 256-bit digest used to detect change | VERIFIED |
| RFC 5905 (2010) | NTPv4; SNTP is a subset | VERIFIED |
| ESP-IDF v6.1.1 programming guide | Sleep modes, watchdogs, NVS, wear levelling, FATFS, SDMMC, system time | VERIFIED (API level) |
| Semtech SX1278 datasheet (2020-05-26) | LoRa module characteristics (stretch path only) | VERIFIED |
| ISO/IEC 27037 | Digital evidence handling guidelines | Exists; clause-level content not fetched — **UNVERIFIED detail** |
| ACPO Good Practice Guide | Digital evidence principles | Exists; content not fetched — **UNVERIFIED detail** |
| DS3231 / ATECC608A / MPU6050 datasheets | RTC / secure element / IMU specifications | **UNVERIFIED** — not retrieved |

**Design parameters** (sample counts, debounce times, polling rates, thresholds) are engineering choices, not datasheet constants. They must be tuned on the bench and recorded in the report with the reason for each value.

---

## Appendix B — First 48 hours

- [ ] Confirm the submission date, demo slot and rubric with faculty — write it at the top of this file.
- [ ] Check lab stock; order the board, reed switch, microSD module and micro switch today.
- [ ] Run a blink + serial test on the ESP32-S3 with PlatformIO (`espressif32` platform is already present; the Arduino framework package installs on first build).
- [ ] Draw the block diagram and pin map; save as `docs/design.md`.
- [ ] Write the record schema and the verifier spec; freeze them before writing firmware.
- [ ] Implement the Python verifier against a synthetic 100-record chain; make the tests pass.
- [ ] Create the repo: `platformio.ini`, `src/`, `test/`, `docs/`, `runs/`, `verify/`.
- [ ] When the IMU arrives: run an I2C scan and record the address actually found — do not assume it.
