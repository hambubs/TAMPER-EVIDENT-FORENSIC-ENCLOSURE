"""Slice the lid with supports and report the real mass/time.

The lid's lip, ribbon tunnel and magnet boss hang below a 190 x 120 top plate.
As modelled the plate is a 186 x 116 ceiling 8 mm above the bed, so it cannot
print without support. This script proves the support path and records its cost.

Usage: python slice_lid_support.py
"""
from pathlib import Path
import json
import re
import subprocess

import orca_bundle

ROOT = Path(__file__).parent
STL = ROOT / "simple_stl" / "lid.stl"
OUT = ROOT / "simple_abs_slice" / "lid_support"
ORCA = Path(r"C:\Program Files\OrcaSlicer\orca-slicer.exe")
MASS = re.compile(r"^; total filament used \[g\] = ([0-9.]+)", re.MULTILINE)
TIME = re.compile(r"^; estimated printing time \(normal mode\) = (.+)$", re.MULTILINE)

OVERRIDES = {
    "enable_support": "1",
    "support_type": "normal(auto)",
    "support_threshold_angle": "30",
    "support_object_xy_distance": "0.40",
    "support_top_z_distance": "0.25",
    "support_bottom_z_distance": "0.20",
    "support_interface_top_layers": "2",
    "support_interface_bottom_layers": "0",
    "support_on_build_plate_only": "0",
    "support_critical_regions_only": "0",
    "support_expansion": "0",
    "support_style": "grid",
    "support_base_pattern_spacing": "3",
}


def main():
    orca_bundle.main()
    preset = orca_bundle.write_preset(
        "process", "DFIS abs lid support", "abs_functional.json", OVERRIDES
    )
    machine = orca_bundle.DATADIR / "user/default/machine/DFIS light machine.json"
    filament = orca_bundle.DATADIR / "user/default/filament/DFIS abs filament.json"
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.gcode"):
        old.unlink()
    command = [
        str(ORCA),
        "--datadir", str(orca_bundle.DATADIR),
        "--slice", "0",
        "--arrange", "1",
        "--orient", "0",
        "--load-settings", f"{machine};{preset}",
        "--load-filaments", str(filament),
        "--outputdir", str(OUT),
        str(STL),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=3600)
    gcodes = sorted(OUT.glob("*.gcode"))
    if not gcodes:
        detail = (result.stdout or "") + (result.stderr or "")
        raise SystemExit("Slice failed:\n" + detail.strip()[-3000:])
    text = gcodes[0].read_text(encoding="utf-8", errors="replace")
    mass = MASS.search(text)
    time = TIME.search(text)
    support_sections = text.count(";TYPE:Support")
    print(f"gcode       : {gcodes[0]}")
    print(f"mass        : {mass.group(1) if mass else '?'} g")
    print(f"time        : {time.group(1) if time else '?'}")
    print(f"support runs: {support_sections}")
    meta = {
        "grams": float(mass.group(1)) if mass else None,
        "time": time.group(1) if time else None,
        "support_sections": support_sections,
        "support_enabled": True,
    }
    (ROOT / "simple_lid_support_result.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
