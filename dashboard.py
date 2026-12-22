"""DFIS 26MSDFR022 live diagnostic dashboard.

Python runs on the HOST computer, not on the ESP32. The ESP32 streams cumulative
stage diagnostics over its CH343 USB-UART link. This process reads the stream,
fuses the fields into one state, and serves the browser UI from static/index.html.

Orientation:
  - roll/pitch are gravity-relative when the static gate passes (STABLE and
    800-1250 mg), using the accelerometer only.
  - yaw is RELATIVE to the gyro zero point set during stationary calibration.
    It is integrated from all three raw gyro axes (quaternion), corrected by
    the accelerometer when static. It is not an absolute compass heading.

Usage:
    python dashboard.py --port COM6
    python dashboard.py --demo --http 8765

Dependencies: Python 3.10+ and pyserial.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import re
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

try:
    import serial
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Install pyserial: python -m pip install pyserial") from exc

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"

# Static-tilt diagnostic band carried over from the accelerometer-only view.
# This is a deliberately wide diagnostic gate, not a calibrated spec limit.
STATIC_MIN_MG = 800.0
STATIC_MAX_MG = 1250.0

# Gyro scale is an MPU-6050 register-map ASSUMPTION, not verified on WHO_AM_I=0x74:
# GYRO_CONFIG=0 selects +/-250 dps; the MPU-6050 register map gives 131 LSB/(deg/s).
# The same factor is applied to X/Y/Z. A physical 360-degree check is still required.
GYRO_LSB_PER_DPS = 131.0

# Stationary zero-rate calibration: 20 paired samples at the 10 Hz live stream =
# 2 s. Mean static noise measured on the fitted 0x74 module was ~4.4-6.4 raw ticks
# (5 s capture, 73 samples); 100 ticks peak-to-peak is a conservative motion-reject
# guard, not a sensor specification.
GYRO_CAL_SAMPLES = 20
GYRO_CAL_MAX_SPREAD_RAW = 100.0

# Reject integration across long serial gaps instead of fabricating a large step.
GYRO_MAX_STEP_S = 0.5


def _quat_mul(a: list[float], b: list[float]) -> list[float]:
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return [
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    ]


def _quat_normalize(q: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in q))
    if norm == 0.0:
        return [1.0, 0.0, 0.0, 0.0]
    return [v / norm for v in q]


def _quat_from_euler(roll_rad: float, pitch_rad: float, yaw_rad: float) -> list[float]:
    """Body-to-world quaternion for ZYX order: R = Rz(yaw) Ry(pitch) Rx(roll)."""
    cr, sr = math.cos(roll_rad / 2.0), math.sin(roll_rad / 2.0)
    cp, sp = math.cos(pitch_rad / 2.0), math.sin(pitch_rad / 2.0)
    cy, sy = math.cos(yaw_rad / 2.0), math.sin(yaw_rad / 2.0)
    qx = [cr, sr, 0.0, 0.0]
    qy = [cp, 0.0, sp, 0.0]
    qz = [cy, 0.0, 0.0, sy]
    return _quat_normalize(_quat_mul(_quat_mul(qz, qy), qx))


def _quat_to_euler(q: list[float]) -> tuple[float, float, float]:
    """Return (roll, pitch, yaw) in radians for the ZYX body-to-world quaternion."""
    w, x, y, z = q
    roll = math.atan2(2.0 * (w * x + y * z), 1.0 - 2.0 * (x * x + y * y))
    sin_pitch = max(-1.0, min(1.0, 2.0 * (w * y - z * x)))
    pitch = math.asin(sin_pitch)
    yaw = math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))
    return roll, pitch, yaw


def _quat_integrate(q: list[float], omega_dps: list[float], dt_s: float) -> list[float]:
    """Integrate a body-frame angular rate (deg/s) over dt_s using an exact step."""
    wx, wy, wz = (v * math.pi / 180.0 for v in omega_dps)
    norm = math.sqrt(wx * wx + wy * wy + wz * wz)
    if norm == 0.0 or dt_s <= 0.0:
        return q
    half = 0.5 * norm * dt_s
    s = math.sin(half) / norm
    dq = [math.cos(half), wx * s, wy * s, wz * s]
    return _quat_normalize(_quat_mul(q, dq))


@dataclass
class SensorState:
    connected: bool = False
    port: str = "COM6"
    stage: str = "NO_DATA"
    custodian: str = "?"
    hold_reason: str = ""
    auth_fails: int = 0
    lockout_s: int = 0
    window_s: int = 0
    lid_num: int | None = None
    evidence_num: int | None = None
    seq: int | None = None
    last_line: str = ""
    last_update: float = 0.0
    last_accel_update: float = 0.0
    mpu_ok: bool | None = None
    mpu_identity: str = "UNKNOWN"
    accel_mg: list[int] = field(default_factory=lambda: [0, 0, 0])
    accel_up_ms: int | None = None
    delta_mg: int = 0
    motion: str = "UNKNOWN"
    rtc_ok: bool | None = None
    rtc_time: str = "UNKNOWN"
    rtc_valid: bool | None = None
    light: str = "UNKNOWN"
    ldr_mv: int = 0
    ldr_span: int = 0
    reed: str = "UNKNOWN"
    chain: str = "UNKNOWN"
    switch_mask: str = "0000"
    sw1: bool = False
    sw2: bool = False
    sw3: bool = False
    sw4: bool = False
    key: str = "-"
    leds: str = "UNKNOWN"
    sd: str = "UNKNOWN"

    # Relative-yaw estimator state. gyro_raw ticks are device values; bias is
    # calibrated on the host while the static gate passes.
    gyro_raw: list[int] = field(default_factory=lambda: [0, 0, 0])
    gyro_ok: bool = False
    gyro_cal_ready: bool = False
    gyro_cal_samples: list[list[int]] = field(default_factory=list, repr=False)
    gyro_bias_raw: list[float] | None = None
    gyro_cal_count: int = 0
    last_gyro_up_ms: int | None = None
    last_gyro_host_s: float | None = None
    quat: list[float] = field(default_factory=lambda: [1.0, 0.0, 0.0, 0.0])
    attitude_source: str = "NONE"
    log: deque[str] = field(default_factory=lambda: deque(maxlen=120), repr=False)

    def note(self, line: str) -> None:
        self.last_line = line
        self.last_update = time.time()
        self.log.append(line)

    def accel_magnitude(self) -> float | None:
        x, y, z = self.accel_mg
        if x == 0 and y == 0 and z == 0:
            return None
        return math.sqrt(x * x + y * y + z * z)

    def accel_tilt(self) -> tuple[float, float] | None:
        """Return (roll_rad, pitch_rad) relative to gravity, or None without data."""
        x, y, z = self.accel_mg
        if x == 0 and y == 0 and z == 0:
            return None
        roll = math.atan2(y, z)
        pitch = math.atan2(-x, math.sqrt(y * y + z * z))
        return roll, pitch

    def is_static_reference(self) -> bool:
        magnitude = self.accel_magnitude()
        return (
            self.motion == "STABLE"
            and magnitude is not None
            and STATIC_MIN_MG <= magnitude <= STATIC_MAX_MG
        )

    def calibrate_gyro(self) -> None:
        """Restart stationary zero-rate calibration; relative yaw resets to zero."""
        self.gyro_cal_ready = False
        self.gyro_cal_samples.clear()
        self.gyro_bias_raw = None
        self.gyro_cal_count = 0
        self.last_gyro_up_ms = None
        self.last_gyro_host_s = None
        self.quat = [1.0, 0.0, 0.0, 0.0]
        self.attitude_source = "AWAITING_GYRO_CALIBRATION"

    def _finish_gyro_calibration(self, up_ms: int | None) -> None:
        samples = self.gyro_cal_samples
        count = len(samples)
        bias: list[float] = []
        for axis in range(3):
            values = sorted(sample[axis] for sample in samples)
            middle = count // 2
            if count % 2:
                bias.append(float(values[middle]))
            else:
                bias.append(0.5 * (values[middle - 1] + values[middle]))
        self.gyro_bias_raw = bias
        self.gyro_cal_ready = True
        self.gyro_cal_count = count
        self.gyro_cal_samples = []
        tilt = self.accel_tilt()
        if tilt is not None:
            self.quat = _quat_from_euler(tilt[0], tilt[1], 0.0)
        self.last_gyro_up_ms = up_ms
        self.last_gyro_host_s = time.monotonic()
        self.attitude_source = "GYRO_ZEROED_AT_CALIBRATION"

    def _update_gyro(self, raw: list[int], up_ms: int | None) -> None:
        self.gyro_raw = list(raw)
        self.gyro_ok = True

        if not self.gyro_cal_ready:
            if not self.is_static_reference():
                self.gyro_cal_samples.clear()
                return
            self.gyro_cal_samples.append(list(raw))
            # Require a quiet gyro window even if smooth horizontal turning keeps
            # the accelerometer-delta MOTION_CLASS at STABLE.
            spread = max(
                max(sample[axis] for sample in self.gyro_cal_samples)
                - min(sample[axis] for sample in self.gyro_cal_samples)
                for axis in range(3)
            )
            if spread > GYRO_CAL_MAX_SPREAD_RAW:
                self.gyro_cal_samples.clear()
                return
            if len(self.gyro_cal_samples) >= GYRO_CAL_SAMPLES:
                self._finish_gyro_calibration(up_ms)
            return

        now_host = time.monotonic()
        if up_ms is not None:
            if self.last_gyro_up_ms is None:
                dt_s = 0.0
            else:
                dt_s = (up_ms - self.last_gyro_up_ms) / 1000.0
                if dt_s <= 0.0 or dt_s > GYRO_MAX_STEP_S:
                    dt_s = 0.0
            self.last_gyro_up_ms = up_ms
            self.last_gyro_host_s = now_host
        else:
            if self.last_gyro_host_s is None:
                dt_s = 0.0
            else:
                dt_s = now_host - self.last_gyro_host_s
                if dt_s <= 0.0 or dt_s > GYRO_MAX_STEP_S:
                    dt_s = 0.0
            self.last_gyro_host_s = now_host

        bias = self.gyro_bias_raw or [0.0, 0.0, 0.0]
        omega_dps = [(raw[i] - bias[i]) / GYRO_LSB_PER_DPS for i in range(3)]
        if dt_s > 0.0:
            self.quat = _quat_integrate(self.quat, omega_dps, dt_s)

        if self.is_static_reference():
            tilt = self.accel_tilt()
            if tilt is not None:
                _, _, yaw = _quat_to_euler(self.quat)
                self.quat = _quat_from_euler(tilt[0], tilt[1], yaw)
                self.attitude_source = "ACCEL_STATIC_TILT_GYRO_RELATIVE_YAW"
        else:
            self.attitude_source = "GYRO_PROPAGATED"

    def orientation(self) -> dict[str, Any]:
        """Fuse gravity tilt with relative gyro yaw.

        roll  = atan2(y, z)                      [gravity static gate]
        pitch = atan2(-x, sqrt(y*y + z*z))        [gravity static gate]
        yaw   = quaternion yaw zeroed at calibration [gyro; relative, drifting]

        Inputs are mg for gravity and raw gyro ticks for integration. Angles are
        uncalibrated and the fitted WHO_AM_I=0x74 module's gyro scale (131 LSB per
        deg/s) is an MPU-6050 register-map assumption, not a measured identity.
        """
        gravity = self.accel_magnitude()
        tilt = self.accel_tilt()
        static_valid = self.is_static_reference()

        gyro_ready = self.gyro_cal_ready and self.gyro_ok
        if self.gyro_cal_ready:
            q_roll, q_pitch, q_yaw = _quat_to_euler(self.quat)
        else:
            q_roll = q_pitch = q_yaw = 0.0

        if gyro_ready:
            if static_valid and tilt is not None:
                roll, pitch = tilt
                source = "ACCEL_STATIC_TILT_GYRO_RELATIVE_YAW"
            else:
                roll, pitch = q_roll, q_pitch
                source = "GYRO_PROPAGATED"
            yaw: float | None = math.degrees(q_yaw)
            yaw_valid = True
        else:
            if tilt is not None:
                roll, pitch = tilt
            else:
                roll = pitch = None
            yaw = None
            yaw_valid = False
            source = "ACCEL_ONLY" if static_valid else "UNAVAILABLE"

        if self.gyro_cal_ready and not self.gyro_ok:
            gyro_status = "READ_FAILED"
            reason = "Gyro sample failed; relative yaw is held unavailable."
        elif gyro_ready and static_valid:
            gyro_status = "READY_RELATIVE_YAW"
            reason = ("Static tilt is gravity-referenced; yaw is gyro-relative to "
                      "the calibration zero (not compass heading).")
        elif gyro_ready:
            gyro_status = "READY_RELATIVE_YAW"
            if gravity is not None and not (STATIC_MIN_MG <= gravity <= STATIC_MAX_MG):
                reason = ("Outside 1 g band: attitude is gyro-propagated; relative yaw "
                          "is not compass heading.")
            else:
                reason = ("Motion detected: attitude is gyro-propagated; relative yaw "
                          "is not gravity-verified and not compass heading.")
        elif self.gyro_ok:
            gyro_status = "CALIBRATING"
            reason = (f"Hold box still and level: zeroing gyro "
                      f"{len(self.gyro_cal_samples)}/{GYRO_CAL_SAMPLES}.")
        else:
            gyro_status = "NO_DATA"
            reason = ("No gyro samples yet; static tilt may work but relative yaw "
                      "is unavailable until calibration.")
            if static_valid:
                reason = ("Static tilt valid; gyro yaw unavailable until calibration.")

        return {
            "roll_deg": math.degrees(roll) if roll is not None else None,
            "pitch_deg": math.degrees(pitch) if pitch is not None else None,
            "yaw": yaw,
            "gravity_mg": gravity,
            "valid": static_valid,
            "tilt_valid": static_valid,
            "attitude_valid": gyro_ready,
            "yaw_valid": yaw_valid,
            "yaw_reference": "RELATIVE_TO_GYRO_CALIBRATION_NOT_COMPASS",
            "gyro_status": gyro_status,
            "gyro_cal_samples": (self.gyro_cal_count if self.gyro_cal_ready
                                 else len(self.gyro_cal_samples)),
            "gyro_cal_needed": GYRO_CAL_SAMPLES,
            "gyro_bias_raw": self.gyro_bias_raw,
            "attitude_source": source,
            "reason": reason,
        }

    def switch_state(self) -> str:
        mask = self.switch_mask
        if mask == "1111":
            return "FULL"
        if mask == "0000":
            return "NONE"
        if mask in ("0001", "0010", "0100", "1000"):
            return "ONE_CORNER"
        return "PARTIAL_FAULT"

    def accel_mag_mg(self) -> float | None:
        x, y, z = self.accel_mg
        if x == 0 and y == 0 and z == 0:
            return None
        return math.sqrt(x * x + y * y + z * z)

    def transport_status(self) -> str:
        """Coarse custody-physical status derived from state + lid + motion.

        Math: lid_closed from the reed telemetry; motion from the firmware
        accelerometer-delta classifier (STABLE < 120 mg delta <= HANDLED
        < 500 mg delta <= IMPACT_POSSIBLE). A sealed box whose delta classifier
        is not STABLE is being carried: IN_TRANSPORT. IMPACT_POSSIBLE is kept
        distinct because it may warrant inspection on arrival.
        """
        lid_closed = (self.lid_num == 1) or self.reed == "CLOSED"
        sealed = {"SEALED", "AUTHORIZED_SEALED"}
        if self.stage == "RECOVERY_HOLD":
            return "HOLD"
        if self.stage == "AUTHORIZED_OPEN":
            return "OPEN_AUTHORIZED"
        if self.stage in sealed and lid_closed:
            if self.motion == "IMPACT_POSSIBLE":
                return "TRANSPORT_IMPACT"
            if self.motion in ("HANDLED", "UNKNOWN"):
                return "IN_TRANSPORT" if self.motion == "HANDLED" else "SEALED_AT_REST"
            return "SEALED_AT_REST"
        if self.stage in ("SENDER_AUTH", "RECEIVER_AUTH", "CLOSED_PENDING_CONFIRM"):
            return lid_closed and "IN_USE" or "OPEN_IN_USE"
        return "IDLE"

    def as_json(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "port": self.port,
            "stage": self.stage,
            "custodian": self.custodian,
            "hold_reason": self.hold_reason,
            "auth_fails": self.auth_fails,
            "lockout_s": self.lockout_s,
            "window_s": self.window_s,
            "lid_num": self.lid_num,
            "evidence_num": self.evidence_num,
            "seq": self.seq,
            "transport": self.transport_status(),
            "accel_mag_mg": self.accel_mag_mg(),
            "last_line": self.last_line,
            "last_update": self.last_update,
            "age_seconds": (time.time() - self.last_update) if self.last_update else None,
            "age_accel_seconds": (time.time() - self.last_accel_update) if self.last_accel_update else None,
            "mpu_ok": self.mpu_ok,
            "mpu_identity": self.mpu_identity,
            "accel_mg": self.accel_mg,
            "gyro_raw": self.gyro_raw,
            "gyro_ok": self.gyro_ok,
            "delta_mg": self.delta_mg,
            "motion": self.motion,
            "rtc_ok": self.rtc_ok,
            "rtc_time": self.rtc_time,
            "rtc_valid": self.rtc_valid,
            "light": self.light,
            "ldr_mv": self.ldr_mv,
            "ldr_span": self.ldr_span,
            "reed": self.reed,
            "chain": self.chain,
            "switch_mask": self.switch_mask,
            "switch_state": self.switch_state(),
            "sw1": self.sw1,
            "sw2": self.sw2,
            "sw3": self.sw3,
            "sw4": self.sw4,
            "key": self.key,
            "leds": self.leds,
            "sd": self.sd,
            "orientation": self.orientation(),
            "log": list(self.log)[-40:],
        }


class Dashboard:
    # Commands the browser portal may send to the ESP32. Everything else is
    # rejected so the web UI can never flash, reset or brick the device.
    ALLOWED_COMMANDS = (
        "STATUS", "PINS", "MPU", "HEALTH", "I2CSCAN", "ANCHORJSON",
        "LDR DARK", "LDR LIGHT", "LDR APPLY", "LDR STATUS",
        "KPTEST", "KPTEST2", "KPTEST3", "KPTEST4", "KPTEST5",
        "KEY",
    )
    CMD_QUIET_MS = 1200   # response is done after this much serial silence
    CMD_TOTAL_MS = 8000   # hard cap (EXPORT can stream a long file)
    CMD_MAX_LINES = 400
    # Periodic telemetry the firmware streams every 500 ms. These lines are
    # filtered out of command replies so the answer stays readable; the live
    # cards still update because every captured line is parsed.
    TELEMETRY_PREFIXES = (
        "STAGE=", "REED=", "CHAIN=", "MOTION_CLASS=",
        "SWITCH_MASK=", "LEDS ", "RTC_STATUS=", "CUSTODY_RTC_TIME=",
        "MPU_ACCEL_MG=", "MPU_GYRO_RAW=", "MPU_GYRO_STATUS=",
    )
    # Only the exact telemetry shape is filtered; LDR command replies
    # (LDR_MV=... DARK=... etc.) share the prefix and must stay visible.
    TELEMETRY_LDR_RE = re.compile(r"^LDR_MV=\d+ SPAN=\d+ LIGHT=\S+$")

    def __init__(self, port: str, demo: bool = False):
        self.state = SensorState(port=port)
        self.lock = threading.Lock()
        self.demo = demo
        self._cmd_lock = threading.Lock()
        self._pending_cmd: str | None = None
        self._cmd_result: dict[str, Any] | None = None
        self._cmd_seq = 0

    # ---------------- command portal ----------------
    def submit_command(self, command: str) -> dict[str, Any]:
        command = command.strip()
        if not command:
            return {"ok": False, "error": "empty command"}
        if not any(command == allowed or command.startswith(allowed + " ")
                   for allowed in self.ALLOWED_COMMANDS):
            return {"ok": False, "error": f"command not allowed: {command}"}
        with self._cmd_lock:
            self._cmd_seq += 1
            self._pending_cmd = command
            self._cmd_result = {"id": self._cmd_seq, "command": command,
                                "lines": [], "done": False}
            result_id = self._cmd_seq
            if self.demo:
                # No serial link in demo mode: answer with synthetic state so the
                # portal UI and tests exercise the full round trip.
                self._cmd_result["lines"] = self._demo_command_reply(command)
                self._cmd_result["done"] = True
        return {"ok": True, "id": result_id, "command": command}

    def _demo_command_reply(self, command: str) -> list[str]:
        s = self.state
        body: list[str] = []
        if command == "STATUS":
            body.append(f"STATE={s.stage} HOLD=NONE CUSTODIAN=A SEQ=7 LID=1 "
                        f"EVIDENCE=1 MASK={s.switch_mask} LIGHT={s.light} "
                        f"LDR_CAL=1 LOG=OK")
        elif command == "PINS":
            body.append("PINS REED_RAW=0 LID=1 LDR_MV=33 LDR_CAL=1 LDR_DIR=1 "
                        "EVIDENCE_MASK=0x0F SW1=1 SW2=1 SW3=1 SW4=1 "
                        "MPU_OK=1 MPU_MG=-230,-17,898 MPU_DELTA_MG=4 RTC_OK=1 LOG=OK")
        elif command == "HEALTH":
            body.append("HEALTH REED=1 LDR_MV=33 LDR_CAL=1 RTC=1 MPU=1 SD=1 "
                        "KEYPAD=1 EVIDENCE_MASK=0x0F LOG=OK")
        elif command.startswith("LDR"):
            body.append(f"LDR_APPLY=PASS DARK=33 LIGHT=1519 SPAN=1486 "
                        f"ON=1131 OFF=829 DIR=1")
        elif command == "I2CSCAN":
            body.extend(["I2C_DEVICE=0x68", "I2C_DEVICE=0x69", "I2C_SCAN_END COUNT=2"])
        elif command == "ANCHORJSON":
            body.append('{"seq":7,"entry_hash":"' + "ab" * 32 + '"}')
        elif command.startswith("KPTEST"):
            body.append("  Row 0 (GPIO14):  C0(GPIO2)=1  C1(GPIO18)=1  "
                        "C2(GPIO21)=1  C3(GPIO7)=1")
        elif command.startswith("KEY "):
            body.append(f"KEY_INJECT={command[4:]}")
            body.append(f"[demo] {command} answered without hardware")
        body.append(f"[demo] {command} answered without hardware")
        return body

    def poll_command(self, result_id: int) -> dict[str, Any] | None:
        with self._cmd_lock:
            if self._cmd_result and self._cmd_result["id"] == result_id:
                return copy.deepcopy(self._cmd_result)
        return None

    def _run_command(self, link, command: str) -> None:
        """Executed on the serial thread: write the command, collect the reply."""
        try:
            link.reset_input_buffer()
            link.write((command + "\n").encode("ascii"))
            link.flush()
        except (serial.SerialException, OSError) as exc:
            with self._cmd_lock:
                if self._cmd_result:
                    self._cmd_result["lines"].append(f"[error] {exc}")
                    self._cmd_result["done"] = True
            return
        start = time.monotonic()
        last_rx = time.monotonic()
        with self._cmd_lock:
            result = self._cmd_result
        while time.monotonic() - start < self.CMD_TOTAL_MS / 1000.0:
            try:
                raw = link.readline()
            except (serial.SerialException, OSError) as exc:
                if result:
                    result["lines"].append(f"[error] {exc}")
                break
            if raw:
                text = raw.decode("utf-8", errors="replace").strip()
                if text:
                    last_rx = time.monotonic()
                    is_telemetry = (text.startswith(self.TELEMETRY_PREFIXES)
                                    or bool(self.TELEMETRY_LDR_RE.match(text)))
                    if result and not is_telemetry and len(result["lines"]) < self.CMD_MAX_LINES:
                        result["lines"].append(text)
                    self.parse_line(text)
                    if text.startswith(">") or text.endswith("stopped."):
                        break
            elif time.monotonic() - last_rx > self.CMD_QUIET_MS / 1000.0:
                break
            time.sleep(0.005)
        with self._cmd_lock:
            if self._cmd_result:
                self._cmd_result["done"] = True

    # ---------------- core loop helpers ----------------
    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return copy.deepcopy(self.state.as_json())

    def update(self, mutate) -> None:
        with self.lock:
            mutate(self.state)

    def calibrate_gyro(self) -> None:
        with self.lock:
            self.state.calibrate_gyro()

    def parse_line(self, line: str) -> None:
        line = line.strip()
        if not line:
            return

        def mutate(s: SensorState) -> None:
            s.note(line)
            if line.startswith("STAGE="):
                body = line.split("=", 1)[1]
                s.stage = body.split()[0]
                for key, attr in (("FAILS", "auth_fails"), ("LOCKOUT_S", "lockout_s"),
                                  ("WINDOW_S", "window_s"), ("LID", "lid_num"),
                                  ("EVIDENCE", "evidence_num"), ("SEQ", "seq")):
                    m = re.search(rf"\b{key}=(\d+)", body)
                    if m:
                        setattr(s, attr, int(m.group(1)))
                m = re.search(r"\bCUSTODIAN=(\S)", body)
                if m:
                    s.custodian = m.group(1)
                m = re.search(r"\bHOLD=(\S+)", body)
                if m:
                    s.hold_reason = m.group(1)
            elif line.startswith("STAGE"):
                s.stage = line.split()[0]
            if line.startswith("MPU_BUS_FOUND="):
                s.mpu_ok = True
            if line.startswith("MPU_STATUS="):
                s.mpu_identity = line.split("=", 1)[1]
            if line.startswith("RTC_STATUS="):
                status = line.split("=", 1)[1]
                if "NO_ACK" in status or "READ_FAILED" in status:
                    s.rtc_ok = False
                elif "ACK_AT" in status or "TICKING" in status:
                    s.rtc_ok = True
            if line.startswith("REED="):
                s.reed = line.split("=", 1)[1].split()[0]
            if line.startswith("CHAIN="):
                s.chain = line.split("=", 1)[1].split()[0]
                m = re.search(r"\bSD=(\S+)", line)
                if m:
                    s.sd = m.group(1)
            if line.startswith("MOTION_CLASS="):
                m = re.search(r"MOTION_CLASS=(\S+)(?:\s+DELTA_MG=(\d+))?", line)
                if m:
                    s.motion = m.group(1)
                    if m.group(2):
                        s.delta_mg = int(m.group(2))
            if line.startswith("MPU_ADDR=") and "WHO_AM_I=" in line:
                m = re.search(r"WHO_AM_I=(0x[0-9A-Fa-f]+)", line)
                if m:
                    s.mpu_identity = m.group(1)
            # MPU_FIRST_MG is only the boot reference for delta calculations;
            # it must never be used as a live orientation sample.
            if line.startswith("ACCEL_MG=") or line.startswith("MPU_ACCEL_MG="):
                m = re.search(r"(?:MPU_)?ACCEL_MG=(-?\d+),(-?\d+),(-?\d+)", line)
                if m:
                    s.accel_mg = [int(m.group(1)), int(m.group(2)), int(m.group(3))]
                    up = re.search(r"\bUP_MS=(\d+)", line)
                    s.accel_up_ms = int(up.group(1)) if up else None
                    s.last_accel_update = time.time()
            if line.startswith("MPU_GYRO_RAW="):
                m = re.search(r"MPU_GYRO_RAW=(-?\d+),(-?\d+),(-?\d+)", line)
                if m:
                    raw = [int(m.group(1)), int(m.group(2)), int(m.group(3))]
                    up = re.search(r"\bUP_MS=(\d+)", line)
                    s._update_gyro(raw, int(up.group(1)) if up else None)
            elif line.startswith("MPU_GYRO_STATUS=") and "READ_FAILED" in line:
                s.gyro_ok = False
                if s.gyro_cal_ready:
                    s.attitude_source = "GYRO_READ_FAILED"
            if line.startswith("LDR_MV="):
                m = re.search(r"LDR_MV=(\d+).*?SPAN=(\d+)(?:\s+LIGHT=(\S+))?", line)
                if m:
                    s.ldr_mv = int(m.group(1))
                    s.ldr_span = int(m.group(2))
                    if m.group(3):
                        s.light = m.group(3)
            if line.startswith("SWITCH_MASK=") or line.startswith("SWITCH_INITIAL_MASK="):
                m = re.search(
                    r"MASK=(\d{4})(?:\s+SW1=(\d))?(?:\s+SW2=(\d))?(?:\s+SW3=(\d))?(?:\s+SW4=(\d))?",
                    line)
                if m:
                    mask = m.group(1)
                    s.switch_mask = mask
                    explicit = m.groups()[1:]
                    if any(value is not None for value in explicit):
                        for name, value in zip(("sw1", "sw2", "sw3", "sw4"), explicit):
                            if value is not None:
                                setattr(s, name, value == "1")
                    else:
                        # four-corner mask string prints bit3..bit0 = SW4..SW1
                        s.sw1 = mask[3] == "1"
                        s.sw2 = mask[2] == "1"
                        s.sw3 = mask[1] == "1"
                        s.sw4 = mask[0] == "1"
            if line.startswith("KEY_DOWN="):
                s.key = line.split("=", 1)[1]
            if line.startswith("KEY_UP"):
                s.key = "-"
            if line.startswith("SD_STATUS="):
                s.sd = line.split("=", 1)[1]
            if line.startswith("LEDS "):
                m = re.search(r"GREEN=(\d)\s+RED=(\d)", line)
                if m:
                    s.leds = f"green={m.group(1)},red={m.group(2)}"
            if line.startswith("CUSTODY_RTC_TIME="):
                body = line.split("=", 1)[1]
                parts = body.split()
                if len(parts) >= 2:
                    s.rtc_time = parts[0] + " " + parts[1]
                for key, field_name in (("VALID", "rtc_valid"), ("MOTION", "motion"),
                                        ("LIGHT", "light"), ("REED", "reed"),
                                        ("CHAIN", "chain"), ("MASK", "switch_mask")):
                    m = re.search(rf"\b{key}=(\S+)", body)
                    if m:
                        value = m.group(1)
                        if field_name == "rtc_valid":
                            setattr(s, field_name, value == "1")
                        else:
                            setattr(s, field_name, value)
                m = re.search(r"\bDELTA_MG=(\d+)", body)
                if m:
                    s.delta_mg = int(m.group(1))
                explicit_switch_bits = False
                for name in ("sw1", "sw2", "sw3", "sw4"):
                    m = re.search(rf"\b{name.upper()}=(\d)", body)
                    if m:
                        setattr(s, name, m.group(1) == "1")
                        explicit_switch_bits = True
                if not explicit_switch_bits and re.fullmatch(r"[01]{4}", s.switch_mask):
                    s.sw1 = s.switch_mask[3] == "1"
                    s.sw2 = s.switch_mask[2] == "1"
                    s.sw3 = s.switch_mask[1] == "1"
                    s.sw4 = s.switch_mask[0] == "1"

        self.update(mutate)

    def serial_loop(self, port: str, baud: int = 115200) -> None:
        while True:
            try:
                with serial.Serial(port, baud, timeout=1.0,
                                   dsrdtr=False, rtscts=False) as link:
                    link.dtr = False
                    link.rts = False
                    self.update(lambda s: setattr(s, "connected", True))
                    while True:
                        # One command at a time, executed on this thread so the
                        # reply is captured instead of racing the reader loop.
                        with self._cmd_lock:
                            pending, self._pending_cmd = self._pending_cmd, None
                        if pending:
                            self._run_command(link, pending)
                        text = link.readline().decode("utf-8", errors="replace").strip()
                        if text:
                            self.parse_line(text)
            except (serial.SerialException, OSError):
                self.update(lambda s: setattr(s, "connected", False))
                time.sleep(2.0)

    def demo_loop(self) -> None:
        t0 = time.monotonic()
        # Synthetic static bias; the host calibration should remove it and set yaw=0.
        bias = [-433, 120, 155]
        while True:
            elapsed = time.monotonic() - t0
            up_ms = int(elapsed * 1000.0)
            roll = math.radians(25.0 * math.sin(elapsed * 0.35))
            pitch = math.radians(35.0 * math.cos(elapsed * 0.35))
            x = round(-1000 * math.sin(pitch))
            y = round(1000 * math.cos(pitch) * math.sin(roll))
            z = round(1000 * math.cos(pitch) * math.cos(roll))
            self.update(lambda s: setattr(s, "connected", True))
            self.update(lambda s: setattr(s, "motion", "STABLE"))
            self.update(lambda s: setattr(s, "mpu_ok", True))
            self.update(lambda s: setattr(s, "rtc_ok", True))
            self.update(lambda s: setattr(s, "rtc_valid", True))
            self.update(lambda s: setattr(s, "reed", "CLOSED"))
            self.update(lambda s: setattr(s, "light", "DARK"))
            # Synthetic custody telemetry so the portal UI/ tests exercise every
            # card without hardware (mirrors the firmware emitTelemetry block).
            self.parse_line("STAGE=SEALED HOLD=NONE CUSTODIAN=A SEQ=7 "
                            "FAILS=0 LOCKOUT_S=0 WINDOW_S=0 LID=1 EVIDENCE=1")
            self.parse_line("REED=CLOSED LID=1")
            self.parse_line("CHAIN=OK SD=OK")
            self.parse_line("SWITCH_MASK=1111 SW1=1 SW2=1 SW3=1 SW4=1")
            self.parse_line("SD_STATUS=OK")
            self.parse_line("LEDS GREEN=1 RED=0")
            self.parse_line("RTC_STATUS=TICKING VALID=1")
            self.parse_line("LDR_MV=33 SPAN=1486 LIGHT=OK")
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            self.parse_line(f"CUSTODY_RTC_TIME={stamp} VALID=1 MOTION=STABLE "
                            f"LIGHT=OK REED=CLOSED CHAIN=OK MASK=1111 DELTA_MG=3")
            self.parse_line(f"MPU_ACCEL_MG={x},{y},{z} UP_MS={up_ms}")
            if self.state.gyro_cal_ready:
                # After zeroing, command +12 deg/s about body Z (demo only).
                gx, gy = bias[0], bias[1]
                gz = round(bias[2] + 12.0 * GYRO_LSB_PER_DPS)
            else:
                gx, gy, gz = bias
            self.parse_line(f"MPU_GYRO_RAW={gx},{gy},{gz} UP_MS={up_ms}")
            time.sleep(0.1)


class Handler(BaseHTTPRequestHandler):
    dashboard: Dashboard

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/api/state":
            self.send_json(self.dashboard.snapshot())
        elif self.path == "/api/log":
            self.send_json({"log": self.dashboard.snapshot()["log"]})
        elif self.path.startswith("/api/command/result"):
            query = self.path.split("?", 1)[1] if "?" in self.path else ""
            params = dict(part.split("=", 1) for part in query.split("&") if "=" in part)
            try:
                result_id = int(params.get("id", "0"))
            except ValueError:
                result_id = 0
            result = self.dashboard.poll_command(result_id)
            if result is None:
                self.send_json({"ok": False, "error": "unknown command id"})
            else:
                self.send_json({"ok": True, **result})
        elif self.path in ("/", "/index.html"):
            self.send_file(STATIC / "index.html", "text/html; charset=utf-8")
        elif self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404)

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/api/calibrate":
            self.dashboard.calibrate_gyro()
            self.send_json(self.dashboard.snapshot())
        elif self.path == "/api/command":
            length = int(self.headers.get("Content-Length", "0") or 0)
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            except json.JSONDecodeError:
                body = {}
            outcome = self.dashboard.submit_command(str(body.get("command", "")))
            self.send_json(outcome)
        else:
            self.send_error(404)

    def send_json(self, value: Any) -> None:
        payload = json.dumps(value).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def send_file(self, path: Path, content_type: str) -> None:
        if not path.is_file() or path.parent != STATIC:
            self.send_error(404)
            return
        payload = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args: Any) -> None:
        return  # serial diagnostics are the useful logs; do not pollute them


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default="COM6")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--http", type=int, default=8765)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    dashboard = Dashboard(args.port, demo=args.demo)
    Handler.dashboard = dashboard
    if args.demo:
        worker = threading.Thread(target=dashboard.demo_loop, daemon=True)
    else:
        worker = threading.Thread(target=dashboard.serial_loop,
                                  args=(args.port, args.baud), daemon=True)
    worker.start()

    server = ThreadingHTTPServer(("127.0.0.1", args.http), Handler)
    print(f"Dashboard: http://127.0.0.1:{args.http}")
    print(f"Source: {'DEMO (synthetic tilt)' if args.demo else args.port + ' serial stream'}")
    print("Orientation: static gravity tilt plus gyro-relative yaw (not compass heading).")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
