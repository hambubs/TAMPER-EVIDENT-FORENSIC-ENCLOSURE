"""Tests for the point-by-point motion trace logger."""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motion_trace import (apply_static_offset, collect,  # noqa: E402
                          mg_to_accel_ms2, parse_trace_line, serialize_rows)
import motion_trace  # noqa: E402


VALID = ("MOTION_TRACE seq=7 up_ms=350 ax_mg=10 ay_mg=-20 az_mg=987 "
         "mag_mg=987 gx_raw=1 gy_raw=-2 gz_raw=3 GYRO=UNVERIFIED "
         "SCALE=ASSUMED_16384_LSB_PER_G")


class MotionTraceTests(unittest.TestCase):
    def test_parse_valid_trace(self):
        sample = parse_trace_line(VALID)
        self.assertEqual(sample["seq"], 7)
        self.assertEqual(sample["up_ms"], 350)
        self.assertEqual(sample["ax_mg"], 10)
        self.assertEqual(sample["ay_mg"], -20)
        self.assertEqual(sample["az_mg"], 987)
        self.assertEqual(sample["gx_raw"], 1)
        self.assertEqual(sample["gy_raw"], -2)
        self.assertEqual(sample["gz_raw"], 3)
        self.assertEqual(sample["gyro_status"], "UNVERIFIED")
        self.assertIn("scale_status", sample)

    def test_reject_path_claims(self):
        sample = parse_trace_line(VALID)
        forbidden = ("x_m", "y_m", "z_m", "position", "velocity", "yaw_deg",
                     "path")
        for key in forbidden:
            self.assertNotIn(key, sample)

    def test_mg_to_acceleration_uses_standard_gravity(self):
        self.assertAlmostEqual(mg_to_accel_ms2(1000), 9.80665, places=6)
        self.assertAlmostEqual(mg_to_accel_ms2(0), 0.0, places=9)
        self.assertAlmostEqual(mg_to_accel_ms2(-500), -4.903325, places=6)

    def test_static_offset_is_not_motion_calibration(self):
        sample = parse_trace_line(VALID)
        corrected = apply_static_offset(sample, (1, 2, 3))
        self.assertEqual(corrected["ax_mg_offset"], 9)
        self.assertEqual(corrected["ay_mg_offset"], -22)
        self.assertEqual(corrected["az_mg_offset"], 984)
        self.assertIn("offset_status", corrected)
        self.assertIn("STATIC_BENCH_OFFSET_ONLY", corrected["offset_status"])

    def test_serialize_rows_csv_headers(self):
        rows = collect([parse_trace_line(VALID)], None, None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.csv"
            serialize_rows(rows, path)
            with path.open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(reader.fieldnames[0], "host_unix_s")
                self.assertIn("ax_mg", reader.fieldnames)
                first = next(reader)
                self.assertEqual(first["seq"], "7")
                self.assertEqual(first["gyro_status"], "UNVERIFIED")


if __name__ == "__main__":
    unittest.main(verbosity=2)