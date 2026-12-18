"""Watch a diagnostic serial stream without high-rate scroll flooding.

Usage:
    python diagnostics/serial_watch.py --port COM6
    python diagnostics/serial_watch.py --file diagnostics/stage5a_switch_capture.log

Default behavior hides repeated LDR_MV / MPU_ACCEL_MG / MPU_GYRO_RAW noise,
prints real events immediately, and prints a compact summary every 2 seconds.
The hardware keeps its normal 20 Hz sensing; only the console display is decimated.
"""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

try:
    import serial
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Install pyserial: python -m pip install pyserial") from exc

EVENT_PREFIXES = (
    "STAGE", "MPU_BUS", "RTC_BUS", "MPU_STATUS", "RTC_STATUS", "MPU_ADDR",
    "MPU_GYRO_CONFIG", "MPU_GYRO_STATUS",
    "SWITCH", "REED", "CHAIN", "KEY_", "MOTION_CLASS", "SD_STATUS",
    "LDR_STATUS", "LEDS", "EVIDENCE", "ALIVE", "FAULT", "FAIL", "PASS",
    "ERROR", "WARNING", "COMMAND", "TEST", "STATUS",
)
NOISE_PREFIXES = ("LDR_MV=", "MPU_ACCEL_MG=", "MPU_FIRST_MG=", "MPU_GYRO_RAW=")


class State:
    def __init__(self) -> None:
        self.ldr_mv: str = "-"
        self.ldr_light: str = "-"
        self.motion: str = "-"
        self.accel: str = "-"
        self.gyro: str = "-"
        self.rtc: str = "-"
        self.reed: str = "-"
        self.mask: str = "-"
        self.printed_switch_mask: str = "-"
        self.last_event: str = ""

    def update(self, line: str) -> None:
        m = re.search(r"LDR_MV=(\d+).*?LIGHT=(\S+)", line)
        if m:
            self.ldr_mv, self.ldr_light = m.group(1), m.group(2)
        m = re.search(r"MOTION_CLASS=(\S+)", line)
        if m:
            self.motion = m.group(1)
        m = re.search(r"MPU_ACCEL_MG=(-?\d+),(-?\d+),(-?\d+)", line)
        if m:
            self.accel = ",".join(m.groups())
        m = re.search(r"MPU_GYRO_RAW=(-?\d+),(-?\d+),(-?\d+)", line)
        if m:
            self.gyro = ",".join(m.groups())
        m = re.search(r"CUSTODY_RTC_TIME=([0-9\-]+ [0-9:]+)", line)
        if m:
            self.rtc = m.group(1)
        m = re.search(r"\bREED=(\S+)", line)
        if m:
            self.reed = m.group(1)
        m = re.search(r"SWITCH_MASK=(\d{4})", line)
        if m:
            self.mask = m.group(1)

    def summary_line(self) -> str:
        return ("SUMMARY  LDR={} mV ({})  MPU={} mg  GYRO={} raw  MOTION={}  "
                "REED={}  MASK={}  RTC={}").format(
            self.ldr_mv, self.ldr_light, self.accel, self.gyro, self.motion,
            self.reed, self.mask, self.rtc)


def should_print(line: str, raw: bool) -> bool:
    if raw:
        return True
    if line.startswith(NOISE_PREFIXES):
        return False
    return line.startswith(EVENT_PREFIXES)


def summarize(state: State, tag: str) -> None:
    print(state.summary_line() + f"  {tag}", flush=True)


def process(lines, state: State, args, live: bool) -> None:
    last = time.monotonic() if live else float("-inf")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        state.update(line)
        # Repeated SWITCH_EVENT lines for the same mask are display noise: print
        # the mask transition once, then suppress duplicate confirmation chatter.
        if line.startswith("SWITCH_EVENT") and state.printed_switch_mask == state.mask:
            continue
        if line.startswith("SWITCH_MASK"):
            state.printed_switch_mask = state.mask
        elif line.startswith("SWITCH_EVENT"):
            state.printed_switch_mask = state.mask
        if should_print(line, args.raw):
            print(line, flush=True)
        if live and time.monotonic() - last >= args.interval:
            summarize(state, f"interval={args.interval:.2f}s")
            last = time.monotonic()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default="COM6")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--raw", action="store_true", help="print every serial line")
    parser.add_argument("--file", help="replay a saved text capture and exit")
    args = parser.parse_args()
    state = State()

    if args.file:
        path = Path(args.file)
        if not path.is_file():
            raise SystemExit(f"Missing file: {path}")
        with path.open(encoding="utf-8", errors="replace") as handle:
            process(handle, state, args, live=False)
        summarize(state, "capture-end")
        return

    print(f"WATCH {args.port} filtered={0 if args.raw else 1} interval={args.interval:.2f}s", flush=True)
    print("Print-on-event only; LDR/MPU samples are summarized. Press Ctrl+C to stop.", flush=True)
    try:
        with serial.Serial(args.port, args.baud, timeout=1.0,
                           dsrdtr=False, rtscts=False) as link:
            link.dtr = False
            link.rts = False
            while True:
                text = link.readline().decode("utf-8", errors="replace").strip()
                if text:
                    process([text], state, args, live=True)
    except KeyboardInterrupt:
        summarize(state, "stopped")
    except (serial.SerialException, OSError) as exc:
        raise SystemExit(f"Cannot read {args.port}: {exc}")


if __name__ == "__main__":
    main()