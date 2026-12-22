# Follow this wiring exactly — 26MSDFR022

Enclosure: proposed 166 × 86 × 58 mm base (see `EVIDENCE_BOX.md`).
Firmware: `firmware/src/main.cpp` (MPU6050 `0x69`, reed GPIO5, independent evidence corners GPIO42/41/40/39, LDR `AO` GPIO6).
This list replaces every earlier version: **no ADXL345, no EOLR resistors, no internal power bank,
no parallel switch pair.**

## Before starting

1. Disconnect the ESP32-S3 USB-C cable.
2. Disconnect the external 5 V module from its supply.
3. Do not fit the DS3231 coin cell until the ZS-042 charging circuit has been checked.
4. Do not connect the evidence phone to the ESP32 — no data, no charging.
5. Leave the buzzer/transistor out; it is omitted from this design.
6. Follow the module silkscreen, not wire colours.
7. **If the bare board has not yet passed its recovery test, stop here.** Keep the 5 V module,
   rail link, MPU6050, LEDs/resistors, reed and SD VCC off until heartbeat, `SCAN` (`FOUND=0`)
   and the GPIO auto test pass. Reconnect one module at a time.

## Exact power source decision

Pick **one** of these, never both.

**A. External 5 V supply through the rear power feedthrough (normal operation)**
```text
External 5 V supply → 2-pin JST-XH plug → rear feedthrough slot (x centre 23.2, z 2.5..10.5)
JST pin 1 → ESP32-S3 `5V` pin        JST pin 2 → GND rail
ESP32 3V3 → 3.3 V rail
```
The feedthrough is a **12 × 8 mm slot that only a 2-pin JST-XH plug can pass**: no USB plug can
mate, so the sealed box has no data path. The board's `5V` pin measured **59 mV** on USB power:
it is **not** a 5 V output on this clone, so nothing else is powered from it. Seal the slot
around the leads with epoxy at handover and inspect the seal at unsealing.

**B. Single external 5 V module, USB-C cable disconnected**
```text
5 V module 5V  ──→ ESP32-S3 pin labelled 5V
5 V module 5V  ──→ microSD VCC   (5 V regulated/level-shifted module only)
5 V module GND ──→ breadboard GND rail
ESP32-S3 3V3   ──→ breadboard 3.3 V rail
ESP32-S3 GND   ──→ breadboard GND rail
```
There is **no 5 V breadboard rail** in option A. Bridge both boards' 3.3 V rails together and both
GND rails together. 470 µF across the 5 V input; 100 nF at the SD module.

## Step 1 — rails

- ESP32 `3V3` → 3.3 V rail on Breadboard A.
- ESP32 `GND` → GND rail on Breadboard A.
- Breadboard A 3.3 V → Breadboard B 3.3 V; A GND → B GND.
- The ESP32 straddles Breadboard A's centre groove: it has **factory headers on both sides**.

## Step 2 — DS3231 RTC (0x68)

- `VCC` → 3.3 V rail. `GND` → GND rail.
- `SDA` → ESP32 `GPIO8`. `SCL` → ESP32 `GPIO9`.

## Step 3 — MPU6050 (0x69, replaces the ADXL345)

- `VCC` → 3.3 V rail. `GND` → GND rail.
- `SDA` → ESP32 `GPIO8`. `SCL` → ESP32 `GPIO9`.
- **`AD0` → 3.3 V rail.** This is what moves it to `0x69`.
- `INT` → not connected. The firmware polls at 20 Hz and does not use the interrupt.
- `XCL`, `XDA` → not connected.

Both chips default to `0x68`; without the `AD0` jumper they collide and the bus is unverifiable.
The firmware will not fall back to `0x68`.

**Checkpoint:** `SCAN` must report exactly `0x68` and `0x69`.

## Step 4 — microSD

- `CS` → `GPIO10`, `MOSI` → `GPIO11`, `SCK` → `GPIO12`, `MISO` → `GPIO13`.
- `GND` → GND rail.
- `VCC` → **5 V only if** the module has its own regulator and level shifter (Catalex HW-125
  class). A bare microSD breakout must use **3.3 V**. Identify the module first.
- FAT32 card. Only device on this SPI bus.

## Step 5 — lid reed (GPIO5)

- One reed lead → ESP32 `GPIO5`; other lead → GND rail.
- No resistor network. The firmware uses the internal pull-up: closed reed = LOW = lid closed.
- The reed is polarity-free; either lead may go to GPIO5.

## Step 6 — four independent evidence corner inputs

```text
SW1.C → GPIO42, SW1.NO → GND
SW2.C → GPIO41, SW2.NO → GND
SW3.C → GPIO40, SW3.NO → GND
SW4.C → GPIO39, SW4.NO → GND
All NC terminals unconnected
```

- Each input has an internal pull-up: pressed = LOW, released = HIGH.
- `1111` = evidence fully accepted. `0000` = no evidence contact.
- `0001–0111` = `EVIDENCE_PARTIAL_MASK`: a fault, never silently called evidence present.
- Only two roller switches are on hand, so use `python upload_stage.py 5a --port COM6` to verify
  SW1 and SW2 individually before fitting the remaining corners.

## Step 7 — GL5528 LDR module (GPIO6)

The module already contains its divider, indicator LED and comparator. Use the analog output.

- `VCC` → 3.3 V rail. `GND` → GND rail.
- `AO` → ESP32 `GPIO6`.
- `DO` → **not connected**.

Do **not** add the former external 2.2 kΩ/10 kΩ divider. The blue trimmer affects `DO` only and
does not calibrate `AO`. After the module is glued under the evidence-platform tongue:

1. Lid closed → serial `LDR DARK`.
2. Lid open in the intended room → serial `LDR LIGHT`.
3. `LDR APPLY`, then confirm `LDR_APPLY=PASS` (span must exceed 200 mV).

## Step 8 — keypad

- Rows R1–R4 → `GPIO14`, `GPIO15`, `GPIO16`, `GPIO17`.
- Columns C1, C2, C3 → `GPIO2`, `GPIO18`, `GPIO21`.
- The fourth column is not connected; the firmware uses 12 keys.
- Identify rows/columns with a continuity beeper if the ribbon order is unknown; do not guess.

## Step 9 — LEDs

- Green: `GPIO4` → 330 Ω → anode; cathode → GND rail. Front-left 5.1 mm hole.
- Red: `GPIO47` → 330 Ω → anode; cathode → GND rail. Front-right 5.1 mm hole.
- ≈3.9 mA per LED at 3.3 V. GPIO4 measured 3.37 V HIGH during recovery, which is expected.

## Step 10 — power-up checks, in order

1. No-power: 5 V–GND and 3.3 V–GND are not shorted; MPU6050 `AD0` reads 3.3 V.
2. Apply the **single** chosen source. Heartbeat must be steady.
3. `SCAN` → `0x68`, `0x69`. `PINS` → reed, `LID`, `LDR_MV`, evidence states.
4. `SD` append/read-back; remove and reinsert the card.
5. Operate the reed and **each of the four** switches separately; each must change state alone.
6. Cover/uncover the LDR; `LDR_MV` must move, then calibrate as in step 7.
7. Full seal → handover → admin ACK cycle, then a real power cut and reboot. The hold **reason**
   is now persisted, so `STATUS` must show the same cause after reboot, not a generic label.
8. Motion while sealed writes a rate-limited `MOTION` record only. It does **not** latch a hold:
   ordinary carrying exceeds the 120 mg delta and is not evidence of tampering.

## Mechanical notes that affect wiring

- **Reed holder** (`reed_holder_print`) is a separate printed part, acetone solvent-welded flat
  to the **front inner wall at x 26..44, y 1.2..7.9** (reed channel centre x = 35, z 49.0..53.0,
  under the lid magnet boss x 23..47, face z = 53.8; the 1.2 mm face-to-glass gap is UNVERIFIED
  until the pull-in is measured, and the reed centre sits 1.0 mm behind the magnet centre).
  Dress both leads out of the open channel end at x = 44, run them at z 50..52 along y ~9
  (above the evidence top z = 47.6), and drop them through the **front ribbon notch (x 68..98)**
  shared with the keypad ribbon (21 mm ribbon + 2 x 1.2 mm leads <= 30 mm slot). Do not bend
  the leads at the glass seal.
- **LDR module** is glued under the evidence-platform tongue, sensor facing the 10 × 4 mm slot at
  the front edge. Solder wires directly or use a right-angle header: the switch-platform frame is
  only **12.0 mm below the tongue at rest** and 10.0 mm at full 2.0 mm travel, so the module plus
  header must stay within 10.0 mm below the tongue underside.
- **LEDs** are pushed into the lid bosses from inside (Ø5.1 body, Ø6.0 × 1.0 flange recess); their
  leads join the ribbon run to the bay.
- **Keypad** is stuck on the flat lid top; its ribbon passes through the 30 × 4 mm lid slot
  (rear by default) and the matching notches in both platforms.
- **Bay**: flat floor, no printed cradles; the ESP32 and the SD/RTC/MPU modules sit on the floor
  on foam tape or standoffs. Clear height is **16.0 mm** (switch pin tips hang to 14.2 mm above the
  floor inside the cup footprints). Measure the real header + plug stack against that.
- The rear power feedthrough (12 × 8 mm, x centre 23.2 mm, z 2.5..10.5) is for the **ESP32 supply
  only**, via a 2-pin JST-XH plug. No USB plug can pass, so the evidence phone never connects and
  no serial data can enter the sealed box; bench serial happens on the breadboard before sealing.
- **Hinge**: four 12 mm knuckles at the rear-right (x 108.8..158, 2.05 mm bore), pinned with
  1.75 mm nominal filament (actual diameter UNVERIFIED - confirm with `hinge_coupon` first);
  trim the pin flush and wick CA into both bore ends so the lid cannot be pinned out.
- **LDR light path**: the sensor looks up through the 10 × 4 mm slot (x 54..64, y 3..7) in the
  evidence plate. There is deliberately **no hole in the lid**: a lid hole would leak light while
  closed and invert the lid-open signal. The LDR module wires drop through the dedicated notch
  at x 55..63 in the switch plate and ledge.
