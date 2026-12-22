#!/usr/bin/env python3
"""Self-contained integrity tests for verify.py and the 18-field chain format.

Run:  python tests/test_verify_chain.py
Exit: 0 = all pass, 1 = failure (details printed).

The fixtures are generated here with the exact firmware algorithm:
    entry_hash = SHA256("DFIS2|" + first 16 CSV fields joined by commas)
    row 1 prev_hash = SHA256("DFIS-26MSDFR022-GENESIS-v2")
    hmac = HMAC-SHA256(key, entry_hash_hex_ascii)
so the tests pin the host verifier to the firmware contract without hardware.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFY = ROOT / "verify.py"
GENESIS = hashlib.sha256(b"DFIS-26MSDFR022-GENESIS-v2").hexdigest()
KEY = bytes.fromhex("ab" * 32)

failures: list[str] = []


def entry_hash(prefix_fields: list[str]) -> str:
    prefix = ",".join(prefix_fields)
    return hashlib.sha256(("DFIS2|" + prefix).encode("utf-8")).hexdigest()


def tag(entry: str) -> str:
    return hmac.new(KEY, entry.encode("ascii"), hashlib.sha256).hexdigest()


def make_row(seq: int, prev: str, event: str, light_mv: int = 33) -> list[str]:
    fields = [
        str(seq), "1", str(1000 * seq), str(1796860800 + seq), event,
        "A", "A", "A", "1", "1", str(light_mv), "0", "0", "1000", "0", prev,
    ]
    e = entry_hash(fields)
    return fields + [e, tag(e)]


def write_csv(rows: list[list[str]], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, lineterminator="\n").writerows(rows)


def run_verify(path: Path, *extra: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(VERIFY), str(path), *extra],
        capture_output=True, text=True,
    )
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}" + (f" \u2014 {detail}" if detail and not condition else ""))
    if not condition:
        failures.append(name)


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="dfis_verify_"))

    # 1. Valid 3-row chain, no key: PASS exit 0.
    rows = [make_row(1, GENESIS, "BOOT"), make_row(2, rows_prev(1), "ARMED"),
            make_row(3, rows_prev(2), "HANDOVER_BEGIN")]
    good = tmp / "good.csv"
    write_csv(rows, good)
    rc, out = run_verify(good)
    check("valid chain passes (no key)", rc == 0 and out == "PASS", out)

    # 2. Valid chain with correct HMAC key: PASS.
    rc, out = run_verify(good, "--key-hex", KEY.hex())
    check("valid chain passes with HMAC key", rc == 0 and out == "PASS", out)

    # 3. Wrong key: FAIL.
    rc, out = run_verify(good, "--key-hex", "cd" * 32)
    check("wrong HMAC key fails", rc == 1 and "hmac_mismatch" in out, out)

    # 4. Tampered payload (light_mv changed in row 2): hash_mismatch at line 2.
    tampered = [list(r) for r in rows]
    tampered[1][10] = "999"
    bad = tmp / "tampered.csv"
    write_csv(tampered, bad)
    rc, out = run_verify(bad)
    check("tampered payload fails", rc == 1 and '"line": 2' in out
          and "hash_mismatch" in out, out)

    # 5. Deleted middle row: seq_gap.
    gap = tmp / "gap.csv"
    write_csv([rows[0], rows[2]], gap)
    rc, out = run_verify(gap)
    check("deleted row fails (seq_gap)", rc == 1 and "seq_gap" in out, out)

    # 6. Truncated tail: anchor says 3 rows, file has 2.
    anchor3 = tmp / "anchor3.json"
    anchor3.write_text('{"seq": 3, "entry_hash": "%s"}' % rows[2][16], encoding="utf-8")
    trunc = tmp / "trunc.csv"
    write_csv(rows[:2], trunc)
    rc, out = run_verify(trunc, "--anchor-json", str(anchor3))
    check("truncation vs anchor fails", rc == 1 and "truncated" in out, out)

    # 7. Fork: anchor hash differs from the row at that sequence.
    fork_anchor = tmp / "fork.json"
    fork_anchor.write_text('{"seq": 2, "entry_hash": "%s"}' % ("ee" * 32), encoding="utf-8")
    rc, out = run_verify(good, "--anchor-json", str(fork_anchor))
    check("forked anchor fails", rc == 1 and "fork" in out, out)

    # 8. SD ahead of anchor (legal): PASS_WITH_SD_AHEAD.
    anchor2 = tmp / "anchor2.json"
    anchor2.write_text('{"seq": 2, "entry_hash": "%s"}' % rows[1][16], encoding="utf-8")
    rc, out = run_verify(good, "--anchor-json", str(anchor2))
    check("SD ahead of anchor passes", rc == 0 and "PASS_WITH_SD_AHEAD: 1" in out, out)

    # 9. Reordered rows: caught as seq_gap or broken_link (whichever fires first).
    reordered = tmp / "reordered.csv"
    write_csv([rows[0], rows[2], rows[1]], reordered)
    rc, out = run_verify(reordered)
    check("reorder fails", rc == 1 and ("seq_gap" in out or "broken_link" in out), out)

    # 10. Empty log: empty_log.
    empty = tmp / "empty.csv"
    empty.write_text("", encoding="utf-8")
    rc, out = run_verify(empty)
    check("empty log fails", rc == 1 and "empty_log" in out, out)

    print()
    if failures:
        print(f"{len(failures)} FAILURE(S): " + ", ".join(failures))
        return 1
    print("All verify-chain tests passed.")
    return 0


def rows_prev(seq: int) -> str:
    """entry_hash of the row with the given seq, from the module-level fixtures."""
    return _hashes[seq]


_hashes: dict[int, str] = {}


def _prime_hashes() -> None:
    prev = GENESIS
    for seq, event in ((1, "BOOT"), (2, "ARMED"), (3, "HANDOVER_BEGIN")):
        fields = [str(seq), "1", str(1000 * seq), str(1796860800 + seq), event,
                  "A", "A", "A", "1", "1", "33", "0", "0", "1000", "0", prev]
        prev = entry_hash(fields)
        _hashes[seq] = prev


_prime_hashes()

if __name__ == "__main__":
    sys.exit(main())
