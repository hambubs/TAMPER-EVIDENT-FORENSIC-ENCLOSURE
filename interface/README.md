# Live custody dashboard

A local HTML interface for the enclosure's cumulative diagnostic stream. It fuses MPU acceleration,
RTC time, LDR light state, reed state, evidence-switch state, motion class and SD/LED status into a
single browser view, including a 3D box orientation display.

## Run it

From the project root:

```powershell
python interface/dashboard.py --port COM6
```

Open **http://127.0.0.1:8765** in a browser. The only third-party dependency is `pyserial`, already
used by `hardware/serial_diag.py`.

If no board is available:

```powershell
python interface/dashboard.py --demo
```

The demo generates synthetic tilt, not physical evidence.

**Close any `pio device monitor` before opening the dashboard**: COM6 cannot be shared. When
uploading, use `python upload_stage.py N --port COM6 --no-monitor`.

## Python on the ESP32?

MicroPython or CircuitPython can run on ESP32-S3, but it is **not the right implementation for this
project**. The custody firmware is C++ with an NVS-backed HMAC/SHA-256 log chain and atomic anchor
handling. Rewriting that in MicroPython would discard tested behavior and add a second firmware tree.

This dashboard therefore uses:

```text
ESP32-S3 C++ diagnostics → USB-UART serial → host Python parser → localhost HTML dashboard
```

The host handles presentation only. The ESP32 remains the custody recorder.

## What the interface shows

- MPU X/Y/Z acceleration in mg (all three axes) and magnitude, motion class and delta.
- RTC time and validity.
- LDR voltage/span and dark/bright-possible state.
- Reed open/closed.
- Evidence switch mask/chain plus individual SW1–SW4 states; keypad.
- SD/LED status when present.
- A live box model rotated by **roll and pitch only**.
- The recent serial evidence stream.

## Movement claims

The accelerometer supports exactly four statements, and nothing beyond them:

1. **Raw samples** — `MPU_ACCEL_MG` values in stream order at the diagnostic cadence. Samples are not
   individually device-timestamped; the RTC may still show its reset date until a real time is set.
2. **Static tilt** — roll and pitch relative to gravity, valid only while the motion class is stable
   and magnitude is in the diagnostic band. Uncalibrated; approximate.
3. **Handling/impact-class events** — threshold crossings on a 50 ms acceleration delta. These are
   provisional, describe the acceleration reading only, and are not tamper verdicts.
4. **Tilt changes** — the difference between two static orientations.

It cannot support: absolute path or trajectory, position, direction of travel, heading/yaw,
distance, speed or velocity, number of moves, route, floor changes, impact force or drop height.
Yaw is unobservable from a single gravity vector; the fitted gyro (identity `0x74`) is not used as
a verified heading source (Stage 9 only logs raw gyro register values tagged `UNVERIFIED`), and
there is no magnetometer, barometer or external reference. Deriving distance or velocity would require
double-integrating an uncalibrated, bias-affected acceleration signal, which drifts without bound
and is not defensible as evidence.

Serial output is diagnostic and is not covered by the SHA-256/HMAC custody chain; only
`custody.csv`, verified by `verify/verify.py`, is evidence of record. For point-by-point capture,
use `diagnostics/stage09_motion_trace` plus `diagnostics/motion_trace.py`.

## Scientific limitations

- **Yaw is unavailable.** An accelerometer gives one gravity reference vector, so there is no heading.
- The display is valid only while `MOTION_CLASS=STABLE` and gravity magnitude is within a deliberately
  wide diagnostic band (800–1250 mg). During handling/impact, the last stable orientation is held.
- The fitted chip identifies as `0x74`, not MPU6050 `0x68`, and there is no calibration. Angles are
  approximate, not precision measurements.
- The cumulative stages stream `MPU_ACCEL_MG` at 10 Hz for orientation and the browser polls at
  10 Hz; `MPU_FIRST_MG` is only a boot reference for motion deltas and is never treated as live
  orientation data.
- The fitted gyro registers are not used as a verified heading source.
- RTC timestamps remain reset-default until a real time is set.

## Security

The server binds only to `127.0.0.1` and has no write or command API. No HMAC keys, PINs or secrets
are sent to the browser. It is not a replacement for `verify/verify.py`; it is a live diagnostic view.

## Tests

```powershell
python interface/test_dashboard.py
```

Seven tests cover stage parsing (including four-corner masks), axis signs, scale invariance,
live-vs-boot samples, and motion / magnitude gating.