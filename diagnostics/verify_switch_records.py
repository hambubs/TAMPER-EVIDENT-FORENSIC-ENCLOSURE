"""Verify a captured evidence-switch serial log.

Usage:
    python diagnostics/verify_switch_records.py --mode two --file log.txt
    python diagnostics/verify_switch_records.py --mode four --file log.txt --strict

The log is a text capture from a diagnostic stage. It is never treated as a physical
result; it only checks that the recorded mask events match the required corner
behaviour.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

EVENT = re.compile(r"SWITCH_MASK=(\d{4})(?:\s+SW1=(\d))?(?:\s+SW2=(\d))?")

ALL_TWO = {"0000", "0001", "0010", "0011"}
NEED_TWO = {"0000", "0001", "0010"}


def verify(mode: str, lines: list[str], strict: bool) -> int:
    counts: Counter[str] = Counter()
    mismatches = 0
    for line in lines:
        match = EVENT.search(line)
        if not match:
            continue
        mask, sw1, sw2 = match.groups()
        counts[mask] += 1
        expected_sw1 = str((int(mask, 2) >> 1) & 1)
        expected_sw2 = str(int(mask, 2) & 1)
        if (sw1 is not None and sw1 != expected_sw1) or (sw2 is not None and sw2 != expected_sw2):
            mismatches += 1
            print(f"FAIL  {line.strip()}")

    if mode == "two":
        allowed = ALL_TWO
        needed = set(NEED_TWO)
    elif mode == "four":
        allowed = {format(value, "04b") for value in range(16)}
        needed = {"0000", "1111"}
    else:
        raise SystemExit(f"unknown mode {mode}")

    invalid = sorted(set(counts) - allowed)
    missing = sorted(needed - set(counts))
    for mask, count in sorted(counts.items()):
        print(f"MASK {mask}  events={count}")
    if mismatches:
        print(f"FAIL  {mismatches} event(s) have inconsistent SW1/SW2 bits")
    if invalid:
        print(f"FAIL  illegal mask(s) observed: {', '.join(invalid)}")
    if missing:
        print(f"FAIL  required mask(s) missing: {', '.join(missing)}")

    simultaneous = "0011" in counts if mode == "two" else True
    if mismatches or invalid or missing:
        print("SWITCH_RECORD=FAIL")
        return 1
    if mode == "two" and not simultaneous and strict:
        print("FAIL  SW1+SW2 together must produce 0011")
        print("SWITCH_RECORD=FAIL")
        return 1

    if mode == "two" and not simultaneous:
        print("SWITCH_RECORD=PARTIAL_PASS  SW1 and SW2 individually verified; 0011 still missing")
    elif mode == "four":
        full = counts.get("1111", 0)
        partials = {m: c for m, c in counts.items() if m not in {"0000", "1111"}}
        if partials:
            print("NOTE  partial masks observed; they are faults, not evidence present:")
            for mask, count in sorted(partials.items()):
                print(f"      {mask} events={count}")
        print(f"SWITCH_RECORD={'PASS' if full else 'FAIL'}  full-mask events={full}")
        if not full:
            return 1
    else:
        print("SWITCH_RECORD=PASS")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("two", "four"), required=True)
    parser.add_argument("--file", required=True)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    path = Path(args.file)
    if not path.is_file():
        raise SystemExit(f"Missing log file: {path}")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    raise SystemExit(verify(args.mode, lines, args.strict))


if __name__ == "__main__":
    main()