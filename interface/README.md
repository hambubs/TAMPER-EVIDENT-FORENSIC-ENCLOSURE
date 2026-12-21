# Live custody dashboard

A local HTML interface for the enclosure's cumulative diagnostic stream. It fuses MPU acceleration,
gyro, RTC time, LDR light state, reed state, evidence-switch state, motion class and SD/LED status
into a single browser view, including a 3D box orientation display.

## Run it

From the project root:

```powershell
python interface/dashboard.py --port COM6
```

Open **http://127.0.0.1:8765** in a browser. The only third-party dependency is `pyserial`, already
used by the serial interface.

If no board is available:

```powershell
python interface/dashboard.py --demo
```

The demo generates synthetic tilt and gyro motion, not physical evidence.

**Close any `pio device monitor` before opening the dashboard**: COM6 cannot be shared. When
uploading, use `python upload_stage.py N --port COM6 --no-monitor`.

## Gyro / relative-yaw calibration steps

The fitted 6-axis MPU reports `WHO_AM_I=0x74` (not MPU6050 `0x68`), so the gyro zero-rate bias must
be measured while the box is still. The browser calibrates automatically when the diagnostic stream
is present; you can also press **Re-zero gyro / yaw**.

1. Put the box flat and still on a stable surface (do not hold or rotate it). Keep it level.
2. Start the dashboard (or press **Re-zero gyro / yaw**). It needs 20 quiet, stationary samples at
   10 Hz = about **2 seconds** after the serial stream is open.
3. Wait until the note shows `Static tilt is gravity-referenced; yaw is gyro-relative to the
   calibration zero (not compass heading)` and the gyro card shows `READY_RELATIVE_YAW` with a
   bias. The yaw reading is now `0°` at the calibrated orientation.
4. Keep the box flat and rotate it slowly left/right to verify the yaw sign; the 3D box should turn
   about the vertical axis. Yaw is **relative** to step 1 and will drift slowly.
5. For a tilt check, gently tip the box while watching roll/pitch. During handling the display
   switches to gyro-propagated attitude and is labelled as not gravity-verified.
6. If you move the box during calibration, the quiet-window check rejects the sample and restarts;
   put it down and keep still until `READY_RELATIVE_YAW` appears.
7. Scale check (not automated): rotate the box exactly one full turn about vertical and return it
   to the same mark. The yaw should return to near the start (within drift/scale error). The host
   uses an **assumed** MPU-6050 register-map scale of `131 LSB/(deg/s)` for ±250 dps; it is not yet
   measured on this 0x74 module.

## Python on the ESP32?

MicroPython or CircuitPython can run on ESP32-S3, but it is **not the right implementation for this
project**. The custody firmware is C++ with an NVS-backed HMAC/SHA-256 log chain and atomic anchor
handling. Rewriting that in MicroPython would discard tested behavior and add a second firmware tree.

This dashboard therefore uses:

```text
ESP32-S3 C++ diagnostics → USB-UART serial → host Python parser → localhost HTML dashboard
```

The host handles presentation and gyro integration only. The ESP32 remains the custody recorder.

## What the interface shows

- MPU X/Y/Z acceleration in mg (all three axes), magnitude, motion class and delta.
- Raw gyro X/Y/Z ticks, calibration state and zero-rate bias.
- RTC time and validity.
- LDR voltage/span and dark/bright-possible state.
- Reed open/closed.
- Evidence switch mask/chain plus individual SW1–SW4 states; keypad.
- SD/LED status when present.
- A live box model rotated by roll, pitch and **relative yaw**.
- The recent serial evidence stream.

## Movement claims

The MPU supports these statements, and nothing beyond them:

1. **Raw samples** — `MPU_ACCEL_MG` and `MPU_GYRO_RAW` values with device `UP_MS` at the diagnostic
   cadence. The RTC may still show its reset date until a real time is set.
2. **Static tilt** — roll and pitch relative to gravity, valid only while `MOTION_CLASS=STABLE` and
   gravity magnitude is in the diagnostic band (800–1250 mg). Uncalibrated; approximate.
3. **Handling/impact-class events** — threshold crossings on a 50 ms acceleration delta. Provisional,
   describe acceleration readings only, and are not tamper verdicts.
4. **Tilt changes** — the difference between two static orientations.
5. **Relative yaw** — gyro integration of all three axes in a quaternion, zeroed during stationary
   calibration. It is relative to the calibration pose, drifts over time, and is not a compass
   heading. While moving, attitude is gyro-propagated and not gravity-verified.

It cannot support: absolute compass heading, position, path or trajectory, direction of travel in a
map frame, distance, speed, velocity, number of moves, route, floor changes, impact force or drop
height. Absolute heading needs a magnetometer or external reference, and this hardware has neither.
There is no barometer. Deriving distance or velocity would require double-integrating an
uncalibrated, bias-affected acceleration signal, which drifts without bound and is not defensible as
evidence.

Serial output is diagnostic and is not covered by the SHA-256/HMAC custody chain; only
`custody.csv`, verified by `verify/verify.py`, is evidence of record. For point-by-point capture, Raw Stage 09 samples are firmware trace records; this repository
does not include the removed staged diagnostic scripts.

## Scientific limitations

- **Yaw is relative, not absolute.** A 6-axis accel+gyro has no compass reference. The gyro derives
  relative yaw; it drifts and needs re-zeroing after moving the box or restarting the dashboard.
- **Static tilt gate.** Roll/pitch are gravity-valid only while `MOTION_CLASS=STABLE` and gravity
  magnitude is in the deliberately wide 800–1250 mg diagnostic band. During handling the display
  switches to gyro-propagated 3-axis attitude and is labelled accordingly.
- **Unverified gyro identity and scale.** The fitted chip identifies as `0x74`, not MPU6050 `0x68`.
  The host uses the MPU-6050 register-map assumption `131 LSB/(deg/s)` for ±250 dps; a physical
  360° check is still required. Angles are approximate, not precision measurements.
- The cumulative stages stream paired acceleration and raw gyro at 10 Hz with `UP_MS`; the browser
  polls at 10 Hz. `MPU_FIRST_MG` is only a boot reference for motion deltas and is never treated as
  live orientation data.
- Calibration rejects windows with >100 raw ticks peak-to-peak gyro spread (measured static noise
  was ~4–6 ticks standard deviation), so smooth horizontal turning cannot be mistaken for zero rate.
- RTC timestamps remain reset-default until a real time is set.

## Security

The server binds only to `127.0.0.1`. It has one write endpoint, `POST /api/calibrate`, which only
resets host-side gyro calibration/yaw; it sends no command to the ESP32 and does not change custody
data or logs. No HMAC keys, PINs or secrets are sent to the browser. It is not a replacement for
`verify/verify.py`; it is a live diagnostic view.

## Tests

Unit-test files have been omitted from this public repository. The dashboard is a live diagnostic
view and should be treated as UNVERIFIED until tested against real serial data.

Eleven historical dashboard test cases covered stage parsing (including four-corner masks), axis
signs, scale invariance, live-vs-boot samples, motion/magnitude gating, gyro zero-rate calibration,
relative-yaw direction and sign, three-axis gyro propagation, calibration motion rejection, and
serial-gap handling.
