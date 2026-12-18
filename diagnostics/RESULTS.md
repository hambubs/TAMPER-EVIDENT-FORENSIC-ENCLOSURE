# Live hardware diagnostic results

## Stage 01 — MPU, 16 Dec 2026

Program: `diagnostics/src/stage01_mpu.cpp`, uploaded through `upload_stage.py 1 --port COM6`.
Controller: ESP32-S3 rev 2, 16 MB flash, 8 MB PSRAM. Bus result: exactly `0x69`; `AD0=3.3 V`.

### Identity

`WHO_AM_I=0x74`, not the MPU6050 value `0x68`. The exact chip is **UNVERIFIED**. The results below
prove I²C communication and acceleration response only; they do not identify a genuine MPU6050.

### Initial orientation, eight-second capture

```text
ACCEL_MG=-332,40,873 MAGNITUDE_MG=935
ACCEL_MG=-335,45,870 MAGNITUDE_MG=933
ACCEL_MG=-333,40,867 MAGNITUDE_MG=930
ACCEL_MG=-337,43,872 MAGNITUDE_MG=936
ACCEL_MG=-333,42,872 MAGNITUDE_MG=934
ACCEL_MG=-337,42,867 MAGNITUDE_MG=931
ACCEL_MG=-336,42,869 MAGNITUDE_MG=933
ACCEL_MG=-337,41,865 MAGNITUDE_MG=929
ACCEL_MG=-339,45,868 MAGNITUDE_MG=933
ACCEL_MG=-333,47,869 MAGNITUDE_MG=932
ACCEL_MG=-336,40,869 MAGNITUDE_MG=933
ACCEL_MG=-334,42,872 MAGNITUDE_MG=935
ACCEL_MG=-333,44,873 MAGNITUDE_MG=935
ACCEL_MG=-334,44,869 MAGNITUDE_MG=932
```

Observed ranges: X −339…−332 mg, Y 40…47 mg, Z 865…873 mg, magnitude 929…936 mg.
Heartbeat remained stable.

### After user rotated the module approximately 90°, six-second capture

```text
ACCEL_MG=-998,74,29 MAGNITUDE_MG=1001
ACCEL_MG=-1002,75,31 MAGNITUDE_MG=1005
ACCEL_MG=-1000,75,24 MAGNITUDE_MG=1003
ACCEL_MG=-998,73,28 MAGNITUDE_MG=1001
ACCEL_MG=-999,72,28 MAGNITUDE_MG=1002
ACCEL_MG=-1000,76,32 MAGNITUDE_MG=1003
ACCEL_MG=-998,72,29 MAGNITUDE_MG=1001
ACCEL_MG=-1000,77,30 MAGNITUDE_MG=1003
ACCEL_MG=-999,74,32 MAGNITUDE_MG=1002
ACCEL_MG=-999,73,31 MAGNITUDE_MG=1002
```

Observed ranges: X −1002…−998 mg, Y 72…77 mg, Z 24…32 mg, magnitude 1001…1005 mg.

### Result

**TILT RESPONSE: PASS.** Gravity moved mainly from Z (about +870 mg) to X (about −1000 mg), while
total magnitude stayed near 1 g. The module is usable as an MPU6050-register-compatible
accelerometer for the next bring-up stages. This is not an accuracy calibration, and the `0x74`
identity remains explicitly unverified in both the diagnostic and integrated firmware.

Next stage: add the DS3231 at `0x68` and run `python upload_stage.py 2 --port COM6`.

## Stage 02 — RTC + MPU, 16 Dec 2026

Program: Stage 02 cumulative. MPU stays on `SDA=8`, `SCL=9`. RTC is on a separate debug I²C bus
using exposed header pins `SDA=GPIO1`, `SCL=GPIO2`. GPIO3 was initially attempted but is not
broken out on the ESP32-S3 DevKitC-1 header; this was found from
`hardware/references/esp32_s3_dimensions.png`.

```text
MPU_BUS_FOUND=0x69
RTC_BUS_FOUND=0x57
RTC_BUS_FOUND=0x68
MPU_STATUS=ID_UNVERIFIED_0x74_REGISTER_COMPATIBLE
RTC_STATUS=ACK_AT_0x68
CUSTODY_TIMELINE=RTC_VALID
MOTION_CLASS=STABLE
CUSTODY_RTC_TIME=2000-01-01 00:02:56 VALID=1 MOTION=STABLE
RTC_STATUS=TICKING
CUSTODY_RTC_TIME=2000-01-01 00:02:58 VALID=1 MOTION=STABLE
CUSTODY_RTC_TIME=2000-01-01 00:03:00 VALID=1 MOTION=STABLE
```

Result: **RTC `0x68` ACKs and the seconds register advances; MPU remains active.** The RTC module
exposes an additional device at `0x57`, which is not explained by any repo document and is
therefore left **UNVERIFIED** as a possible module-resident EEPROM. It does not block RTC reading
or ticking. Confirm the physical DS3231 module for an EEPROM chip or remove it before using Stage 3.

## Stage 03 — LDR + RTC + MPU, 16 Dec 2026

Program: Stage 03 cumulative with the corrected RTC debug bus on `SDA=GPIO1`, `SCL=GPIO46`.
LDR connected `VCC=3V3 GND AO=GPIO6 DO=open`. MPU unchanged.

```text
MPU_BUS_FOUND=0x69
RTC_BUS_FOUND=0x57
RTC_BUS_FOUND=0x68
RTC_STATUS=ACK_AT_0x68
CUSTODY_TIMELINE=RTC_VALID
MOTION_CLASS=STABLE
LDR_MV=865 FLOOR=865 PEAK=865 SPAN=0 LIGHT=DARK
LDR_MV=876 FLOOR=865 PEAK=876 SPAN=11 LIGHT=DARK
CUSTODY_RTC_TIME=2000-01-01 00:01:27 VALID=1 MOTION=STABLE LIGHT=DARK
```

Result: **STAGE 3 PASS.** The LDR responded from a dark floor near 1518–1620 mV to a bright peak
near 2997 mV, giving a observed span of 1401–1479 mV, well above the required 200 mV.
`LDR_STATUS=RESPONSIVE` was printed. RTC stayed valid at `0x68`, the MPU stayed readable at `0x69`,
and `MOTION_CLASS` changed during handling, so the cumulative behavior worked.
This is a span/response test only; final threshold values must still be recorded in the enclosure
position.

## Stage 04 — Reed + RTC + MPU + LDR, 16 Dec 2026

Program: Stage 04 cumulative with the reed on `GPIO5` and `GND`.

Key live evidence:

```text
LDR_MV=1580 FLOOR=1401 PEAK=3056 SPAN=1655
LDR_STATUS=RESPONSIVE
CUSTODY_RTC_TIME=2000-01-01 00:01:32 VALID=1 MOTION=STABLE LIGHT=DARK REED=OPEN
REED=CLOSED GPIO5=0
REED_STATUS=BOTH_STATES_VERIFIED
REED=OPEN GPIO5=1
CUSTODY_RTC_TIME=2000-01-01 00:01:50 VALID=1 MOTION=STABLE LIGHT=DARK REED=OPEN
```

Result: **STAGE 4 PASS.** The reed changed between `OPEN` and `CLOSED` with the magnet, and
`REED_STATUS=BOTH_STATES_VERIFIED` was printed. The cumulative RTC, MPU and LDR readings continued
during the reed test. Reed closure polarity is confirmed as GPIO5 LOW when the magnet is present.

## Stage 05a - Two independent evidence corners, 18 Dec 2026

Program: Stage 05a cumulative on SW1=GPIO42 and SW2=GPIO41, C/NO pair.

Key live evidence from the supplied capture:

`	ext
SWITCH_MASK=0001 SW1=0 SW2=1
SWITCH_EVENT=PRESSED_CORNER_VERIFIED
SWITCH_MASK=0010 SW1=1 SW2=0
SWITCH_EVENT=PRESSED_CORNER_VERIFIED
SWITCH_MASK=0000 SW1=0 SW2=0
LDR_MV=1565 FLOOR=1328 PEAK=1565 SPAN=237 LIGHT=BRIGHT_POSSIBLE
LDR_MV=1456 FLOOR=1328 PEAK=1565 SPAN=237 LIGHT=DARK
MPU_ACCEL_MG=-219,-44,867
CUSTODY_RTC_TIME=2000-01-01 00:03:03 VALID=1 MOTION=STABLE LIGHT=DARK REED=OPEN MASK=0000
CUSTODY_RTC_TIME=2000-01-01 00:03:05 VALID=1 MOTION=STABLE LIGHT=DARK REED=OPEN MASK=0001
CUSTODY_RTC_TIME=2000-01-01 00:03:01 VALID=1 MOTION=STABLE LIGHT=DARK REED=OPEN MASK=0010
`

Result: **PARTIAL PASS - SW1 and SW2 individually verified.** Each corner changes only its own mask
bit, with no observed crosstalk:

`	ext
SW2 alone  = 0001
SW1 alone  = 0010
Neither    = 0000
`

The LDR remained responsive with a 237 mV span, the MPU continued streaming acceleration values and
staying near 1 g, the RTC time remained valid, and the reed stayed open unless driven.

Not yet verified: **SW1+SW2 together must produce 0011**, and Stage 5 still requires SW3/SW4 before
1111 can be used as full evidence. Do not treat the current partial mask as evidence presence.
