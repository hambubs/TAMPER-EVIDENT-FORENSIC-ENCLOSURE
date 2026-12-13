# Research findings — 26MSDFR022

**Status:** v1, 3 Dec 2026 · input to `PROJECT_PLAN.md` v1.1
**Scope:** hardware selection, integrity architecture, timestamping, standards, test strategy.
**Legend:** `VERIFIED` = source checked; `UNVERIFIED` = not checked, do not quote as fact; `DESIGN CHOICE` = an engineering decision, not a datasheet constant.

**Sources used:** ESP-IDF v6.1.1 programming guide (sleep modes, watchdogs, system time, NVS, wear levelling, FATFS, SDMMC host); NIST SP 800-86 (doi:10.6028/NIST.SP.800-86); NIST FIPS 180-4 (doi:10.6028/NIST.FIPS.180-4); RFC 5905 (NTPv4); Semtech SX1278 product page/datasheet (2020-05-26); local hardware inventory (2026-08-06/11); SP Road shopping list.

**Not retrieved:** DS3231, ATECC608A and MPU-6050 datasheets (timeouts/404). Any spec from those parts is `UNVERIFIED`.

---

## 1. Executive summary

- The current architecture is sound. The research pass did **not** find a reason to change the hash-chain design; it found reasons to **sequence the work differently** and **cut low-value complexity**.
- Highest-value change: **build the verifier before the hardware**. Seven failure classes on synthetic chains give you the integrity half of the demo even if parts arrive late.
- Highest-risk hardware assumption: the **MPU-6050 may be end-of-life**. Confirm stock; ADXL345 is the fallback.
- Highest-value simplification: **skip Secure Boot, Flash Encryption and secure elements**. They earn zero rubric marks and can brick the board.
- Highest-value forensic addition: **mirror the anchor over USB serial** to a host log, so tail truncation is detectable even if the SD card is later altered.

---

## 2. Top 10 changes, ranked by marks gained per hour

| # | Change | Marks affected | Effort |
|---:|---|---|---|
| 1 | Hash the **raw stored bytes** of fields 1–11; never re-serialize before hashing | Programming, Evidence | ~1 h |
| 2 | Mirror `head.txt` over **USB serial** to a host log on every boot and `EXPORT` | Evidence (integrity) | ~2 h |
| 3 | Run every **verifier failure class** against synthetic chains and keep the transcripts | Evidence, Programming | ~3 h |
| 4 | Treat the **timestamp routine** as a graded deliverable: sync age, drift, uncertainty, `UNSYNCED` | Evidence | ~3 h |
| 5 | Use a **digital Hall switch or reed** for CH1; do not wait for a specific part | Hardware | ~2 h |
| 6 | **NVS tamper latch + ACK record** with operator initials | Problem, Programming | ~2 h |
| 7 | `f_sync` after every append; consider `CONFIG_FATFS_IMMEDIATE_FSYNC` | Programming | ~1 h |
| 8 | Log `esp_reset_reason()` including `ESP_RST_BROWNOUT`; enable TWDT/IWDT | Programming | ~1 h |
| 9 | If time collapses, cut to the **6-scenario MVP** and document the cut | Project management | ~1 h |
| 10 | **Skip Secure Boot, Flash Encryption, secure elements**; mention as future work | Risk avoidance | saves 10+ h |

---

## 3. BOM delta

### BUY

| Item | Note | Price |
|---|---|---|
| MPU-6050 (GY-521) **or ADXL345** | Confirm stock first. The MPU-6050 vendor page returned 404 — possible EOL, not confirmed | ₹150–300 (SP Road list) — **UNVERIFIED** |
| Reed switch (glass, NO) **or digital Hall switch (A3144/OH3144)** + magnet | You already have 40+ magnets; only the sensor needs buying | **UNVERIFIED** |
| microSD SPI module + 8–32 GB FAT32 card | Primary evidence medium | **UNVERIFIED** |
| Active buzzer (or salvage the toy-TX piezo) | Local alert; test the piezo with a multimeter first | ₹100–200 (SP Road list) — **UNVERIFIED** |
| Project box | The protected enclosure | **UNVERIFIED** |

### SALVAGE

- **40+ neodymium magnets** from dead phones — reed/Hall actuation and the magnet-spoof test (T-08).
- **6–8 vibration motors** — a repeatable test actuator for motion/impact trials.
- **12 tactile + several toggle switches** — tray/lid switching only if you can mechanically couple them; a lever micro switch is easier.
- **Piezo buzzer** from the toy TX board — local alert; active vs passive is `UNVERIFIED`, test it.
- **8 dead phones + 2 dead tablets** — the physical exhibit for the demo.
- **Power bank, 250 mAh LiPo, 14500 cell** — portable power.
- **Resistor assortment, capacitors, breadboard, perfboard, headers, jumpers** — build.

### SKIP

- **DS3231 RTC** — NTP + monotonic timer meets the rubric; adds pins, battery and cost. Price `UNVERIFIED`.
- **ATECC608A / DS28E83 secure element** — strong authenticity, but no rubric marks, extra provisioning, price/stock `UNVERIFIED`.
- **TPM** — not available on ESP32-S3.
- **ToF / light / capacitive / GPS** — not needed for a four-channel exhibit monitor.
- **OLED** — stretch only.

---

## 4. Sensor suite

| Ch | Recommended part | Interface | Mounting | Failure modes |
|---|---|---|---|---|
| CH1 enclosure | Reed switch **or digital Hall switch** + magnet | Digital GPIO, pull-up | Sensor fixed to the case, magnet on the lid; closing = present | External magnet spoof (T-08); reed bounce; Hall needs 3.3 V and continuous current |
| CH2 tray | Lever micro switch (salvaged tactile only if mechanically coupled) | Digital GPIO, pull-up | Actuated by the tray seat; must not block travel | Mechanical wear; placement interference; bounce |
| CH3 USB | Resistive divider 5 V → <3.3 V + clamp | Digital GPIO | Divider on the protected device's VBUS rail | Resistor tolerance; charger-only cable gives VBUS without data — log "VBUS present", not host identity |
| CH4 motion | MPU-6050 if available, else ADXL345 | I2C (GPIO 8/9; verify board schematic) | Rigidly fixed inside the enclosure | Vibration false positives; sub-threshold movement missed |

**Correction on Hall sensors:** a **digital Hall switch** (A3144/OH3144 class) is the drop-in lid detector — open-collector output, needs a pull-up. A **linear Hall sensor** (SS49E class) outputs an analog voltage and needs an ADC threshold; it is not a drop-in replacement. The two are often lumped together in parts lists; they are not interchangeable here.

**Calibration:** measure the divider ratio with the multimeter and store the actual R1/R2; IMU bias = N samples at rest, reject if motion is detected; switch bounce = actuate N times, set debounce above the observed maximum. Hash `calibration.json` into the chain as a `CAL` record.

---

## 5. Integrity architecture

### Recommended: SHA-256 hash chain

```
hash_n = SHA256("DFIS1|" + raw stored bytes of fields 1–11)
```

The verifier recomputes over the **raw bytes as stored**, checks `prev_hash`, checks `seq` increments by exactly 1, and compares the last record against the external anchor.

Detects: edit (`hash_mismatch`), delete/insert/reorder (`broken_link`), missing (`seq_gap`), tail shorter than the anchor (`truncated`), older copy (`rollback`/`fork`).

### Alternatives rejected

| Option | Why rejected |
|---|---|
| Merkle tree | More complex on an MCU, no advantage for a sequential log |
| Secure element (ATECC608A/DS28E83) | Hardware-bound key and anti-rollback are real benefits, but no rubric marks; provisioning complexity; price/stock `UNVERIFIED` |
| TPM | Not available on ESP32-S3 |
| Blockchain | Overkill; the anchor solves the truncation gap at a fraction of the complexity |

### External anchoring without a second MCU

1. **PC over USB serial (recommended).** Write `head.txt` atomically after each record; mirror the anchor line over serial on every boot and `EXPORT`. The host log is the second copy.
2. **LoRa RA-02 (SX1278).** Could broadcast the anchor to a gateway, but you own only one ESP32-S3; a gateway adds a second node, a LoRa stack and 433 MHz regulatory checks (`UNVERIFIED`). Stretch only.
3. **SD + cloud/phone.** Removing the SD and hashing it on a PC is the verifier, not live anchoring. Weak for live tamper evidence.

### Attack and limitations

| Attack / scenario | Detected? | Note |
|---|---|---|
| Edit one field | Yes — `hash_mismatch` | Verifier recomputes over raw bytes |
| Delete / insert / reorder | Yes — `broken_link` / `seq_gap` | `prev_hash` chain breaks |
| Tail truncation | **No** without the external anchor | The documented gap |
| Replace with an older copy | Yes vs anchor — `rollback` / `fork` | Anchor holds last good seq + hash |
| Magnet spoof of CH1 | Yes — triggers CH1 (false positive) | Tested as T-08; disclose as a weakness |
| Cut a sensor wire | **No** — false negative | A supervised loop would fix it; out of scope |
| Power cut mid-write | Partial line discarded; `RECOVER` next boot | `f_sync` + `head.txt` reduce exposure |
| No NTP | `utc_ms=0`, `UNSYNCED`; monotonic order only | Provenance recorded, not accuracy |
| Reflash firmware / replace SD | **No** — out of scope | Device assumed honest at acquisition |
| Access outside the four channels | **No** | Declare as a scope limitation |

**What the design cannot prove:** firmware authenticity (no Secure Boot), absolute clock accuracy (only NTP uncertainty and drift), that no access occurred outside the instrumented channels, or anything before first deployment. It is **tamper-evident**, corroborating seals, photos and chain-of-custody forms — not court-certified.

---

## 6. Timestamps

Use **NTP/SNTP** at boot and periodically, with a **monotonic timer** as the base.

| Step | Implementation |
|---|---|
| Monotonic base | ESP-IDF high-resolution timer, microseconds since boot |
| Wall clock | SNTP at boot and periodically; record `sync_uptime_us`, `utc_ms`, RTT |
| Per-event UTC | `utc_ms = sync_utc_ms + (uptime_us − sync_uptime_us) / 1000` |
| Sync age | `sync_age_ms = (uptime_us − sync_uptime_us) / 1000` |
| Drift | NTP elapsed vs monotonic elapsed over ≥30 min; store `drift_ppm` |
| Uncertainty | `uncertainty_ms = sync_age_ms × |drift_ppm| / 10^6 + rtt_ms / 2` |
| Never synced | `utc_ms = 0`, `sync_age_ms = 0xFFFFFFFF`, `UNSYNCED` flag |
| Backfill | **Never** — unsynced events keep monotonic order only |

**Alternatives:** DS3231 RTC gives a battery-backed clock but adds I2C pins, a coin cell and cost; its accuracy spec is `UNVERIFIED` (datasheet not retrieved). GPS gives the best absolute time but needs sky view and an antenna — overkill. LoRa is not a time service unless a gateway provides one.

**Standards note:** NIST SP 800-86 and the ISO/IEC 27037 spirit both favour recording provenance and uncertainty over claiming accuracy. ISO/IEC 27037 clause-level content and the ACPO principles were not fetched — treat those citations as `UNVERIFIED` at clause level.

---

## 7. Standards and prior art

- **NIST SP 800-86** (2006), *Guide to Integrating Forensic Techniques into Incident Response*, doi:10.6028/NIST.SP.800-86 — forensic integration process and data sources; explicitly not a step-by-step legal guide.
- **NIST FIPS 180-4** (2015), *Secure Hash Standard*, doi:10.6028/NIST.FIPS.180-4 — SHA-256 produces a 256-bit digest used to detect whether a message changed.
- **RFC 5905** (2010), *NTPv4* — port 123, stratum model; SNTP is a subset.
- **ISO/IEC 27037** — guidelines for identification, collection, acquisition and preservation of digital evidence. Standard exists; clause-level content `UNVERIFIED` here.
- **ACPO Good Practice Guide for Digital Evidence** — principles for law-enforcement evidence handling. Content `UNVERIFIED` here.

**Differentiation from a generic alarm:** an alarm only alerts. This project adds an append-only hash-chained log, per-event timestamp provenance and uncertainty, an external anchor, an independent verifier with explicit failure classes, and a declared threat model (exhibit integrity from seizure to examination). That is what earns the "strong forensic relevance" and "integrity validation" bands.

**Commercial comparison:** tamper seals show evidence after the fact but produce no access log. Commercial data loggers typically record temperature/humidity, not physical-interface tampering with hash-chain integrity.

---

## 8. First three experiments

1. **Toolchain + board bring-up.** PlatformIO blink + serial on this exact board. Verify the GPIO map against the board schematic — clones differ. Output: serial log + photo.
2. **Verifier against a synthetic chain.** Implement all seven failure classes and confirm each produces the correct class at the correct `seq`. Output: seven transcripts — these become the integrity half of the demo video before any sensor is wired.
3. **CH1 + CH3 + microSD append + power-cut mid-write.** Log to FAT32 with `f_sync` after each append; cut power mid-write; confirm the partial line is discarded and a `RECOVER` record is written on the next boot, with the chain continuing from the persisted head. Output: CSV + `head.txt` + recovery log.

---

## 9. What remains unverified

- **Submission date and demo slot** — not in the sheet or syllabus.
- **MPU-6050 availability** — vendor page 404; confirm with the vendor before designing around it.
- **ADXL345 vs MPU-6050** — both are on the SP Road list; neither datasheet was retrieved here.
- **All prices except the ₹900 ESP32-S3 kit** — the SP Road anchors are range estimates, not quotes.
- **DS3231, ATECC608A, ISO/IEC 27037 clause text, ACPO text** — not retrieved.
- **This specific ESP32-S3 board's pin exposure** — the inventory gives the chip's SPI2 IO_MUX pins, not the board's header layout. Photograph the board and check the silkscreen before wiring.
