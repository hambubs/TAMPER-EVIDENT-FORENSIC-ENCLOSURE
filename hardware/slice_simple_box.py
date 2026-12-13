"""Slice the simple evidence box parts with Orca and record per-part mass.

This is a separate design from the 100 g lightweight vault. It deliberately does
not enforce the old 100 g budget; the mass is reported so the user can decide
whether to shrink the box or accept the heavier shell.

Usage: python slice_simple_box.py [--tag abs|light]
"""
from pathlib import Path
import argparse
import json
import re
import subprocess

import orca_bundle

ROOT = Path(__file__).parent
STL = ROOT / "simple_stl"
ORCA = Path(r"C:\Program Files\OrcaSlicer\orca-slicer.exe")
BUNDLE = orca_bundle.DATADIR

PARTS = ("base", "lid_print", "keypad_backer", "keypad_bezel",
         "platform_print", "reed_bracket_print", "ldr_tray_print")
MASS = re.compile(r"^; total filament used \[g\] = ([0-9.]+)", re.MULTILINE)

PROFILES = {
    "light": ("DFIS light process", "DFIS light filament"),
    # Use the live, user-edited presets directly; do not rename or override them.
    "abs": ("abs_functional", "wol3d ABS"),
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
    result = subprocess.run(command, capture_output=True, text=True, timeout=1800)
    gcodes = sorted(out.glob("*.gcode"))
    if not gcodes:
        detail = (result.stdout or "") + (result.stderr or "")
        raise SystemExit(f"Slice failed for {name}:\n{detail.strip()[-3000:]}")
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
    parser.add_argument("--tag", choices=sorted(PROFILES), default="abs")
    parser.add_argument("parts", nargs="*", help="subset to re-slice; default all")
    args = parser.parse_args()
    selected = tuple(args.parts) or PARTS
    unknown = set(selected) - set(PARTS)
    if unknown:
        raise SystemExit(f"Unknown parts: {sorted(unknown)}")
    process, filament = PROFILES[args.tag]
    gcode_root = ROOT / f"simple_{args.tag}_slice"
    result_path = ROOT / f"simple_{args.tag}_slice_results.json"

    orca_bundle.main()
    results = {}
    if args.parts and result_path.exists():
        results = json.loads(result_path.read_text(encoding="utf-8"))
    for name in selected:
        grams, path, settings = slice_part(name, gcode_root, process, filament)
        results[name] = {"grams": grams, "gcode": str(path), **settings}
        print(f"{name:20s} {grams:8.3f} g", flush=True)

    missing = [name for name in PARTS if name not in results]
    if missing:
        print(f"Not re-sliced: {missing}; total left unchanged")
    else:
        total = sum(results[name]["grams"] for name in PARTS)
        results["_total_grams"] = round(total, 3)
        print(f"TOTAL SLICED MASS = {total:.3f} g")
    results["_process"] = process
    results["_filament"] = filament
    result_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
