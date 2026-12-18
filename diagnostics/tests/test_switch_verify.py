"""Tests for diagnostics/verify_switch_records.py."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify_switch_records import verify  # noqa: E402


def four_line(mask: str) -> str:
    bits = format(int(mask, 2), "04b")
    return (f"SWITCH_MASK={bits} SW1={bits[3]} SW2={bits[2]} "
            f"SW3={bits[1]} SW4={bits[0]}")


class SwitchRecordTests(unittest.TestCase):
    def run_verify(self, mode, lines, strict):
        with contextlib.redirect_stdout(io.StringIO()):
            return verify(mode, lines, strict)

    def test_four_strict_requires_every_single_corner_and_full(self):
        lines = [four_line(m) for m in ("0000", "0001", "0010", "0100", "1000", "1111")]
        self.assertEqual(self.run_verify("four", lines, True), 0)

    def test_four_strict_fails_missing_corner(self):
        lines = [four_line(m) for m in ("0000", "0001", "0010", "1000", "1111")]
        self.assertNotEqual(self.run_verify("four", lines, True), 0)

    def test_four_strict_fails_partial_multi_corner_mask(self):
        lines = [four_line(m) for m in ("0000", "0001", "0010", "0011", "0100", "1000", "1111")]
        self.assertNotEqual(self.run_verify("four", lines, True), 0)

    def test_four_strict_fails_inconsistent_bit_labels(self):
        lines = [four_line(m) for m in ("0000", "0001", "0010", "0100", "1000", "1111")]
        lines.append("SWITCH_MASK=0010 SW1=1 SW2=0 SW3=0 SW4=0")
        self.assertNotEqual(self.run_verify("four", lines, True), 0)

    def test_two_stage_legacy_bit_order_still_strict(self):
        lines = [
            "SWITCH_MASK=0000 SW1=0 SW2=0",
            "SWITCH_MASK=0001 SW1=0 SW2=1",
            "SWITCH_MASK=0010 SW1=1 SW2=0",
            "SWITCH_MASK=0011 SW1=1 SW2=1",
        ]
        self.assertEqual(self.run_verify("two", lines, True), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
