"""Render the evidence box views for the README (OpenSCAD PNG export)."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
OPENSCAD = r"C:\Program Files\OpenSCAD\openscad.com"
SCAD = str(ROOT / "evidence_box.scad")

# OpenSCAD camera: eye_x,eye_y,eye_z,center_x,center_y,center_z. The open view
# needs an explicit camera: --viewall centres on the whole box and the tall rim
# hides the platform stack.
OPEN_CAMERA = "--camera=300,-280,400,83,43,26"

VIEWS = (
    ("assembly", "evidence_box_assembly.png", ()),
    ("open_view", "evidence_box_open.png", (OPEN_CAMERA,)),
    ("exploded", "evidence_box_exploded.png", ()),
)

for part, name, extra in VIEWS:
    command = [
        OPENSCAD,
        "-o", str(ROOT / name),
        "-D", f'part="{part}"',
        "--imgsize=1400,1000",
        "--colorscheme=Tomorrow",
        *extra,
        *(() if extra else ("--viewall", "--autocenter")),
        SCAD,
    ]
    print(f"RENDER {part}", flush=True)
    subprocess.run(command, check=True, timeout=600)
    print(ROOT / name, flush=True)
