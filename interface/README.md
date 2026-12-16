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

- MPU X/Y/Z acceleration in mg, motion class and delta.
- RTC time and validity.
- LDR voltage/span and dark/bright-possible state.
- Reed open/closed.
- Evidence switch mask/chain and keypad.
- SD/LED status when present.
- A live box model rotated by **roll and pitch only**.
- The recent serial evidence stream.

## Scientific limitations

- **Yaw is unavailable.** An accelerometer gives one gravity reference vector, so there is no heading.
- The display is valid only while `MOTION_CLASS=STABLE` and gravity magnitude is within a deliberately
  wide diagnostic band (800–1250 mg). During handling/impact, the last stable orientation is held.
- The fitted chip identifies as `0x74`, not MPU6050 `0x68`, and there is no calibration. Angles are
  approximate, not precision measurements.
- The cumulative stages emit `MPU_ACCEL_MG` at 2 Hz for orientation; `MPU_FIRST_MG` is only a boot
  reference for motion deltas and is never treated as live orientation data.
- RTC timestamps remain reset-default until a real time is set.

## Security

The server binds only to `127.0.0.1` and has no write or command API. No HMAC keys, PINs or secrets
are sent to the browser. It is not a replacement for `verify/verify.py`; it is a live diagnostic view.

## Tests

```powershell
python interface/test_dashboard.py
```

Six tests cover stage parsing, axis signs, scale invariance, live-vs-boot samples, and motion /
magnitude gating.