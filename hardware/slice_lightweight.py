"""Slice every lightweight enclosure part with Orca and verify the <=100 g budget.

Uses a self-contained Orca datadir (see orca_bundle.py) so presets resolve by name.
Mass comes from Orca's own `; total filament used [g]` line, not a density estimate.

Usage:
  python slice_lightweight.py                 # PLA trial: 2 walls, 5% gyroid
  python slice_lightweight.py --tag abs       # ABS: abs_functional 4 walls, 25% gyroid
"""
from pathlib import Path
import argparse
import json
import re
import subprocess

import orca_bundle

ROOT = Path(__file__).parent
STL = ROOT / "light_stl"
ORCA = Path(r"C:\Program Files\OrcaSlicer\orca-slicer.exe")
BUNDLE = orca_bundle.DATADIR

PARTS = ("base", "outer_lid", "service_deck", "service_cover", "evidence_tray", "twist_latch")
COPIES = {"twist_latch": 2}
BUDGET_G = 100.0
MASS = re.compile(r"^; total filament used \[g\] = ([0-9.]+)", re.MULTILINE)

PROFILES = {
    "light": ("DFIS light process", "DFIS light filament"),
    "abs": ("DFIS abs process", "DFIS abs filament"),
}


def slice_part(name, gcode_root, process, filament):
    out = gcode_root / name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.gcode"):
        old.unlink()
    command = [
        str(ORCA),
        "--datadir", str(BUNDLE),
        "--slice", "0",
        "--arrange", "1",
        "--orient", "0",
        "--load-settings",
        f"{BUNDLE / 'user/default/machine/DFIS light machine.json'};"
        f"{BUNDLE / 'user/default/process' / f'{process}.json'}",
        "--load-filaments", str(BUNDLE / "user/default/filament" / f"{filament}.json"),
        "--outputdir", str(out),
        str(STL / f"{name}.stl"),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=900)
    gcodes = sorted(out.glob("*.gcode"))
    if not gcodes:
        detail = (result.stdout or "") + (result.stderr or "")
        raise SystemExit(f"Slice failed for {name}:\n{detail.strip()}")
    text = gcodes[0].read_text(encoding="utf-8", errors="replace")
    match = MASS.search(text)
    if not match:
        raise SystemExit(f"No mass line in {gcodes[0]}")
    width = re.search(r"^; line_width = ([0-9.]+)", text, re.MULTILINE)
    layer = re.search(r"^; layer_height = ([0-9.]+)", text, re.MULTILINE)
    return float(match.group(1)), gcodes[0], {
        "line_width": width.group(1) if width else None,
        "layer_height": layer.group(1) if layer else None,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", choices=sorted(PROFILES), default="light")
    args = parser.parse_args()
    process, filament = PROFILES[args.tag]
    gcode_root = ROOT / f"{args.tag}_slice"

    orca_bundle.main()
    results = {}
    for name in PARTS:
        grams, path, settings = slice_part(name, gcode_root, process, filament)
        results[name] = {
            "grams": grams,
            "copies": COPIES.get(name, 1),
            "gcode": str(path),
            **settings,
        }
        print(f"{name:14s} {grams:7.3f} g x{COPIES.get(name, 1)}", flush=True)

    total = sum(item["grams"] * item["copies"] for item in results.values())
    results["_total_grams"] = round(total, 3)
    results["_budget_grams"] = BUDGET_G
    results["_process"] = process
    results["_filament"] = filament
    (ROOT / f"{args.tag}_slice_results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )
    print(f"TOTAL SLICED MASS = {total:.3f} g (budget {BUDGET_G:.0f} g)")
    if total > BUDGET_G:
        raise SystemExit("Mass budget exceeded")


if __name__ == "__main__":
    main()
