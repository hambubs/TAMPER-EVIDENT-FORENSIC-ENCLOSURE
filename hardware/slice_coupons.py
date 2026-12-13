"""Slice the simple-box interface coupons with the same ABS profile."""
from pathlib import Path
import json

import orca_bundle
from slice_simple_box import PROFILES, ROOT, slice_part

PARTS = ("coupon_base", "coupon_lid_print")


def main():
    orca_bundle.main()
    process, filament = PROFILES["abs"]
    gcode_root = ROOT / "simple_abs_slice"
    results = {}
    for name in PARTS:
        grams, path, settings = slice_part(name, gcode_root, process, filament)
        results[name] = {"grams": grams, "gcode": str(path), **settings}
        print(f"{name:16s} {grams:8.3f} g", flush=True)
    results["_total_grams"] = round(sum(item["grams"] for item in results.values()), 3)
    results["_process"] = process
    results["_filament"] = filament
    (ROOT / "simple_coupon_slice_results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )
    print(f"TOTAL COUPON MASS = {results['_total_grams']:.3f} g")


if __name__ == "__main__":
    main()
