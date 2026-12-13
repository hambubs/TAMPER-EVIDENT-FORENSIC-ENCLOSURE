"""Send recovery diagnostic commands without toggling DTR/RTS reset lines.

Usage: python hardware/serial_diag.py INFO SCAN
       python hardware/serial_diag.py --port COM6 --seconds 3 MPU
"""
import argparse
import time

import serial

parser = argparse.ArgumentParser()
parser.add_argument("commands", nargs="+")
parser.add_argument("--port", default="COM6")
parser.add_argument("--seconds", type=float, default=2.0)
args = parser.parse_args()

with serial.Serial(args.port, 115200, timeout=0.1, dsrdtr=False, rtscts=False) as port:
    port.dtr = False
    port.rts = False
    time.sleep(0.2)
    port.reset_input_buffer()
    for command in args.commands:
        print(f">>> {command}", flush=True)
        port.write((command + "\n").encode("ascii"))
        port.flush()
        deadline = time.time() + args.seconds
        while time.time() < deadline:
            line = port.readline().decode("utf-8", errors="replace").strip()
            if line:
                print(line, flush=True)
