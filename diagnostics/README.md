# Staged hardware diagnostics

Each environment uploads a **cumulative** program. Stage 2 tests MPU + RTC custody behaviour, Stage 3 tests MPU + RTC + LDR, and later stages continue building toward the final enclosure firmware. Every program starts with all unrelated project GPIOs as inputs. There is no `AUTO` output-toggling test in this project.

For debug bring-up, the MPU and RTC are intentionally on **separate I²C buses**: MPU `SDA=GPIO8`, `SCL=GPIO9`; RTC `SDA=GPIO1`, `SCL=GPIO46`. This isolates bus faults. Non-I²C parts use separate GPIOs.

## Run a stage

From this folder:

```powershell
python upload_stage.py 1 --port COM6
python upload_stage.py 2 --port COM6
python upload_stage.py 3 --port COM6
```

Change the number to the stage number and `COM6` if Windows assigns another port. The script builds,
uploads and opens the 115200-baud serial monitor. Close the monitor with `Ctrl+]`.

If raw serial output scrolls too fast during manual switch/key/LED tests, use the filtered watcher:

```powershell
python diagnostics\serial_watch.py --port COM6
```

It suppresses repeated `LDR_MV`/`MPU_ACCEL_MG`/`MPU_GYRO_RAW` samples, prints real events
immediately, and shows a summary every 2 seconds. Use `--raw` only when you truly need every line.
The browser dashboard is the better choice when it is available:

```powershell
python interface\dashboard.py --port COM6
```

**Unplug USB and external 5 V before every wiring change.** Keep the successfully tested modules
connected when moving to the next stage, but do not change wiring while powered.

| Stage | Cumulative behavior and exact wiring | Pass evidence |
|---:|---|---|
| 1 | MPU-only: `VCC=3V3 GND SDA=8 SCL=9 AD0=3V3`; `INT/XCL/XDA` open | `0x69` found; ID printed; acceleration changes when tilted |
| 2 | Keep MPU; add RTC on separate I2C bus: RTC `VCC=3V3 GND SDA=GPIO1 SCL=GPIO46`; no coin cell | `MPU_BUS_FOUND=0x69`, `RTC_BUS_FOUND=0x68`, `RTC_STATUS=ACK_AT_0x68`, `RTC_STATUS=TICKING`, valid `CUSTODY_RTC_TIME`, MPU motion class changes when handled. An extra `0x57` device must be explained before final integration. |
| 3 | Keep MPU + RTC; add LDR: `VCC=3V3 GND AO=6`; `DO` open | `MPU_BUS_FOUND=0x69`, `RTC_BUS_FOUND=0x68`, `LDR_MV` changes and span exceeds 200 mV when covered/uncovered |
| 4 | Keep MPU + RTC + LDR; add reed: one lead GPIO5, other GND | Magnet present gives `REED=CLOSED`; removed gives `REED=OPEN`; both seen while RTC/MPU/LDR continue |
| 5 | Keep MPU + RTC + LDR + reed; add independent corners `GPIO42/41/40/39` | `0001=SW1, 0010=SW2, 0100=SW3, 1000=SW4`; `0000` none; `1111` all four only; any two/three-bit partial mask is a fault. Verify a capture with `python diagnostics\verify_switch_records.py --mode four --file capture.log --strict` |
| 5a | Partial two-switch test on `GPIO42/41` only (legacy; do not use once all four switches are wired) | SW1=`0010`, SW2=`0001`, SW1+SW2=`0011`; this stage ignores GPIO40/39 |
| 6 | Keep MPU + RTC + LDR + reed + switches; add keypad rows `14 15 16 17`, columns `2 18 21`, C4 open | Every key produces one `KEY_DOWN` and `KEY_UP` while custody status continues |
| 7 | Keep all prior sensors/keypad; add green GPIO4 and red GPIO47, each through a measured **330 Ω series resistor** | `G`, `R`, `B`, `O`, `A` commands control the correct LED while custody status continues |
| 8 | Keep all prior parts; add microSD `CS=10 MOSI=11 SCK=12 MISO=13 GND`, VCC chosen by module type | `SD_STATUS=WRITE_READ_OK`, matching last record, and cumulative custody status continues |
| 9 | Raw MPU motion trace, no additional wiring | `MOTION_TRACE` lines with sequence, uptime, accel mg and gyro raw; `NOT_SUPPORTED=PATH_POSITION_HEADING_DISTANCE_VELOCITY` must be present |

## Point-by-point motion trace

Upload the trace diagnostic:

```powershell
python upload_stage.py 9 --port COM6 --no-monitor
```

Log and summarize the samples without scrolling:

```powershell
python diagnostics\motion_trace.py --port COM6 --out motion_trace.csv
```

Replay a saved capture:

```powershell
python diagnostics\motion_trace.py --file trace.log --out motion_trace.csv
```

This records ordered acceleration samples and optional raw gyro register values. It does **not**
integrate the data and does **not** estimate path, position, heading, distance, velocity or
direction of travel. Gyro values are tagged `UNVERIFIED` because the fitted device reports
`WHO_AM_I=0x74`, not MPU6050 `0x68`.

## LDR polarity and display rate

The fitted GL5528 module was measured on 19 Dec 2026: covering the sensor **raises** `LDR_MV`
(live span 1145–1693 mV). The diagnostic `ldrUpdate()` therefore treats higher voltage as darker,
reports `UNKNOWN` until a >=200 mV span is seen, then `DARK` near the dark endpoint,
`BRIGHT_POSSIBLE` near the bright endpoint, and `TRANSITION` in between. This is a supporting light
indicator, not proof of opening. The final firmware does not hardcode polarity; calibrate it with
`LDR DARK` and `LDR LIGHT` serial commands.

Cumulative stages poll the MPU at 20 Hz and print paired `MPU_ACCEL_MG` and `MPU_GYRO_RAW` lines
at 10 Hz, each carrying the device timestamp `UP_MS`. The browser dashboard polls at 10 Hz. The old
500 ms print (2 Hz) is what made live orientation look laggy.

## Gyro stream and relative-yaw calibration

`mpuInit()` writes `GYRO_CONFIG=0x00` (±250 dps) using the MPU-6050 register map; the fitted module
still reports `WHO_AM_I=0x74`, so that register map and the nominal 131 LSB/(deg/s) sensitivity are
ASSUMED. Raw ticks are streamed from the device; the 131 scale is applied only on the host and is
labelled unverified.

A live COM6 capture after uploading the updated `stage05_switches` printed paired 10 Hz lines and
`MPU_GYRO_CONFIG=FS_250DPS_ASSUMED_131LSB_PER_DPS_ID_UNVERIFIED`. Before calibration, 73 stationary
stage-09 samples gave raw gyro means/stds of gx −433.1 ± 4.4, gy +119.6 ± 5.7, gz +154.5 ± 6.4 ticks
(ranges −445..−422, 106..132, 141..173). This proves the gyro registers respond and are stable, but
**axis response to real rotation has not yet been physically verified**.

Zero-rate bias is calibrated on the host dashboard, not in firmware: put the box flat and still for
about 2 seconds (20 samples at 10 Hz). The median raw value per axis becomes the bias; a quiet-window
spread check (100 ticks peak-to-peak) rejects calibration while the box is being turned. Yaw is then
integrated from all three corrected axes with a quaternion, zeroed at calibration, and reset by the
dashboard's **Re-zero gyro / yaw** button. It is relative yaw, not absolute compass heading.

## MPU identity warning

The fitted MPU module answered at `0x69` but returned **`WHO_AM_I=0x74`**, not the MPU6050 value
`0x68`. Stage 1 therefore prints `ID_UNVERIFIED_REGISTER_READ_OK` if its registers respond. This
is **not** proof that the chip is a genuine MPU6050. Accept it only after tilt produces smooth,
repeatable acceleration changes and rotation produces smooth, repeatable gyro changes; the exact
chip identity remains unverified.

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
