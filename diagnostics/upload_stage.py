"""Build, upload and monitor one hardware diagnostic stage.

Examples (run from the diagnostics folder):
    python upload_stage.py 1 --port COM6
    python upload_stage.py 3 --port COM6 --no-monitor
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGES = {
    1: ("stage01_mpu", "MPU6050 only; AD0 to 3.3 V"),
    2: ("stage02_rtc", "Add DS3231 RTC"),
    3: ("stage03_ldr", "Add LDR module AO to GPIO6"),
    4: ("stage04_reed", "Add reed to GPIO5 and GND"),
    5: ("stage05_switches", "Add four independent evidence corners on GPIO42/41/40/39"),
    "5a": ("stage05_two_switches", "Test SW1 GPIO42 and SW2 GPIO41 individually before adding more switches"),
    6: ("stage06_keypad", "Add keypad rows 14-17 and columns 2/18/21"),
    7: ("stage07_leds", "Add LEDs with measured 330 ohm series resistors"),
    8: ("stage08_sd", "Add microSD only after choosing the correct VCC"),
    9: ("stage09_motion_trace", "Raw point-by-point MPU acceleration trace; no path estimate"),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", help="Stage number, or 5a for the two-switch partial test")
    parser.add_argument("--port", default="COM6")
    parser.add_argument("--no-monitor", action="store_true")
    args = parser.parse_args()
    key = int(args.stage) if args.stage.isdigit() else args.stage.strip()
    if key not in STAGES:
        parser.error(f"unknown stage {args.stage!r}")
    environment, description = STAGES[key]
    print(f"STAGE {args.stage}: {description}")
    print("Power off before changing wiring. Never run a GPIO AUTO test with modules attached.")

    bundled = Path(r"E:\pio_core\penv\Scripts\pio.exe")
    pio = str(bundled) if bundled.exists() else (shutil.which("pio") or "pio")
    command = [pio, "run", "-e", environment, "-t", "upload", "--upload-port", args.port]
    subprocess.run(command, cwd=HERE, check=True)
    if not args.no_monitor:
        subprocess.run([pio, "device", "monitor", "--port", args.port,
                        "--baud", "115200"], cwd=HERE, check=True)


if __name__ == "__main__":
    main()
