# Motion trace design and reuse boundary

## Purpose

Capture point-by-point acceleration samples for forensic annotation. This is not navigation.

## Existing local code examined

Reusable concept found in the drone project:

- `C:\Users\sahil rai\CrackTheUncrackable\dronework\cracktheuncrackable\simulation\gps_denied_navigation.py`
  - `VisualInertialOdometry` implements IMU dead-reckoning at lines 132–245 of that file.
  - It integrates `accel_xy`, blends a correction from optical flow, and tracks
    `position_confidence`.
  - That estimator depends on a second independent velocity reference: optical flow and/or GPS.
  - It is a simulation estimator, not a validated physical path measurement.

## Why the full drone path estimator is not reused here

The 26MSDFR022 enclosure has none of the required reference inputs:

- no optical-flow sensor
- no camera
- no GPS/external fix
- no verified gyro identity or scale; `WHO_AM_I=0x74` and the MPU-6050 register-map assumption
  remain unverified (cumulative stages stream raw ticks to the host dashboard for relative-yaw
  calibration, but that is not an absolute heading reference)
- no accelerometer calibration for the installed clone
- no proven orientation filter during motion (the dashboard's gyro propagation is uncalibrated
  and relative)

Therefore only the sample-capture concept is reused. No position, velocity, heading, distance or
path estimate is produced by this repository.

## What is implemented

- `diagnostics/src/stage09_motion_trace.cpp`
  - read-only acceleration stream at the existing 20 Hz poll rate
  - optional read-only gyro registers `0x43`–`0x48`, tagged `UNVERIFIED`
  - emits per-sample values only; no integration or filter
- `diagnostics/motion_trace.py`
  - parses and logs raw samples to CSV
  - host arrival time added, because individual samples are not device-timestamped
  - optional static bench offset; explicitly not dynamic gravity removal
  - no path/position/velocity calculation
- `diagnostics/tests/test_motion_trace.py`
  - checks raw parsing, standard mg→m/s² conversion, static offset labeling, CSV output
  - fails if any path/position/velocity field appears

## Honest claims

Supported:

- ordered raw acceleration samples with monotonic uptime and sequence
- static gravity-relative roll/pitch display only while motion is stable
- handling/impact-threshold events

Not supported:

- position, path, trajectory
- absolute heading / compass yaw (relative host-side gyro yaw is not an absolute heading)
- distance, speed, velocity
- route, floor changes, number of moves
- impact force or drop height

The motion trace is diagnostic. It is not covered by the custody HMAC/SHA-256 log chain.