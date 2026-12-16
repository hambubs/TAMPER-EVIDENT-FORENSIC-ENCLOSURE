"""Create the exact current print manifest from the accepted ABS slice results."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "simple_abs_slice_results.json"
ORDER = ("base", "platform_print", "lid_print", "keypad_backer",
         "keypad_bezel", "reed_bracket_print", "ldr_tray_print")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    manifest = {
        "design": "simple_evidence_box.scad",
        "process": results["_process"],
        "filament": results["_filament"],
        "nozzle_mm": 0.6,
        "layer_height_mm": 0.24,
        "sliced_total_grams_including_brim": results["_total_grams"],
        "physical_fit_or_weighed_mass_verified": False,
        "parts": [],
    }
    lines = [
        "# PRINT NOW — current compact evidence enclosure",
        "",
        "Use only these current G-code files. No adhesion-test coupons are required for this build.",
        "",
        f"- Material/profile: `{results['_filament']}` / `{results['_process']}`",
        "- Nozzle: **0.6 mm**; layer height: **0.24 mm**",
        f"- Sliced ABS total: **{results['_total_grams']:.3f} g** (Orca filament used, brim included)",
        "- This is not a weighed mass. Physical fit and light sealing remain unverified.",
        "",
        "## Print order and exact files",
        "",
    ]
    for index, name in enumerate(ORDER, 1):
        gcode = HERE / "simple_abs_slice" / name / "plate_1.gcode"
        stl = HERE / "simple_stl" / f"{name}.stl"
        assert gcode.is_file(), f"Missing current G-code: {gcode}"
        assert stl.is_file(), f"Missing current STL: {stl}"
        grams = results[name]["grams"]
        entry = {
            "order": index,
            "part": name,
            "grams_sliced": grams,
            "gcode": str(gcode.relative_to(HERE)).replace("\\", "/"),
            "stl": str(stl.relative_to(HERE)).replace("\\", "/"),
            "gcode_sha256": sha256(gcode),
            "stl_sha256": sha256(stl),
        }
        manifest["parts"].append(entry)
        lines.append(f"{index}. **`{entry['gcode']}`** — {grams:.3f} g")

    total = round(sum(p["grams_sliced"] for p in manifest["parts"]), 3)
    assert abs(total - results["_total_grams"]) < 0.001
    lines += [
        "",
        "## After printing — physical acceptance checks",
        "",
        "1. Weigh each printed part and the complete assembled enclosure; sliced mass is only an estimate.",
        "2. Fit the lid lip and both clips without forcing. Measure engagement and note any crack or warp.",
        "3. Confirm the measured switch bodies (21 × 6 × 10 mm) and 3 mm terminals seat in the towers,",
        "   and that each lever actuates its own independent corner input.",
        "4. Verify the 20 × 5 × 2 mm magnet pocket and reed closure at the modelled 1.2 mm gap.",
        "5. Fit the measured 31 × 14 mm LDR module and verify the USB-C plug reaches the receptacle.",
        "6. Close the box and inspect the lid seam, LED holes and USB inlet for light leaks before",
        "   recording final LDR dark/bright calibration values.",
        "",
        "Full SHA-256 hashes are in `PRINT_MANIFEST.json`.",
        "",
    ]
    (HERE / "PRINT_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (HERE / "PRINT_NOW.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote PRINT_NOW.md and PRINT_MANIFEST.json for {len(ORDER)} parts, {total:.3f} g")


if __name__ == "__main__":
    main()
