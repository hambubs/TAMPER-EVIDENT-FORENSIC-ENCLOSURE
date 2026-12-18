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

EVENT = re.compile(
    r"SWITCH_MASK=(\d{4})(?:\s+SW1=(\d))?(?:\s+SW2=(\d))?"
    r"(?:\s+SW3=(\d))?(?:\s+SW4=(\d))?"
)

ALL_TWO = {"0000", "0001", "0010", "0011"}
NEED_TWO = {"0000", "0001", "0010"}
SINGLE_FOUR = {"0001", "0010", "0100", "1000"}
VALID_FOUR = {"0000", "1111"} | SINGLE_FOUR


def verify(mode: str, lines: list[str], strict: bool) -> int:
    counts: Counter[str] = Counter()
    mismatches = 0
    for line in lines:
        match = EVENT.search(line)
        if not match:
            continue
        mask, sw1, sw2, sw3, sw4 = match.groups()
        counts[mask] += 1
        value = int(mask, 2)
        if mode == "two":
            # Legacy partial-hardware stage: SW1=bit1, SW2=bit0.
            expected = {"SW1": (value >> 1) & 1, "SW2": value & 1}
            observed = {"SW1": sw1, "SW2": sw2}
        else:
            # Four-corner stage: SW1=bit0, SW2=bit1, SW3=bit2, SW4=bit3.
            expected = {"SW1": value & 1, "SW2": (value >> 1) & 1,
                        "SW3": (value >> 2) & 1, "SW4": (value >> 3) & 1}
            observed = {"SW1": sw1, "SW2": sw2, "SW3": sw3, "SW4": sw4}
        if any(seen is not None and seen != str(expected[name])
               for name, seen in observed.items()):
            mismatches += 1
            print(f"FAIL  {line.strip()}")

    partials: dict[str, int] = {}
    if mode == "two":
        allowed = ALL_TWO
        needed = set(NEED_TWO)
        invalid: list[str] = []
    elif mode == "four":
        partials = {m: c for m, c in counts.items() if m not in VALID_FOUR}
        allowed = VALID_FOUR if strict else {format(v, "04b") for v in range(16)}
        needed = {"0000", "1111"} | (SINGLE_FOUR if strict else set())
        invalid = sorted(partials) if strict else []
    else:
        raise SystemExit(f"unknown mode {mode}")

    unexpected = sorted(set(counts) - allowed)
    if mode == "two":
        invalid = unexpected
    missing = sorted(needed - set(counts))
    for mask, count in sorted(counts.items()):
        print(f"MASK {mask}  events={count}")
    if mismatches:
        print(f"FAIL  {mismatches} event(s) have inconsistent SW bit labels")
    if invalid:
        print(f"FAIL  illegal/partial mask(s) observed: {', '.join(invalid)}")
    if missing:
        print(f"FAIL  required mask(s) missing: {', '.join(missing)}")
    if mode == "four" and partials:
        print("NOTE  multi-corner partial masks are faults, not evidence present:")
        for mask, count in sorted(partials.items()):
            print(f"      {mask} events={count}")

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