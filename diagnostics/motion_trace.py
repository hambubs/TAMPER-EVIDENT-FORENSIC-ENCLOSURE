"""Point-by-point accelerometer trace logger.

Usage:
    python diagnostics/motion_trace.py --port COM6
    python diagnostics/motion_trace.py --file trace.log --out trace.csv
    python diagnostics/motion_trace.py --port COM6 --offset -333,42,870 --out trace.csv

Supported claim: raw, ordered per-sample acceleration values at the diagnostic poll rate.
Not supported and never estimated here: position, path, heading/yaw, distance, velocity,
direction of travel. Those need a proven gyro/magnetometer/external reference plus calibration.
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import sys
import time
from pathlib import Path
from typing import Any, Iterable

try:
    import serial
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Install pyserial: python -m pip install pyserial") from exc

# Standard gravity, SI exact: 9.80665 m/s^2. This only converts mg to m/s^2; it
# is not a calibration value and it does not remove gravity during motion.
MG_TO_MS2 = 9.80665 / 1000.0
NOT_SUPPORTED = "PATH_POSITION_HEADING_DISTANCE_VELOCITY_UNAVAILABLE"
TRACE = re.compile(r"\bMOTION_TRACE\b")
KEYVAL = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)=(-?\d+(?:\.\d+)?|\S+)")


def parse_trace_line(line: str) -> dict[str, Any] | None:
    match = TRACE.search(line)
    if not match:
        return None
    pairs = {key.lower(): value for key, value in KEYVAL.findall(line)}
    try:
        sample: dict[str, Any] = {
            "seq": int(float(pairs.get("seq", "0"))),
            "up_ms": int(float(pairs.get("up_ms", "0"))),
            "ax_mg": int(float(pairs["ax_mg"])),
            "ay_mg": int(float(pairs["ay_mg"])),
            "az_mg": int(float(pairs["az_mg"])),
            "mag_mg": int(float(pairs.get("mag_mg", "0"))),
            "gx_raw": int(float(pairs.get("gx_raw", "0"))),
            "gy_raw": int(float(pairs.get("gy_raw", "0"))),
            "gz_raw": int(float(pairs.get("gz_raw", "0"))),
        }
    except (KeyError, ValueError):
        return None
    gyro_flag = pairs.get("gyro_status", pairs.get("gyro", "")).upper()
    sample["gyro_status"] = "UNVERIFIED" if gyro_flag == "UNVERIFIED" else "UNREAD"
    sample["scale_status"] = pairs.get("scale", "UNSPECIFIED")
    sample["supported_claim"] = "RAW_MOTION_TRACE_ONLY"
    sample["not_supported_claim"] = NOT_SUPPORTED
    return sample


def mg_to_accel_ms2(mg: float) -> float:
    return float(mg) * MG_TO_MS2


def apply_static_offset(sample: dict[str, Any],
                         offset: tuple[float, float, float]) -> dict[str, Any]:
    result = dict(sample)
    result["ax_mg_offset"] = sample["ax_mg"] - offset[0]
    result["ay_mg_offset"] = sample["ay_mg"] - offset[1]
    result["az_mg_offset"] = sample["az_mg"] - offset[2]
    result["offset_status"] = ("STATIC_BENCH_OFFSET_ONLY_NOT_DYNAMIC_GRAVITY_REMOVAL")
    result["not_supported_claim"] = NOT_SUPPORTED
    return result


def serialize_rows(rows: Iterable[dict[str, Any]], path: Path) -> None:
    rows = list(rows)
    if not rows:
        raise SystemExit("no motion_trace rows to serialize")
    fields = ["host_unix_s"] + sorted(
        {key for row in rows for key in row if key != "host_unix_s"})
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def parse_offset(text: str) -> tuple[float, float, float] | None:
    if not text:
        return None
    parts = [float(v.strip()) for v in text.split(",")]
    if len(parts) != 3:
        raise SystemExit("offset must be exactly ax,ay,az in mg")
    return (parts[0], parts[1], parts[2])


def summarize(samples: list[dict[str, Any]], raw_window_s: float) -> None:
    if not samples:
        print(f"MOTION_TRACE_SUMMARY samples=0 rate=0.0/s latest=none claim={NOT_SUPPORTED}",
              flush=True)
        return
    last = samples[-1]
    rate = len(samples) / raw_window_s if raw_window_s > 0 else 0.0
    print(
        "MOTION_TRACE_SUMMARY "
        f"samples={len(samples)} rate={rate:.1f}/s "
        f"last_seq={last['seq']} up_ms={last['up_ms']} "
        f"ax={last['ax_mg']}mg ay={last['ay_mg']}mg az={last['az_mg']}mg "
        f"mag={last['mag_mg']}mg gyro={last['gyro_status']} "
        f"claim=RAW_MOTION_TRACE_ONLY {NOT_SUPPORTED}",
        flush=True,
    )


def collect(rows: Iterable[dict[str, Any]], offset, out: Path | None) -> list[dict[str, Any]]:
    collected: list[dict[str, Any]] = []
    for sample in rows:
        row = dict(sample)
        row["host_unix_s"] = time.time()
        if offset is not None:
            row = apply_static_offset(row, offset)
        collected.append(row)
    if out is not None:
        serialize_rows(collected, out)
    return collected


def stream_serial(args: argparse.Namespace, out: Path | None) -> None:
    offset = parse_offset(args.offset)
    samples: list[dict[str, Any]] = []
    window = []
    last_summary = time.monotonic()
    print(f"MOTION_TRACE_WATCH port={args.port} offset={offset} out={out} "
          f"claim=RAW_MOTION_TRACE_ONLY {NOT_SUPPORTED}", flush=True)
    try:
        with serial.Serial(args.port, args.baud, timeout=1.0,
                          dsrdtr=False, rtscts=False) as link:
            link.dtr = False
            link.rts = False
            while True:
                line = link.readline().decode("utf-8", errors="replace").strip()
                now = time.monotonic()
                if args.raw and line:
                    print(line, flush=True)
                sample = parse_trace_line(line)
                if sample:
                    row = dict(sample)
                    row["host_unix_s"] = time.time()
                    if offset is not None:
                        row = apply_static_offset(row, offset)
                    samples.append(row)
                    window.append(now)
                while window and now - window[0] > args.interval:
                    window.pop(0)
                if now - last_summary >= args.interval:
                    summarize(samples, args.interval)
                    if out is not None:
                        serialize_rows(samples, out)
                    samples = samples[-1:]  # keep memory bounded; CSV keeps all rows
                    last_summary = now
    except KeyboardInterrupt:
        summarize(samples, args.interval)
    except (serial.SerialException, OSError) as exc:
        raise SystemExit(f"Cannot read {args.port}: {exc}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default="COM6")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--file", help="replay a saved text capture")
    parser.add_argument("--out", type=Path, help="write every parsed trace row to CSV")
    parser.add_argument("--offset", default="", help="static bench offset ax,ay,az in mg")
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--raw", action="store_true", help="print every serial line")
    args = parser.parse_args()
    offset = parse_offset(args.offset)

    if args.file:
        path = Path(args.file)
        if not path.is_file():
            raise SystemExit(f"Missing file: {path}")
        with path.open(encoding="utf-8", errors="replace") as handle:
            parsed = [parse_trace_line(line) for line in handle]
        rows = collect((row for row in parsed if row is not None), offset, args.out)
        print(f"MOTION_TRACE_REPLAY rows={len(rows)} out={args.out} claim=RAW_MOTION_TRACE_ONLY "
              f"{NOT_SUPPORTED}", flush=True)
        summarize(rows, 0.0)
        return

    stream_serial(args, args.out)


if __name__ == "__main__":
    main()