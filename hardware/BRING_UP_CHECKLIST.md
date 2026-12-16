# One-module-at-a-time bring-up — do this in order

## Use the staged programs in `diagnostics/`

Each stage is a cumulative uploadable program: it re-checks the accepted parts and adds the next
part so the final enclosure behaviour is built incrementally. For debug bring-up, the RTC is on a
separate I2C bus (`SDA=GPIO1`, `SCL=GPIO46`) while the MPU stays on `SDA=GPIO8`, `SCL=GPIO9`.
Unrelated GPIOs remain inputs. From `diagnostics/`:

```powershell
python upload_stage.py 1 --port COM6   # MPU6050 first
python upload_stage.py 2 --port COM6   # then RTC
python upload_stage.py 3 --port COM6   # then LDR
python upload_stage.py 4 --port COM6   # then reed
python upload_stage.py 5 --port COM6   # then switch chain
python upload_stage.py 6 --port COM6   # then keypad
python upload_stage.py 7 --port COM6   # then LEDs with 330R resistors
python upload_stage.py 8 --port COM6   # then SD after confirming VCC
```

See `diagnostics/README.md` for exact wiring and pass evidence. Power off before every wiring
change. The fitted MPU returned ID `0x74`, so exact chip identity remains UNVERIFIED until its
acceleration response is checked. The older recovery-only procedure below is retained for the
bare-board GPIO test; do not use its `AUTO` command with modules attached.

Recovery firmware is now flashed on COM6. It boots with every project GPIO as an input.
Verified 14 Dec 2026: `CHIP=ESP32-S3 REV=2`, `FLASH_BYTES=16777216`,
`PSRAM_BYTES=8388608`, `SCAN FOUND=0`, stable heartbeat. Read-only `INPUTS` measured
`REED_GPIO5=1 EVIDENCE_GPIO7=1 LDR_GPIO6_MV=1055` before removal.

## Rules that prevent another damaged module

1. **Power off before every wiring change**: unplug USB-C and disconnect the external 5 V module.
2. **Never run `AUTO` with anything connected.** It drives SDA, SCL, SD and keypad pins as outputs.
3. **The IN-OUT pads are on the ESP32 board, not the breadboard.** Leave them open for now. They
   are not needed for MPU/RTC/LDR/keypad/switches/LEDs. Bridge them only if a 5 V-rated SD module
   must be powered from USB, and then never attach the external 5 V module at the same time.
4. Do not use the ESP32 `5V` pin as an output while IN-OUT is open. Your 240 mV reading is leakage,
   not a supply. It does not explain overvoltage damage.
5. No signal line may exceed 3.3 V. A bare microSD breakout uses 3.3 V; only a regulated,
   level-shifted SD module may use 5 V. Identify the module before connecting VCC.
6. Do not power a chip through its signal pins. If a module's VCC is disconnected, its SDA/SCL/INT
   must not be driven. This is why the recovery firmware boots with all pins as inputs.
7. No CR2032 in a ZS-042 until its charging circuit has been inspected.
8. After each module: check the heartbeat, run the listed command, and only then power off and add
   the next one. A stuttering heartbeat or hot chip means power off immediately.

## Step 0 — bare board and supply

- [ ] Remove RTC, SD, LDR, switches and keypad. Leave only ESP32 USB power.
- [ ] Meter `3V3` to GND: approximately 3.3 V. Meter `5V`: your ~240 mV is expected with IN-OUT open.
- [ ] `python hardware/serial_diag.py INFO SCAN` → 16 MB flash, 8 MB PSRAM, `FOUND=0`.
- [ ] Only after confirming the board is bare, run `AUTO` and meter each pin HIGH/LOW. Order:
  `4 47 1 2 5 6 7 8 9 10 11 12 13 14 15 16 17 18 21`, 4 s HIGH then 4 s LOW. Expected HIGH is
  about 3.3 V (GPIO4 previously measured 3.37 V), LOW about 0 V. `OFF` returns all pins to input.

## Step 1 — MPU6050 only

Power off. Connect only:
`VCC→3V3`, `GND→GND`, `SDA→GPIO8`, `SCL→GPIO9`, **`AD0→3V3`**. `INT/XCL/XDA` open.

- [ ] No-power: AD0 continuity to 3V3, no VCC-GND short.
- [ ] Power on; `python hardware/serial_diag.py SCAN MPU`.
- [ ] Expected: `I2C_FOUND=0x69`, `MPU6050_WHO_AM_I=0x68`, `MPU6050=PASS ACCEL_MG=...`.
- [ ] Tilt the board and rerun `MPU`: the three acceleration values must change smoothly. One axis
  near +1000 mg or -1000 mg at rest is normal gravity, not a fault.

## Step 2 — add DS3231 RTC on the debug-only second I2C bus

Power off. Keep the MPU on GPIO8/GPIO9. Rewire the RTC to:
`VCC→3V3`, `GND`, `SDA→GPIO1`, `SCL→GPIO46`; `SQW/32K/BAT` open, no coin cell yet.

- [ ] `MPU_BUS_FOUND=0x69` and `RTC_BUS_FOUND=0x68`. Any other result: stop.
- [ ] `RTC_STATUS=ACK_AT_0x68` and a valid `CUSTODY_RTC_TIME`.
- [ ] `MPU` still streams acceleration, and `MOTION_CLASS` changes when the unit is handled.

## Step 3 — add microSD

Power off. Identify the module first. Connect `CS=10 MOSI=11 SCK=12 MISO=13 GND`; choose VCC only
after confirming whether it is a 5 V regulated module or a 3.3 V bare breakout.

- [ ] `SCAN` still shows only `0x68` and `0x69`; heartbeat steady.
- [ ] SD append/read-back is tested with the main firmware only after the passive checks pass.

## Step 4 — add LDR module

Power off. Add `VCC→3V3`, `GND`, `AO→GPIO6`; `DO` open. No external divider.

- [ ] `INPUTS` prints `LDR_GPIO6_MV`. Cover and uncover the sensor; the millivolts must move.
- [ ] Do not calibrate until the module is in its final enclosure position and the lid can be closed.

## Step 5 — add evidence switches

Power off. Wire the series chain `GPIO7 → SW1 → SW2 → SW3 → SW4 → GND`.

- [ ] `INPUTS`: all pressed = `EVIDENCE_GPIO7=0`.
- [ ] Release each corner separately: each must produce `EVIDENCE_GPIO7=1` on its own.

## Step 6 — add keypad

Power off. Rows `14 15 16 17`; columns `2 18 21`; fourth column open.

- [ ] Run `KEYS` with no key pressed → `PRESSED=0`.
- [ ] Hold one key at a time and rerun `KEYS`; each must identify one row and one column.

## Step 7 — add reed, LEDs, resistors and capacitors

Power off for every change.

- [ ] Reed: one lead GPIO5, other GND. `INPUTS`: magnet present = `REED_GPIO5=0`; removed = 1.
- [ ] Green: GPIO4 → **330 Ω in series** → LED anode → cathode GND. `G4H`/`G4L` toggles it.
- [ ] Red: GPIO47 → **330 Ω in series** → LED anode → cathode GND. `G47H`/`G47L` toggles it.
- [ ] Measure the resistor with the ohmmeter before insertion. The LED is never connected directly
  between a GPIO and GND. Verify polarity: long lead = anode.
- [ ] Add 100 nF at MPU/RTC/SD supplies and 470 µF across the chosen 5 V input with correct polarity.

## Why the ADXL345/LEDs may have failed — hypotheses, not a proven root cause

The repo has no measurements from the failure, so a definite cause cannot honestly be named.
The technically plausible mechanisms to rule out are:

- 5 V on a 3.3 V-only ADXL345 VCC or signal pin, or reversed VCC/GND.
- A module left unpowered while I²C/INT pins were driven, causing parasitic power through its ESD
  diodes and possible latch-up. The open IN-OUT jumper makes this **more** plausible because a
  module expected to be powered from the 5 V pin would actually have had no VCC.
- Driving SDA/SCL as outputs during an `AUTO` GPIO test with a module connected, causing contention.
- LEDs fitted without the 330 Ω resistor actually in series, or a GPIO shorted directly to GND.
  A reversed LED at 3.3 V normally just stays dark; direct overcurrent is the damaging condition.
- Hot-plugging, a breadboard rail assumed continuous when it was split, or two 5 V sources tied
  together.

IN-OUT being open explains **missing 5 V**, not overvoltage. Leave it open during this diagnostic.
