"""Render the lightweight assembly without shell-dependent OpenSCAD quoting."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
command = [
    r"C:\Program Files\OpenSCAD\openscad.com",
    "-o", str(ROOT / "light_assembly.png"),
    "-D", 'part="assembly"',
    "--imgsize=1200,900", "--viewall", "--autocenter",
    str(ROOT / "custody_vault_light.scad"),
]
subprocess.run(command, check=True, timeout=60)
print(ROOT / "light_assembly.png")
