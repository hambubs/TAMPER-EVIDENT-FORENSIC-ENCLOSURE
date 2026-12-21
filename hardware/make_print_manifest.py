"""Create the exact current print manifest from the accepted ABS slice results."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "simple_abs_slice_results.json"
COUPON_RESULTS = HERE / "simple_coupon_slice_results.json"
ORDER = ("base", "platform_print", "lid_print", "keypad_backer",
         "keypad_bezel", "reed_bracket_print", "ldr_tray_print")
COUPON_ORDER = ("coupon_base", "coupon_lid_print")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def part_entry(name: str, grams: float, order: int) -> dict:
    gcode = HERE / "simple_abs_slice" / name / "plate_1.gcode"
    stl = HERE / "simple_stl" / f"{name}.stl"
    assert gcode.is_file(), f"Missing current G-code: {gcode}"
    assert stl.is_file(), f"Missing current STL: {stl}"
    return {
        "order": order,
        "part": name,
        "grams_sliced": grams,
        "gcode": str(gcode.relative_to(HERE)).replace("\\", "/"),
        "stl": str(stl.relative_to(HERE)).replace("\\", "/"),
        "gcode_sha256": sha256(gcode),
        "stl_sha256": sha256(stl),
    }


def main() -> None:
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    coupon_results = json.loads(COUPON_RESULTS.read_text(encoding="utf-8"))
    manifest = {
        "design": "simple_evidence_box.scad",
        "process": results["_process"],
        "filament": results["_filament"],
        "nozzle_mm": 0.6,
        "layer_height_mm": 0.24,
        "sliced_total_grams_including_brim": results["_total_grams"],
        "sliced_coupon_total_grams_including_brim_excluded_from_box_mass":
            coupon_results["_total_grams"],
        "physical_fit_or_weighed_mass_verified": False,
        "parts": [],
        "coupon_parts": [],
    }
    lines = [
        "# PRINT NOW — current compact evidence enclosure",
        "",
        "Use only these current G-code files. **Print the interface coupon first**; the",
        "full enclosure is not a fit or latch-strength test.",
        "",
        f"- Material/profile: `{results['_filament']}` / `{results['_process']}`",
        "- Nozzle: **0.6 mm**; layer height: **0.24 mm**",
        f"- Sliced ABS enclosure total: **{results['_total_grams']:.3f} g** (brim included)",
        f"- Interface coupon total: **{coupon_results['_total_grams']:.3f} g** (excluded from enclosure mass)",
        "- These are slicer estimates, not weighed masses. Physical fit and light sealing remain unverified.",
        "",
        "## 1. Interface coupon — print and test first",
        "",
    ]

    for index, name in enumerate(COUPON_ORDER, 1):
        entry = part_entry(name, coupon_results[name]["grams"], index)
        manifest["coupon_parts"].append(entry)
        lines.append(f"{index}. **`{entry['gcode']}`** — {entry['grams_sliced']:.3f} g")

    lines += [
        "",
        "Before printing the enclosure, verify the coupon lid seats, the clip catches the",
        "rib without forcing, the USB opening admits the actual plug, and repeated latch",
        "cycles produce no root crack or delamination.",
        "",
        "## 2. Enclosure — print only after the coupon passes",
        "",
    ]
    for index, name in enumerate(ORDER, 1):
        entry = part_entry(name, results[name]["grams"], index)
        manifest["parts"].append(entry)
        lines.append(f"{index}. **`{entry['gcode']}`** — {entry['grams_sliced']:.3f} g")

    total = round(sum(part["grams_sliced"] for part in manifest["parts"]), 3)
    coupon_total = round(sum(part["grams_sliced"] for part in manifest["coupon_parts"]), 3)
    assert abs(total - results["_total_grams"]) < 0.001
    assert abs(coupon_total - coupon_results["_total_grams"]) < 0.001

    deck_results = HERE / "simple_wiring_platform_slice_results.json"
    if deck_results.is_file():
        deck = json.loads(deck_results.read_text(encoding="utf-8"))
        deck_g = deck["electronics_platform_print"]["grams"]
        manifest["optional_parts_excluded_from_box_mass"] = [
            part_entry("electronics_platform_print", deck_g, 1)]
        lines += [
            "",
            "### Optional, not required for the enclosure",
            "",
            f"**`simple_abs_slice/electronics_platform_print/plate_1.gcode`** — "
            f"{deck_g:.3f} g loose wiring deck, **excluded** from the {total:.3f} g total.",
            "",
        ]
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
        "Full SHA-256 hashes are in `PRINT_MANIFEST.json`",
        "",
    ]
    (HERE / "PRINT_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (HERE / "PRINT_NOW.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote PRINT_NOW.md and PRINT_MANIFEST.json for {len(ORDER)} enclosure parts "
          f"({total:.3f} g) and {len(COUPON_ORDER)} coupon parts ({coupon_total:.3f} g)")


if __name__ == "__main__":
    main()
