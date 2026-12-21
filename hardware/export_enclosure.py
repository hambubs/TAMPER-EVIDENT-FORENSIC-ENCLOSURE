"""Export the simple evidence enclosure parts with OpenSCAD (no shell quoting drift)."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).parent
SCAD = ROOT / "evidence_box.scad"
OUT = ROOT / "enclosure_stl"
OPENSCAD = Path(r"C:\Program Files\OpenSCAD\openscad.com")
PARTS = (
    "base", "lid", "lid_print",
    "switch_platform", "switch_platform_print",
    "evidence_platform", "evidence_platform_print",
    "reed_holder", "reed_holder_print",
    "evidence_block", "switch_placeholders", "keypad_sticker",
    "bay_modules", "ldr_module_placeholder",
    "collision_lid_base", "collision_swplat_base", "collision_evplat_base",
    "collision_evplat_swplat", "collision_evplat_swplat_pressed",
    "collision_evplat_switches", "collision_evidence_evplat",
    "collision_evidence_base", "collision_evidence_base_pressed",
    "collision_evidence_lid", "collision_switches_base",
    "collision_switches_lid", "collision_evplat_lid",
    "collision_reed_lid", "collision_reed_evidence", "collision_reed_base",
    "collision_ldrmod_swplat_pressed",
)


def main():
    OUT.mkdir(exist_ok=True)
    selected = tuple(sys.argv[1:]) or PARTS
    unknown = set(selected) - set(PARTS)
    if unknown:
        raise SystemExit(f"Unknown parts: {sorted(unknown)}")
    if not sys.argv[1:]:
        for stale in OUT.glob("*.stl"):
            if stale.stem not in PARTS:
                stale.unlink()
                print(f"PRUNE {stale.stem}", flush=True)
    for name in selected:
        target = OUT / f"{name}.stl"
        command = [str(OPENSCAD), "-o", str(target), "-D", f'part="{name}"', str(SCAD)]
        print(f"EXPORT {name}", flush=True)
        target.unlink(missing_ok=True)
        result = subprocess.run(command, capture_output=True, text=True, timeout=600)
        output = (result.stdout or "") + (result.stderr or "")
        empty_collision = (
            name.startswith("collision_")
            and "Current top level object is empty" in output
        )
        if empty_collision:
            target.write_text("solid empty\nendsolid empty\n", encoding="ascii")
        for line in output.splitlines():
            if "WARNING" in line or "ERROR" in line:
                print("  ", line.strip(), flush=True)
        if (result.returncode != 0 and not empty_collision) or not target.exists():
            print(output[-3000:])
            raise SystemExit(f"OpenSCAD failed for {name}")
        print(f"  {target.stat().st_size} bytes", flush=True)


if __name__ == "__main__":
    main()
