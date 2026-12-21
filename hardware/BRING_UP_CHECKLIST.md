# One-module-at-a-time firmware bring-up

Use the main firmware in `firmware/src/main.cpp` and add one hardware section at a time.
Power off before every wiring change and run the serial commands from `hardware/WIRING.md`.

## 1. Bare board

- [ ] Remove every external module and leave only ESP32-S3 USB power.
- [ ] Meter `3V3` to GND: approximately 3.3 V.
- [ ] Open PlatformIO serial monitor at 115200 baud and confirm the heartbeat and boot reason.
- [ ] Upload the main firmware only after `firmware/include/secrets.example.h` has been copied to
  git-ignored `firmware/include/secrets.h` and edited locally.

## 2. DS3231 + MPU6050

- [ ] Start with MPU: `VCC→3V3`, `GND→GND`, `SDA→GPIO8`, `SCL→GPIO9`, `AD0→3V3`.
- [ ] Leave `INT`, `XCL`, and `XDA` disconnected.
- [ ] Add DS3231 at `0x68` on the same I²C bus.
- [ ] Confirm the scan reports `0x68` and `0x69` and nothing else.
- [ ] `PINS` must show valid MPU acceleration and RTC health.

The fitted MPU WHO_AM_I value must not be assumed to be a definitive MPU6050 identity; the
motion diagnostic is explicitly UNVERIFIED until the real sample response is recorded.

## 3. microSD

- [ ] Identify the module before supplying VCC.
- [ ] A regulated/level-shifted module may use 5 V; a bare breakout uses 3.3 V.
- [ ] Confirm CS=10, MOSI=11, SCK=12, MISO=13.
- [ ] Append and read back one record; remove and reinsert the card once.
- [ ] Confirm the persisted sequence/hash checkpoint survives reboot.

## 4. Keypad

- [ ] Rows R1–R4 → GPIO14/15/16/17.
- [ ] Columns C1–C3 → GPIO2/18/21; C4 remains open.
- [ ] Verify all 12 assigned keys in `PINS` or the serial interface.
- [ ] Do not guess a keypad ribbon's mapping; identify rows/columns with continuity.

## 5. Reed and evidence corners

- [ ] Reed lead → GPIO5, other lead → GND. No resistor network.
- [ ] Reed closed = LOW; reed open = HIGH.
- [ ] SW1.C → GPIO42, SW2.C → GPIO41, SW3.C → GPIO40, SW4.C → GPIO39.
- [ ] Join each switch NO terminal to GND; leave NC terminals open.
- [ ] Verify `1111` only with all four corners pressed and confirm `0001–0111` is partial support.

## 6. LDR + LEDs

- [ ] GL5528 `VCC→3V3`, `GND→GND`, `AO→GPIO6`, `DO` open.
- [ ] With the lid closed, send `LDR DARK`; with the lid open, send `LDR LIGHT`; then `LDR APPLY`.
- [ ] Green LED: GPIO4 → measured 330 Ω → anode → cathode GND.
- [ ] Red LED: GPIO47 → measured 330 Ω → anode → cathode GND.

## 7. Mechanical closure test

- [ ] Print only a coupon or measured interface first — there is no public full-box STL or CAD file.
- [ ] Record the coupon fit in `MEASUREMENT_TABLE.md` before any full-size print.
- [ ] Do not claim a physical fit until all measured dimensions pass on the real printer.
- [ ] Measure the reed/magnet pair, evidence envelope, switch travel/force, module heights,
  lip clearance, LED flange clearance, and LDR sensor position.
- [ ] Record every measured value in `hardware/MEASUREMENT_TABLE.md`.
- [ ] Run a real power cut during a write and confirm the checkpoint/hold behaviour.

## Safety rules

1. Disconnect USB and external 5 V before any wiring change.
2. Never connect a 5 V source to a bare 3.3 V SD breakout or signal line.
3. Never connect both USB-C and an external 5 V module as separate sources.
4. Do not fit a non-rechargeable coin cell in the RTC until its charging circuit is checked.
5. Do not connect the evidence phone to the ESP32 for data or charging.
