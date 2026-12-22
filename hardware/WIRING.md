# Wiring and bring-up specification — 26MSDFR022

> The public repository contains the firmware, report and three enclosure PNGs; it does not
> contain CAD, STL or slicer artifacts. `FOLLOW_THIS_WIRING.md` is the short jumper checklist.

## 1. What changed

| Removed/old | Current |
|---|---|
| ADXL345 / EOLR network | MPU6050-compatible IMU; plain reed contact |
| Parallel/series evidence chain | Four independent corner switches |
| Internal battery | No internal power bank; rear 2-pin JST-XH power feedthrough for ESP32 only (no USB path) |
| External LDR divider | Fitted 4-pin GL5528 module `AO` output |

## 2. Scope and safety

- Every GPIO is 3.3 V. No analog input may exceed 3.3 V.
- The I²C modules and LDR module use 3.3 V.
- Identify the microSD module before choosing VCC.
- The evidence phone is never connected to the ESP32.
- Do not fit a coin cell until a ZS-042 charging circuit is checked.

## 3. Pin assignment

| GPIO | Signal | Connection |
|---:|---|---|
| 1 | free | Not used |
| 2,18,21 | keypad C1–C3 | fourth column open |
| 4 | green LED | 330 Ω → anode → GND |
| 5 | lid reed | GPIO5–reed–GND, internal pull-up |
| 6 | LDR AO | analog module output |
| 8/9 | I²C SDA/SCL | DS3231 + MPU-compatible module |
| 10/11/12/13 | SD SPI | CS/MOSI/SCK/MISO |
| 14/15/16/17 | keypad R1–R4 | matrix rows |
| 39/40/41/42 | evidence corners | LOW = that corner pressed |
| 47 | red LED | 330 Ω → anode → GND |

## 4. Reed

```text
GPIO5 ── reed contact ── GND
```

Magnet seated = reed closed = LOW. The reed channel, magnet pocket and final gap remain
UNVERIFIED until the real reed and magnet are measured.

## 5. Evidence switches

```text
SW1 C → GPIO42, NO → GND
SW2 C → GPIO41, NO → GND
SW3 C → GPIO40, NO → GND
SW4 C → GPIO39, NO → GND
```

`1111` means fully seated evidence. `0001–0111` is partial support and must fail closed.
Switch body, lever height, terminal pitch and force are UNVERIFIED until four real switches fit.

## 6. LDR

```text
GL5528 VCC → 3.3 V
GND → GND
AO → GPIO6
DO → not connected
```

With the final lid position, issue `LDR DARK`, `LDR LIGHT`, then `LDR APPLY`. A span below
200 mV is rejected. Module height, sensor position and face direction remain UNVERIFIED.

## 7. I²C

MPU-compatible module AD0 = 3.3 V for `0x69`; DS3231 is `0x68`. Expected scan: `0x68` and
`0x69`, no other device. The fitted MPU WHO_AM_I response remains chip identity UNVERIFIED.

## 8. microSD

```text
GPIO10 → CS
GPIO11 → MOSI
GPIO12 → SCK
GPIO13 → MISO
VCC → 5 V only on a regulated/level-shifted module, otherwise 3.3 V
GND → GND
```

Add 100 nF at the module supply if its routing is noisy.

## 9. Power

Use only one source:

- USB-C cable to ESP32: I²C/LDR/LED/SD only according to their own VCC rules.
- External 5 V module: ESP32 `5V` and SD VCC, USB-C disconnected.

Never tie both sources together. Add 470 µF across the external 5 V input and measure polarity.
The board's labelled `5V` pin is not a reliable 5 V output on the fitted USB clone.

## 10. Bring-up order

1. Bare board: heartbeat, no external modules.
2. DS3231 + MPU at 0x68/0x69.
3. microSD: identify module, initialise and read back.
4. Keypad: verify all 12 keys.
5. Reed and four evidence switches separately.
6. LDR calibration in final intended room/position.
7. Real power-cut/reboot test.
8. Only then install inside a measured enclosure prototype.
