"""Parser, gyro calibration and orientation unit tests for interface/dashboard.py."""
import math
import unittest

from dashboard import Dashboard, GYRO_LSB_PER_DPS, GYRO_CAL_SAMPLES


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.d = Dashboard("TEST")

    def _static_gyro(self, bias, up_ms, accel="0,0,1000"):
        self.d.parse_line(f"MPU_ACCEL_MG={accel} UP_MS={up_ms}")
        self.d.parse_line(
            f"MPU_GYRO_RAW={bias[0]},{bias[1]},{bias[2]} UP_MS={up_ms}")

    def _calibrate(self, bias=(100, -200, 300), start_ms=1000):
        self.d.update(lambda s: setattr(s, "motion", "STABLE"))
        for i in range(GYRO_CAL_SAMPLES):
            self._static_gyro(bias, start_ms + i * 100)
        return start_ms + GYRO_CAL_SAMPLES * 100

    def test_parser_fuses_stage05a(self):
        self.d.parse_line("STAGE05_TWO_SWITCHES SW1=GPIO42 SW2=GPIO41")
        self.d.parse_line("MPU_BUS_FOUND=0x69")
        self.d.parse_line("MPU_ADDR=0x69 WHO_AM_I=0x74")
        self.d.parse_line("RTC_STATUS=ACK_AT_0x68")
        self.d.parse_line("CUSTODY_RTC_TIME=2000-01-01 00:12:14 VALID=1 MOTION=STABLE LIGHT=DARK REED=OPEN SW1=0 SW2=1 MASK=0001")
        self.d.parse_line("LDR_MV=1599 FLOOR=1412 PEAK=1599 SPAN=187 LIGHT=DARK")
        state = self.d.snapshot()
        self.assertEqual(state["stage"], "STAGE05_TWO_SWITCHES")
        self.assertEqual(state["mpu_identity"], "0x74")
        self.assertTrue(state["rtc_ok"])
        self.assertEqual(state["rtc_time"], "2000-01-01 00:12:14")
        self.assertEqual(state["light"], "DARK")
        self.assertEqual(state["reed"], "OPEN")
        self.assertFalse(state["sw1"])
        self.assertTrue(state["sw2"])
        self.assertEqual(state["switch_mask"], "0001")
        self.assertEqual(state["switch_state"], "ONE_CORNER")
        self.assertEqual(state["ldr_span"], 187)

    def test_parser_four_switch_mask_and_partial_fault(self):
        self.d.parse_line("SWITCH_MASK=1010 SW1=0 SW2=1 SW3=0 SW4=1")
        state = self.d.snapshot()
        self.assertEqual(state["switch_mask"], "1010")
        self.assertEqual(state["switch_state"], "PARTIAL_FAULT")
        self.assertFalse(state["sw1"])
        self.assertTrue(state["sw2"])
        self.assertFalse(state["sw3"])
        self.assertTrue(state["sw4"])
        self.d.parse_line("CUSTODY_RTC_TIME=2000-01-01 00:12:14 VALID=1 MOTION=STABLE "
                          "LIGHT=DARK REED=CLOSED SW1=1 SW2=1 SW3=1 SW4=1 MASK=1111")
        state = self.d.snapshot()
        self.assertEqual(state["switch_mask"], "1111")
        self.assertEqual(state["switch_state"], "FULL")
        self.assertTrue(state["sw1"] and state["sw2"] and state["sw3"] and state["sw4"])
        self.d.parse_line("SWITCH_MASK=0100")
        state = self.d.snapshot()
        self.assertEqual(state["switch_mask"], "0100")
        self.assertEqual(state["switch_state"], "ONE_CORNER")
        self.assertTrue(state["sw3"])
        self.assertFalse(state["sw4"])

    def test_live_orientation_samples(self):
        self.d.parse_line("MPU_FIRST_MG=-226,8,898")  # boot reference: not live
        self.assertIsNone(self.d.snapshot()["orientation"]["gravity_mg"])
        self.d.parse_line("MPU_ACCEL_MG=0,0,1000")
        self.d.update(lambda s: setattr(s, "motion", "STABLE"))
        angles = self.d.snapshot()["orientation"]
        self.assertAlmostEqual(angles["roll_deg"], 0.0)
        self.assertAlmostEqual(angles["pitch_deg"], 0.0)
        self.assertTrue(angles["valid"])
        self.assertIsNone(angles["yaw"])

    def test_axis_signs(self):
        self.d.update(lambda s: setattr(s, "motion", "STABLE"))
        self.d.parse_line("MPU_ACCEL_MG=-1000,0,0")
        o = self.d.snapshot()["orientation"]
        self.assertAlmostEqual(o["pitch_deg"], 90.0)
        self.assertAlmostEqual(o["roll_deg"], 0.0)
        self.d.parse_line("MPU_ACCEL_MG=1000,0,0")
        self.assertAlmostEqual(self.d.snapshot()["orientation"]["pitch_deg"], -90.0)
        self.d.parse_line("MPU_ACCEL_MG=0,1000,0")
        self.assertAlmostEqual(self.d.snapshot()["orientation"]["roll_deg"], 90.0)
        self.d.parse_line("MPU_ACCEL_MG=0,-1000,0")
        self.assertAlmostEqual(self.d.snapshot()["orientation"]["roll_deg"], -90.0)

    def test_scale_invariance(self):
        self.d.update(lambda s: setattr(s, "motion", "STABLE"))
        self.d.parse_line("MPU_ACCEL_MG=-200,0,800")
        a = self.d.snapshot()["orientation"]
        self.d.parse_line("MPU_ACCEL_MG=-2000,0,8000")
        b = self.d.snapshot()["orientation"]
        self.assertAlmostEqual(a["roll_deg"], b["roll_deg"])
        self.assertAlmostEqual(a["pitch_deg"], b["pitch_deg"])

    def test_motion_and_magnitude_gates(self):
        self.d.update(lambda s: setattr(s, "motion", "HANDLED"))
        self.d.parse_line("MPU_ACCEL_MG=0,0,1000")
        self.assertFalse(self.d.snapshot()["orientation"]["valid"])
        self.d.update(lambda s: setattr(s, "motion", "STABLE"))
        self.d.parse_line("MPU_ACCEL_MG=0,0,300")
        self.assertFalse(self.d.snapshot()["orientation"]["valid"])
        self.d.parse_line("MPU_ACCEL_MG=0,0,2000")
        self.assertFalse(self.d.snapshot()["orientation"]["valid"])

    def test_stage_and_boot_identity(self):
        self.d.parse_line("STAGE03_CUMULATIVE RTC + MPU motion + LDR light")
        self.d.parse_line("MPU_ADDR=0x69 WHO_AM_I=0x74")
        self.d.parse_line("RTC_STATUS=TICKING")
        s = self.d.snapshot()
        self.assertEqual(s["stage"], "STAGE03_CUMULATIVE")
        self.assertEqual(s["mpu_identity"], "0x74")
        self.assertTrue(s["rtc_ok"])

    def test_gyro_zero_calibration_and_relative_yaw(self):
        bias = (100, -200, 300)
        next_ms = self._calibrate(bias)
        o = self.d.snapshot()["orientation"]
        self.assertTrue(o["attitude_valid"])
        self.assertEqual(o["gyro_status"], "READY_RELATIVE_YAW")
        self.assertEqual(o["gyro_bias_raw"], [100.0, -200.0, 300.0])
        self.assertAlmostEqual(o["yaw"], 0.0)

        # +10 deg/s about body Z for 10 x 100 ms steps = +10 degrees relative yaw.
        for i in range(10):
            self._static_gyro((bias[0], bias[1], bias[2] + round(10.0 * GYRO_LSB_PER_DPS)),
                              next_ms + i * 100)
        o = self.d.snapshot()["orientation"]
        self.assertAlmostEqual(o["yaw"], 10.0, places=3)
        self.assertTrue(o["yaw_valid"])
        self.assertEqual(o["attitude_source"], "ACCEL_STATIC_TILT_GYRO_RELATIVE_YAW")

        # Negative yaw direction works too.
        for i in range(10, 20):
            self._static_gyro((bias[0], bias[1], bias[2] - round(10.0 * GYRO_LSB_PER_DPS)),
                              next_ms + i * 100)
        o = self.d.snapshot()["orientation"]
        self.assertAlmostEqual(o["yaw"], 0.0, places=3)

    def test_three_axis_gyro_propagation_during_motion(self):
        bias = (0, 0, 0)
        next_ms = self._calibrate(bias)
        self.d.update(lambda s: setattr(s, "motion", "HANDLED"))
        # +10 deg/s about body X for 10 x 100 ms steps: roll +10 deg, no gravity gate.
        for i in range(10):
            self._static_gyro((round(10.0 * GYRO_LSB_PER_DPS), 0, 0), next_ms + i * 100)
        o = self.d.snapshot()["orientation"]
        self.assertAlmostEqual(o["roll_deg"], 10.0, places=2)
        self.assertAlmostEqual(o["pitch_deg"], 0.0, places=2)
        self.assertAlmostEqual(o["yaw"], 0.0, places=2)
        self.assertTrue(o["attitude_valid"])
        self.assertEqual(o["attitude_source"], "GYRO_PROPAGATED")
        self.assertFalse(o["valid"])  # static gravity-tilt gate is separate

    def test_calibration_rejects_motion_and_restarts(self):
        self.d.update(lambda s: setattr(s, "motion", "STABLE"))
        for i in range(10):
            self._static_gyro((100, -200, 300), 1000 + i * 100)
        self.assertEqual(self.d.snapshot()["orientation"]["gyro_cal_samples"], 10)
        # A large sample-to-sample spread restarts calibration instead of baking in rotation.
        self._static_gyro((100, -200, 900), 2000)
        self.assertFalse(self.d.snapshot()["orientation"]["attitude_valid"])
        self.assertEqual(self.d.snapshot()["orientation"]["gyro_cal_samples"], 0)
        # Out-of-band acceleration does not collect calibration samples.
        self._static_gyro((100, -200, 300), 2100, accel="0,0,2000")
        self.assertEqual(self.d.snapshot()["orientation"]["gyro_cal_samples"], 0)

        self.d.calibrate_gyro()
        self.assertFalse(self.d.snapshot()["orientation"]["attitude_valid"])
        self.assertIsNone(self.d.snapshot()["orientation"]["gyro_bias_raw"])

    def test_large_serial_gap_is_not_integrated(self):
        bias = (0, 0, 0)
        next_ms = self._calibrate(bias)
        # First calibrated sample with a >0.5 s gap must be skipped, not treated as a big dt.
        self._static_gyro((0, 0, round(50.0 * GYRO_LSB_PER_DPS)), next_ms + 5000)
        self.assertAlmostEqual(self.d.snapshot()["orientation"]["yaw"], 0.0, places=3)
        # Then normal 100 ms samples integrate again.
        self._static_gyro((0, 0, round(10.0 * GYRO_LSB_PER_DPS)), next_ms + 5100)
        self.assertAlmostEqual(self.d.snapshot()["orientation"]["yaw"], 1.0, places=3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
