"""DFIS 26MSDFR022 live diagnostic dashboard.

Python runs on the HOST computer, not on the ESP32. The ESP32 streams cumulative
stage diagnostics over its CH343 USB-UART link. This process reads the stream,
fuses the fields into one state, and serves the browser UI from static/index.html.

Usage:
    python interface/dashboard.py --port COM6
    python interface/dashboard.py --demo --http 8765

Dependencies: Python 3.10+ and pyserial (already used by serial_diag.py).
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


@dataclass
class SensorState:
    connected: bool = False
    port: str = "COM6"
    stage: str = "NO_DATA"
    last_line: str = ""
    last_update: float = 0.0
    last_accel_update: float = 0.0
    mpu_ok: bool | None = None
    mpu_identity: str = "UNKNOWN"
    accel_mg: list[int] = field(default_factory=lambda: [0, 0, 0])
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
    log: deque[str] = field(default_factory=lambda: deque(maxlen=120), repr=False)

    def note(self, line: str) -> None:
        self.last_line = line
        self.last_update = time.time()
        self.log.append(line)

    def orientation(self) -> dict[str, Any]:
        """Accelerometer-only tilt. No absolute yaw/heading is available.

        roll  = atan2(y, z)
        pitch = atan2(-x, sqrt(y*y + z*z))
        Inputs are the measured mg values, so the equations are unitless.
        During acceleration the vector includes dynamic acceleration, not just g.
        """
        x, y, z = self.accel_mg
        if x == 0 and y == 0 and z == 0:
            return {"roll_deg": None, "pitch_deg": None, "yaw": None,
                    "gravity_mg": None, "valid": False,
                    "reason": "No acceleration sample"}
        roll = math.degrees(math.atan2(y, z))
        pitch = math.degrees(math.atan2(-x, math.sqrt(y * y + z * z)))
        gravity = math.sqrt(x * x + y * y + z * z)
        # Static tilt is meaningful only when the specific-force vector is
        # gravity-dominated. 800–1250 mg is a deliberately wide diagnostic
        # band because this 0x74 clone is uncalibrated; it is not a spec limit.
        in_band = 800.0 <= gravity <= 1250.0
        valid = in_band and self.motion == "STABLE"
        if not in_band:
            reason = "Outside 1 g band; box is accelerating"
        elif self.motion != "STABLE":
            reason = "Motion detected; tilt is not gravity-referenced"
        else:
            reason = "Uncalibrated static tilt; yaw unavailable"
        return {"roll_deg": roll, "pitch_deg": pitch, "yaw": None,
                "gravity_mg": gravity, "valid": valid, "reason": reason}

    def switch_state(self) -> str:
        mask = self.switch_mask
        if mask == "1111":
            return "FULL"
        if mask == "0000":
            return "NONE"
        if mask in ("0001", "0010", "0100", "1000"):
            return "ONE_CORNER"
        return "PARTIAL_FAULT"

    def as_json(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "port": self.port,
            "stage": self.stage,
            "last_line": self.last_line,
            "last_update": self.last_update,
            "age_seconds": (time.time() - self.last_update) if self.last_update else None,
            "age_accel_seconds": (time.time() - self.last_accel_update) if self.last_accel_update else None,
            "mpu_ok": self.mpu_ok,
            "mpu_identity": self.mpu_identity,
            "accel_mg": self.accel_mg,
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
    def __init__(self, port: str):
        self.state = SensorState(port=port)
        self.lock = threading.Lock()

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return copy.deepcopy(self.state.as_json())

    def update(self, mutate) -> None:
        with self.lock:
            mutate(self.state)

    def parse_line(self, line: str) -> None:
        line = line.strip()
        if not line:
            return

        def mutate(s: SensorState) -> None:
            s.note(line)
            if line.startswith("STAGE"):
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
            for prefix in ("ACCEL_MG=", "MPU_ACCEL_MG="):
                if line.startswith(prefix):
                    values = line.split("=", 1)[1].split(",")
                    if len(values) == 3:
                        s.accel_mg = [int(float(v)) for v in values]
                        s.last_accel_update = time.time()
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
                        text = link.readline().decode("utf-8", errors="replace").strip()
                        if text:
                            self.parse_line(text)
            except (serial.SerialException, OSError):
                self.update(lambda s: setattr(s, "connected", False))
                time.sleep(2.0)

    def demo_loop(self) -> None:
        t0 = time.time()
        while True:
            elapsed = time.time() - t0
            roll = math.radians(25.0 * math.sin(elapsed * 0.35))
            pitch = math.radians(35.0 * math.cos(elapsed * 0.35))
            x = round(-1000 * math.sin(pitch))
            y = round(1000 * math.cos(pitch) * math.sin(roll))
            z = round(1000 * math.cos(pitch) * math.cos(roll))
            line = (f"MPU_ACCEL_MG={x},{y},{z}")
            self.update(lambda s: setattr(s, "connected", True))
            self.parse_line(line)
            self.update(lambda s: setattr(s, "motion", "STABLE"))
            self.update(lambda s: setattr(s, "mpu_ok", True))
            self.update(lambda s: setattr(s, "rtc_ok", True))
            self.update(lambda s: setattr(s, "rtc_valid", True))
            self.update(lambda s: setattr(s, "reed", "CLOSED"))
            self.update(lambda s: setattr(s, "light", "DARK"))
            time.sleep(0.1)


class Handler(BaseHTTPRequestHandler):
    dashboard: Dashboard

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/api/state":
            self.send_json(self.dashboard.snapshot())
        elif self.path == "/api/log":
            self.send_json({"log": self.dashboard.snapshot()["log"]})
        elif self.path in ("/", "/index.html"):
            self.send_file(STATIC / "index.html", "text/html; charset=utf-8")
        elif self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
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

    dashboard = Dashboard(args.port)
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
    print("Orientation is accelerometer-only roll/pitch; yaw is unavailable.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
