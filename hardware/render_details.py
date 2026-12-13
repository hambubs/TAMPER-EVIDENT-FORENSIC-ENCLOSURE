"""Render inspection views of the compact box internals and separate brackets."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
OPENSCAD = r"C:\Program Files\OpenSCAD\openscad.com"
SCAD = str(ROOT / "simple_evidence_box.scad")

VIEWS = (
    ("base", "base_interior.png", "65,0,35,0,0,0,400"),
    ("base", "base_rear.png", "65,0,215,0,0,0,400"),
    ("platform", "platform_detail.png", "55,0,40,0,0,0,300"),
    ("reed_bracket", "reed_bracket_detail.png", "55,0,35,0,0,0,60"),
    ("ldr_tray", "ldr_tray_detail.png", "55,0,35,0,0,0,90"),
)

for part, name, camera in VIEWS:
    command = [
        OPENSCAD, "-o", str(ROOT / name), "-D", f'part="{part}"',
        "--imgsize=1400,1000", f"--camera={camera}", "--viewall", "--autocenter",
        "--colorscheme=Tomorrow", SCAD,
    ]
    print(f"RENDER {part} -> {name}", flush=True)
    subprocess.run(command, check=True, timeout=600)
