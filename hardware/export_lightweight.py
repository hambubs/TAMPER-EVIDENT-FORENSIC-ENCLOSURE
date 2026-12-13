"""Export lightweight enclosure STLs with OpenSCAD, avoiding shell quoting drift."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).parent
SCAD = ROOT / "custody_vault_light.scad"
OUT = ROOT / "light_stl"
OPENSCAD = Path(r"C:\Program Files\OpenSCAD\openscad.com")
PARTS = (
    "base", "outer_lid", "service_deck", "service_cover", "evidence_tray",
    "twist_latch", "fit_coupon", "shrink_coupon", "collision_lid_base", "collision_cover_lid",
    "collision_swivel_lid", "collision_latch_base", "collision_tray_base",
    "collision_deck_base", "collision_cover_base", "retention_lid_lift",
)


def main():
    OUT.mkdir(exist_ok=True)
    selected = tuple(sys.argv[1:]) or PARTS
    unknown = set(selected) - set(PARTS)
    if unknown:
        raise SystemExit(f"Unknown parts: {sorted(unknown)}")
    for name in selected:
        target = OUT / f"{name}.stl"
        command = [str(OPENSCAD), "-o", str(target), "-D", f'part="{name}"', str(SCAD)]
        print(f"EXPORT {name}", flush=True)
        target.unlink(missing_ok=True)
        result = subprocess.run(command, capture_output=True, text=True, timeout=60)
        output = (result.stdout or "") + (result.stderr or "")
        if output.strip():
            print(output.strip())
        empty_collision = name.startswith("collision_") and "Current top level object is empty" in output
        if empty_collision:
            target.write_text("solid empty\nendsolid empty\n", encoding="ascii")
        if (result.returncode != 0 and not empty_collision) or not target.exists():
            raise SystemExit(f"Export failed: {name}")


if __name__ == "__main__":
    main()
