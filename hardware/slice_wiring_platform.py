"""Slice the optional loose electronics/wiring platform separately.

This part is deliberately excluded from the enclosure mass total because it is
not required for the printed enclosure. It is a bench/insert accessory only.
"""
from pathlib import Path
import json

import orca_bundle
from slice_simple_box import PROFILES, ROOT, slice_part

PARTS = ("electronics_platform_print",)


def main() -> None:
    orca_bundle.main()
    process, filament = PROFILES["abs"]
    gcode_root = ROOT / "simple_abs_slice"
    results = {}
    for name in PARTS:
        grams, path, settings = slice_part(name, gcode_root, process, filament)
        results[name] = {"grams": grams, "gcode": str(path), **settings}
        print(f"{name:28s} {grams:8.3f} g", flush=True)
    results["_total_grams"] = round(sum(item["grams"] for item in results.values()), 3)
    results["_process"] = process
    results["_filament"] = filament
    (ROOT / "simple_wiring_platform_slice_results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )
    print(f"OPTIONAL PLATFORM MASS = {results['_total_grams']:.3f} g (excluded from enclosure mass)")


if __name__ == "__main__":
    main()
