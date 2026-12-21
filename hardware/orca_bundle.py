"""Prepare a self-contained Orca datadir that contains the DFIS lightweight presets.

Orca's CLI resolves --load-settings values as presets inside the loaded bundle, so the
preset files must live under <datadir>/user/default/<kind>/ and inherit names that also
exist in that bundle. This copies the live bundle, then adds three DFIS presets.
"""
from pathlib import Path
import json
import os
import shutil
import tempfile

# Machine-specific locations, overridable by environment variable so the script
# works on any Windows account (Orca's roaming preset store and a scratch dir).
ROAMING = Path(os.environ.get("ORCA_ROAMING",
                              Path.home() / "AppData" / "Roaming" / "OrcaSlicer"))
DATADIR = Path(os.environ.get("ORCA_DATADIR",
                              Path(tempfile.gettempdir()) / "dfis_orca_bundle"))
USER_SRC = ROAMING / "user" / "default"

LIGHTWEIGHT = {
    "wall_loops": "2",
    "sparse_infill_density": "5%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "3",
    "bottom_shell_layers": "3",
    "adaptive_layer_height": "0",
    "enable_support": "0",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_preset(kind, name, parent, overrides):
    data = load(USER_SRC / kind / parent)
    data.pop("different_settings_to_system", None)
    data.pop("inherits_group", None)
    data.pop("print_settings_id", None)
    data.pop("filament_settings_id", None)
    data.pop("machine_settings_id", None)
    data.update(overrides)
    data.update({"name": name, "from": "User", "type": kind, "instantiation": "true"})
    path = DATADIR / "user" / "default" / kind / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def write_abs():
    """Sanitize the live ABS presets for CLI use without changing their values."""
    machine = write_preset(
        "machine", "DFIS light machine", "Creality Ender-3 0.6 nozzle - Copy.json", {}
    )
    # Newer Orca user presets can omit type/instantiation, which the CLI needs.
    # Flatten the custom process parent+child verbatim so no inheritance chain
    # remains for the CLI to reject. This does not override any user setting.
    standard = load(USER_SRC / "process" / "abs_standard.json")
    functional = load(USER_SRC / "process" / "abs_functional.json")
    data = {**standard, **functional}
    for key in ("different_settings_to_system", "inherits_group", "print_settings_id",
                "inherits", "type", "instantiation", "from"):
        data.pop(key, None)
    data.update({"name": "abs_functional", "from": "User", "type": "process",
                 "instantiation": "true", "version": "2.3.2.89"})
    process = DATADIR / "user" / "default" / "process" / "abs_functional.json"
    process.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    filament = write_preset("filament", "wol3d ABS", "wol3d ABS.json", {})
    return machine, process, filament


def main():
    if DATADIR.exists():
        shutil.rmtree(DATADIR)
    (DATADIR / "system").mkdir(parents=True)
    for pack in (ROAMING / "system").glob("*.opc"):
        shutil.copy2(pack, DATADIR / "system" / pack.name)
    shutil.copytree(USER_SRC, DATADIR / "user" / "default")

    machine = write_preset(
        "machine", "DFIS light machine", "Creality Ender-3 0.6 nozzle - Copy.json", {}
    )
    process = write_preset(
        "process", "DFIS light process", "functional_pla.json", LIGHTWEIGHT
    )
    filament = write_preset(
        "filament", "DFIS light filament", "Black PLA.json", {"filament_density": ["1.24"]}
    )
    write_abs()
    print(machine)
    print(process)
    print(filament)


if __name__ == "__main__":
    main()
