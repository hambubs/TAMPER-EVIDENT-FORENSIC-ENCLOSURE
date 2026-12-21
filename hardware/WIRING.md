# Wiring and bring-up specification — 26MSDFR022

> **Start with `FOLLOW_THIS_WIRING.md` for the step-by-step jumper list.** `BREADBOARD.md`
> holds the breadboard placement detail and the no-power checklist. The enclosure that
> matches this document is `evidence_box.scad` (166 × 86 × 58 mm base, 97.82 g sliced ABS;
> see `EVIDENCE_BOX.md`). Breadboards are a bench tool only: in the box the modules sit on
> the printed floor on Dupont leads, not on a breadboard.

## 1. What changed, and why

This revision replaces four earlier decisions. Do not mix documents from the old design.

| Old (removed) | Current | Reason |
|---|---|---|
| ADXL345 on `0x53`, INT1 on GPIO1 | MPU6050-compatible IMU on **`0x69`**, no interrupt, polled at 20 Hz | The ADXL345/LED failure; the fitted IMU registers work, but its live `WHO_AM_I=0x74` leaves the exact chip unverified |
| Supervised EOLR loop on GPIO5 with 10 k/22 k/10 k | Plain reed contact on GPIO5 | One unsupervised reed is the actual fitted hardware; a three-resistor EOLR network was never built |
| Two evidence switches in parallel, then one series chain | **Four independent corner inputs on GPIO42/41/40/39** | Partial support is measurable instead of being confused with evidence removal |
| Internal 105 × 55 × 25 mm power bank | No internal bank; single rear USB-C service inlet | 100 g mass budget and no unverified lithium cell inside the evidence chamber |
| Bare GL5528 with external 2.2 k/10 k divider | Fitted **4-pin GL5528 module**, `AO` only | The module already contains its divider; adding a second one would corrupt the reading |

GPIO1 is now **free**. GPIO48/buzzer is **omitted**: on many ESP32-S3 clones GPIO48 drives the
onboard RGB LED, and an unverified buzzer driver is not worth a board respin.

## 2. Scope and safety

- Controller: ESP32-S3 DevKitC-1-class clone with a CH343 USB-C bridge. **It has factory
  headers on both sides**, so about 1.4 mm of pin tail sits below the PCB; the enclosure
  bay is a flat floor with no printed module cradle, so modules sit on foam tape or
  standoffs and the tails stay clear. Measure the real pins and header stack before
  closing the lid.
- Every GPIO is a **3.3 V** device. No analog input may exceed 3.3 V.
- I²C modules and the LDR module run at **3.3 V**.
- microSD VCC depends on the module: a Catalex HW-125-class board with an onboard regulator and
  level shifter uses **5 V**; a bare unbuffered microSD breakout must use **3.3 V**. Identify the
  module before applying power.
- **The evidence phone is never connected to the ESP32.** No USB data, no charging lead, no
  improvised charge-only adapter. The rear USB-C inlet powers the ESP32 only.
- Do not fit a non-rechargeable CR2032 to a ZS-042 until its trickle-charge circuit has been
  inspected; many clones charge the cell whenever VCC is present.

## 3. Recovery state — read before connecting anything

After the ADXL345/LED failure the bare board was verified alone: ESP32-S3 rev v0.2, 8 MB PSRAM,
16 MB flash, MAC `44:bd:8d:69:cf:f0`, stable heartbeat, `SCAN` → `FOUND=0` with nothing attached,
and GPIO4 HIGH measured **3.37 V**.

**Keep the external 5 V module, rail link, MPU6050, LEDs/resistors, reed and SD VCC disconnected
until the bare board and its GPIOs pass.** Reconnect one module at a time, re-running `SCAN` and
`PINS` after each. A module that makes the heartbeat stutter is a wiring fault, not a firmware bug.

**Measured limitation:** the board's pin labelled `5V` reads **59 mV** when powered from its own
USB-C socket. It is not a usable 5 V output on this clone. Do not power the SD card or any other
module from it.

## 4. Pin assignment (authoritative — matches `firmware/src/main.cpp`)

| GPIO | Signal | Electrical connection |
|---:|---|---|
| 1 | *free* | Not used |
| 2 | Keypad C1 | Matrix keypad column |
| 4 | Green LED | GPIO → 330 Ω → LED anode; cathode → GND |
| 5 | Lid reed | Internal pull-up; reed closed to GND = lid closed |
| 6 | LDR `AO` | ADC1 input from the GL5528 module analog output |
| 39–42 | Evidence corners 4–1 | Individual inputs; LOW = that corner pressed |
| 8 | I²C SDA | MPU6050 and DS3231 |
| 9 | I²C SCL | MPU6050 and DS3231 |
| 10 | SD CS | SPI2 |
| 11 | SD MOSI | SPI2 |
| 12 | SD SCK | SPI2 |
| 13 | SD MISO | SPI2 |
| 14, 15, 16, 17 | Keypad R1–R4 | Matrix keypad rows |
| 18 | Keypad C2 | Matrix keypad column |
| 21 | Keypad C3 | Matrix keypad column |
| 47 | Red LED | GPIO → 330 Ω → LED anode; cathode → GND |

The fourth keypad column is deliberately not connected; the firmware uses 12 keys.
330 Ω at 3.3 V gives roughly (3.3 − 2.0)/330 ≈ **3.9 mA** per LED, well inside the GPIO limit.

## 5. Lid reed — GPIO5

```text
GPIO5 ── reed contact ── GND
```

Internal pull-up enabled. Magnet seated → reed closed → **LOW = `LID_CLOSED`**.
Lid lifted → reed opens → **HIGH = `LID_OPEN`**. This is a single unsupervised contact by design:
it detects opening, it cannot detect a magnet held against the case by an attacker, and the
firmware comments say so. It is tamper-**evident**, not tamper-proof.

The reed sits in the open-top channel of `reed_holder_print`, solvent-welded to the right
inner wall (channel centre x = 158 mm); the magnet is epoxied in the lid boss directly above
it. Modelled face-to-glass gap is **1.2 mm**, but pull-in/drop-out distance, magnet grade and
magnetisation axis are **unmeasured**. Verify the real pair before sealing anything (the gap
is set by `reed_gap` in `evidence_box.scad`).

## 6. Evidence corners — four independent inputs

```text
SW1.C → GPIO42, SW1.NO → GND
SW2.C → GPIO41, SW2.NO → GND
SW3.C → GPIO40, SW3.NO → GND
SW4.C → GPIO39, SW4.NO → GND
All NC terminals unconnected
```

Each input uses the internal pull-up. A pressed lever reads LOW; a released lever reads HIGH.
Four inputs are required because light/small evidence may actuate only some corners. The old
series chain would incorrectly treat that partial support as evidence removal.

Firmware mask semantics:

```text
0000 = no evidence contact
1111 = all four corners pressed, evidence accepted
0001–0111 = EVIDENCE_PARTIAL_MASK / EVIDENCE_PARTIAL, never silently accepted
```

Partial support is mechanically ambiguous and fails closed rather than being called evidence present.
The actual corner mask is printed by `PINS` and `STATUS`.

In v2 the evidence platform sits **directly on the four levers** (zero gap at rest); a 155 × 75 mm
evidence envelope then compresses all four switches. Four printed guide pegs engage blind bores in
the platform's guide tubes and allow **2.0 mm** of down-travel, so the guides cannot be over-driven
by a switch whose travel is ≤ 2.0 mm. Each lever acts on a solid 16 × 15 mm pad (contact patch
6 × 3 mm), not on a lightening hole. Switch body 21 × 6 × 10 mm and 3 mm terminal length are
**MEASURED**. The 2 mm lever height, 9.5 mm terminal pitch and operating travel / force remain
**ASSUMED** because only two roller switches are on hand; the cup and platform heights are not
fully signed off until four real switches are fitted and one is measured.

## 7. LDR module — GPIO6

```text
GL5528 module VCC → 3.3 V
GL5528 module GND → GND
GL5528 module AO  → GPIO6
GL5528 module DO  → not connected
```

The module's own divider produces `AO`; **do not add the old external 2.2 kΩ/10 kΩ network**.
The blue trimmer sets only the comparator that drives `DO`, so it does not calibrate `AO`.

Firmware calibration is measured, not assumed: with the lid closed issue `LDR DARK`, with the lid
open in the intended environment issue `LDR LIGHT`, then `LDR APPLY`. The firmware rejects a
dark/bright span below 200 mV and derives 75 %/55 % thresholds from the two recorded endpoints.
The LDR is a **supporting** indicator — it can be light-tight in a bright room and still be
defeated by opening the box in the dark, so it never proves opening on its own.

The module is glued under the evidence platform's LDR tongue (x 52..66, y 4..35), looking at the
box interior through the **10 × 4 mm slot** at the front edge of the platform (x 54..64, y 3..7),
ahead of the evidence envelope. Its **31 × 14 mm plan size is MEASURED**; the module height above
its PCB and the exact sensor position/orientation under the tongue are **UNVERIFIED** — check that
the sensor faces the slot and clears the switch platform by 2.0 mm of down-travel before gluing.
Firmware auto-detects which way round the module is mounted (`applyLdrCalibration`).

## 8. I²C — MPU6050 at 0x69 and DS3231 at 0x68

```text
GPIO8 → SDA of MPU6050 and DS3231
GPIO9 → SCL of MPU6050 and DS3231
3.3 V → VCC of both modules
GND   → GND of both modules
3.3 V → MPU6050 AD0        (selects 0x69)
MPU6050 INT → not connected
```

**Both chips default to `0x68`.** Tying MPU6050 `AD0` to 3.3 V moves it to `0x69`; leaving `AD0`
floating or grounded puts two devices on `0x68` and makes the bus unverifiable. The firmware
deliberately refuses to fall back to `0x68`.

Expected scan result: **`0x68` (DS3231) and `0x69` (MPU6050), nothing else.** The MPU6050 is
polled at 20 Hz; its interrupt pin is unused, which is why GPIO1 is free. Most GY-521 and ZS-042
boards already carry I²C pull-ups — check before adding more.

**Motion is logged, never latched.** At 20 Hz a 120 mg sample-to-sample delta is only a
0.059 m/s velocity change, which ordinary carrying exceeds, so acceleration cannot honestly be a
tamper verdict. `MOTION` records are rate limited to one per 10 s to bound SD wear.

## 9. microSD

```text
GPIO10 → CS
GPIO11 → MOSI
GPIO12 → SCK
GPIO13 → MISO
VCC    → 5 V (regulated/level-shifted module) or 3.3 V (bare breakout)
GND    → GND
```

Only device on this SPI bus. FAT32 card. Add 100 nF close to the module's supply pins.

## 10. Power — one source at a time

There is no internal battery. The enclosure has **one** rear USB-C inlet for the ESP32.

- **Normal operation:** a USB-C cable through the rear inlet powers the ESP32 from an external
  supply. The SD module then needs its own 5 V only if it is a 5 V module, and that supply must
  not come from the board's `5V` pin (59 mV, see §3).
- **Single-source external-module option:** external 5 V module → ESP32 `5V` pin **and** SD VCC,
  with the USB-C cable **disconnected**. Grounds common.
- **Never connect both.** Two 5 V sources tied together can back-feed the board or the supply.

Add 470 µF across the 5 V input near the controller/SD supply (observe polarity) and keep the
3.3 V rail for the I²C/LDR modules only. No deep sleep in this version.

## 11. Mandatory no-power checks

1. 5 V–GND and 3.3 V–GND resistance: no short.
2. Reed chain continuity, and each of the four evidence switches operated individually.
3. No analog input can exceed 3.3 V (GPIO5, GPIO6, GPIO7 are all 3.3 V-referenced).
4. SD module type confirmed **before** choosing its VCC.
5. All modules share ground.
6. MPU6050 `AD0` measures 3.3 V, not floating.

## 12. Bench bring-up order

1. Bare ESP32-S3: boot, heartbeat, `SCAN` (`FOUND=0`), GPIO auto test.
2. Add DS3231 + MPU6050, `SCAN` must show `0x68` and `0x69`; read `PINS`.
3. SD: initialise, append, read back, remove/reinsert.
4. Keypad: verify all 12 keys used by the firmware.
5. Reed, then each evidence switch separately; confirm `LID` and `EVIDENCE` transitions.
6. LDR: record `LDR_MV` dark and bright, then `LDR DARK` / `LDR LIGHT` / `LDR APPLY`.
7. Full handover and tamper test, including a real power cut during a write.
8. Only then fit the assembly into the printed enclosure.
