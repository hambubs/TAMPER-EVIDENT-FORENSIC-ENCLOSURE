"""Export the simple evidence box parts with OpenSCAD, avoiding shell quoting drift."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).parent
SCAD = ROOT / "simple_evidence_box.scad"
OUT = ROOT / "simple_stl"
OPENSCAD = Path(r"C:\Program Files\OpenSCAD\openscad.com")
PARTS = (
    "base", "lid", "lid_print", "keypad_backer", "keypad_bezel", "platform",
    "platform_print", "electronics_platform", "electronics_platform_print",
    "reed_bracket_print", "ldr_tray_print",
    "evidence_block", "coupon_base", "coupon_lid", "coupon_lid_print",
    "collision_lid_base", "collision_platform_base",
    "collision_platform_lid", "collision_backer_tunnel",
    "collision_evidence_base", "collision_evidence_lid",
    "collision_evidence_platform", "collision_coupon",
    "collision_reed_lid", "collision_reed_evidence",
    "collision_ldr_lid", "collision_ldr_evidence",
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
        result = subprocess.run(command, capture_output=True, text=True, timeout=600)
        output = (result.stdout or "") + (result.stderr or "")
        if output.strip():
            print(output.strip()[-2000:])
        empty_collision = (
            name.startswith("collision_")
            and "Current top level object is empty" in output
        )
        if empty_collision:
            target.write_text("solid empty\nendsolid empty\n", encoding="ascii")
        if (result.returncode != 0 and not empty_collision) or not target.exists():
            raise SystemExit(f"OpenSCAD failed for {name}")
        print(f"  {target.stat().st_size} bytes", flush=True)


if __name__ == "__main__":
    main()
