# Staged hardware diagnostics

Each environment uploads a **different, component-specific program**. Every program starts with
all unrelated project GPIOs as inputs. There is no `AUTO` output-toggling test in this project.

## Run a stage

From this folder:

```powershell
python upload_stage.py 1 --port COM6
```

Change `1` to the stage number and `COM6` if Windows assigns another port. The script builds,
uploads and opens the 115200-baud serial monitor. Close the monitor with `Ctrl+]`.

**Unplug USB and external 5 V before every wiring change.** Keep the successfully tested modules
connected when moving to the next stage, but do not change wiring while powered.

| Stage | Added component and exact wiring | Pass evidence |
|---:|---|---|
| 1 | MPU6050 only: `VCC=3V3 GND SDA=8 SCL=9 AD0=3V3`; `INT/XCL/XDA` open | `0x69` found; ID printed; acceleration changes when tilted |
| 2 | DS3231: `VCC=3V3 GND SDA=8 SCL=9`; no coin cell yet | `0x68` and `0x69` both found; valid time; `RTC_STATUS=TICKING` |
| 3 | LDR module: `VCC=3V3 GND AO=6`; `DO` open | `LDR_MV` changes and span exceeds 200 mV when covered/uncovered |
| 4 | Reed: one lead GPIO5, other GND | Magnet present gives `REED=CLOSED`; removed gives `REED=OPEN`; both seen |
| 5 | Switches: `GPIO7-SW1-SW2-SW3-SW4-GND` | All pressed = `CHAIN_CLOSED`; each corner alone gives `CHAIN_OPEN` |
| 6 | Keypad: rows `14 15 16 17`; columns `2 18 21`; C4 open | Every key produces one `KEY_DOWN` and `KEY_UP` |
| 7 | Green GPIO4 and red GPIO47, each through a **measured 330 Ω series resistor** | `G`, `R`, `B`, `O`, `A` commands control the correct LED |
| 8 | microSD: `CS=10 MOSI=11 SCK=12 MISO=13 GND`; VCC chosen by module type | `SD_STATUS=WRITE_READ_OK` and matching last record |

## MPU identity warning

The fitted MPU module answered at `0x69` but returned **`WHO_AM_I=0x74`**, not the MPU6050 value
`0x68`. Stage 1 therefore prints `ID_UNVERIFIED_REGISTER_READ_OK` if its registers respond. This
is **not** proof that the chip is a genuine MPU6050. Accept it only after tilt produces smooth,
repeatable acceleration changes; the exact chip identity remains unverified.

## Supply rules

- IN-OUT stays open during these tests. The ESP32 `5V` pin is not used as an output.
- All logic and the MPU/RTC/LDR use 3.3 V.
- microSD VCC: **5 V only** for a module with a regulator and level shifting; a bare breakout uses
  **3.3 V**. Identify it before stage 8.
- Never connect USB power and the external 5 V module together after bridging IN-OUT.
- LEDs are never connected directly to a GPIO: the 330 Ω resistor must be in series.
- No CR2032 in a ZS-042 until its charging circuit has been inspected.

## After all stages pass

Build and upload `firmware/` (the integrated custody firmware), then perform seal, handover, admin
ACK and power-cut recovery tests. A stage pass verifies a peripheral, not the complete custody
workflow or the enclosure's physical fit.
