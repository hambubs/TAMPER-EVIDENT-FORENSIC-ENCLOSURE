"""Render the simple evidence box assembly and exploded view."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
OPENSCAD = r"C:\Program Files\OpenSCAD\openscad.com"
SCAD = str(ROOT / "simple_evidence_box.scad")
for part, name in (("assembly", "simple_assembly.png"), ("exploded", "simple_exploded.png")):
    command = [
        OPENSCAD,
        "-o", str(ROOT / name),
        "-D", f'part="{part}"',
        "--imgsize=1400,1000", "--viewall", "--autocenter",
        "--colorscheme=Tomorrow",
        SCAD,
    ]
    print(f"RENDER {part}", flush=True)
    subprocess.run(command, check=True, timeout=600)
    print(ROOT / name, flush=True)
