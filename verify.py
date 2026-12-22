#!/usr/bin/env python3
"""Offline integrity verifier for the 26MSDFR022 custody log.

The firmware hashes the exact ASCII/UTF-8 bytes of the first 16 CSV fields:
    SHA256(b"DFIS2|" + prefix)
where prefix ends at prev_hash. entry_hash and hmac are fields 17 and 18.
HMAC-SHA256 is computed over the lowercase ASCII entry_hash hex string.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import hmac
import json
import sys
from dataclasses import dataclass
from pathlib import Path

GENESIS = hashlib.sha256(b"DFIS-26MSDFR022-GENESIS-v2").hexdigest()
FIELD_COUNT = 18


@dataclass
class Failure:
    kind: str
    line: int
    seq: int | None
    detail: str


def digest_prefix(raw_line: str) -> str:
    prefix = raw_line.rsplit(",", 2)[0]
    return hashlib.sha256(("DFIS2|" + prefix).encode("utf-8")).hexdigest()


def verify_rows(rows: list[list[str]], key: bytes | None = None,
                anchor: dict | None = None) -> tuple[bool, Failure | str]:
    expected_prev = GENESIS
    for index, row in enumerate(rows):
        line = index + 1
        if len(row) != FIELD_COUNT:
            return False, Failure("format_error", line, None,
                                  f"expected {FIELD_COUNT} fields, found {len(row)}")
        try:
            seq = int(row[0])
        except ValueError:
            return False, Failure("format_error", line, None, "seq is not an integer")
        if seq != index + 1:
            return False, Failure("seq_gap", line, seq, f"expected {index + 1}")
        if row[15] != expected_prev:
            kind = "unknown_genesis" if index == 0 else "broken_link"
            return False, Failure(kind, line, seq,
                                  f"expected prev_hash {expected_prev}, found {row[15]}")
        raw_line = ",".join(row)
        expected_hash = digest_prefix(raw_line)
        if row[16] != expected_hash:
            return False, Failure("hash_mismatch", line, seq,
                                  f"expected {expected_hash}, found {row[16]}")
        if key is not None:
            expected_mac = hmac.new(key, row[16].encode("ascii"), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(row[17], expected_mac):
                return False, Failure("hmac_mismatch", line, seq,
                                      "HMAC does not match the supplied key")
        expected_prev = row[16]

    if anchor is not None:
        anchor_seq = int(anchor["seq"])
        anchor_hash = str(anchor["entry_hash"])
        if len(rows) < anchor_seq:
            return False, Failure("truncated", len(rows) + 1, anchor_seq,
                                  f"anchor seq {anchor_seq} exceeds file length {len(rows)}")
        if anchor_seq >= 1 and rows[anchor_seq - 1][16] != anchor_hash:
            return False, Failure("fork", anchor_seq, anchor_seq,
                                  "record at anchor sequence has a different hash")
        if len(rows) > anchor_seq:
            return True, f"PASS_WITH_SD_AHEAD: {len(rows) - anchor_seq} valid record(s) beyond anchor"
    return True, "PASS"


def verify_file(path: Path, key: bytes | None = None,
                anchor: dict | None = None) -> tuple[bool, Failure | str]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    if not rows:
        return False, Failure("empty_log", 0, None, "log contains no records")
    return verify_rows(rows, key, anchor)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--key-hex", help="64-hex-character HMAC key")
    parser.add_argument("--anchor-json", type=Path,
                        help='JSON containing {"seq": N, "entry_hash": "..."}')
    parser.add_argument("--json", action="store_true", help="machine-readable result")
    args = parser.parse_args()

    key = bytes.fromhex(args.key_hex) if args.key_hex else None
    if key is not None and len(key) != 32:
        parser.error("--key-hex must decode to exactly 32 bytes")
    anchor = json.loads(args.anchor_json.read_text(encoding="utf-8")) if args.anchor_json else None
    ok, result = verify_file(args.log, key, anchor)
    payload = {
        "ok": ok,
        "result": result if isinstance(result, str) else result.__dict__,
        "log": str(args.log),
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(json.dumps(payload, indent=2) if not ok else result)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
