"""Build complete Orca CLI presets from a verified G-code dump plus current user overrides.

The baseline dump supplies inherited keys that Orca's packed .opc does not expose as JSON.
Current user JSONs then replace every key they explicitly own. The lightweight process
overrides are project-specific design trials, UNVERIFIED until sliced and test-printed.
"""
from pathlib import Path
import json
import re

ROOT = Path(__file__).parent
OUT = ROOT / "orca_lightweight"
BASELINE = Path(r"C:\Users\sahil rai\AppData\Local\Temp\opencode\orca_slice_probe_datadir\plate_1.gcode")
ORCA_USER = Path(r"C:\Users\sahil rai\AppData\Roaming\OrcaSlicer\user\default")
SETTING = re.compile(r"^; ([A-Za-z0-9_]+) = ?(.*)$")


def dump_settings():
    values = {}
    for line in BASELINE.read_text(encoding="utf-8", errors="replace").splitlines():
        match = SETTING.match(line)
        if match:
            value = match.group(2)
            if len(value) >= 2 and value[0] == value[-1] == '"':
                value = value[1:-1]
            values[match.group(1)] = value
    return values


def dump_raw():
    """Keep the dump's original quoting so multiline G-code stays valid INI."""
    values = {}
    for line in BASELINE.read_text(encoding="utf-8", errors="replace").splitlines():
        match = SETTING.match(line)
        if match:
            values[match.group(1)] = match.group(2)
    return values


def write_flat_config(raw, overrides, path):
    """Raw config object: no preset metadata, so Orca loads it without name resolution."""
    data = {}
    for key, value in raw.items():
        if key in ("different_settings_to_system", "inherits_group"):
            continue
        if key in overrides:
            continue
        text = value
        if len(text) >= 2 and text[0] == text[-1] == '"':
            text = text[1:-1]
        data[key] = text
    data.update(overrides)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(data)


def user_json(kind, name):
    return json.loads((ORCA_USER / kind / name).read_text(encoding="utf-8-sig"))


def plain(values, name, kind):
    values = dict(values)
    values.update({"name": name, "from": "system", "type": kind, "instantiation": "true"})
    return values


def main():
    OUT.mkdir(exist_ok=True)
    baseline = dump_settings()  # retained for provenance/density checks, not mixed across preset kinds
    machine_user = user_json("machine", "Creality Ender-3 0.6 nozzle - Copy.json")
    process_user = user_json("process", "functional_pla.json")
    filament_user = user_json("filament", "Black PLA.json")

    machine = plain(machine_user, machine_user["inherits"], "machine")

    # Trial recipe: geometry carries the structure; sparse infill is not used to hide a heavy CAD model.
    lightweight = {
        "wall_loops": "2",
        "sparse_infill_density": "5%",
        "sparse_infill_pattern": "gyroid",
        "top_shell_layers": "3",
        "bottom_shell_layers": "3",
        "adaptive_layer_height": "0",
        "enable_support": "0",
    }
    process = plain({**process_user, **lightweight}, process_user["inherits"], "process")
    process["print_compatible_printers"] = machine_user["inherits"]

    # Keep filament typing and inheritance clean; Orca resolves the parent from its vendor pack.
    filament = {key: value if isinstance(value, list) else [value]
                for key, value in filament_user.items()}
    filament.update({"name": filament_user["inherits"], "from": "system", "type": "filament", "instantiation": "true"})

    for data in (machine, process, filament):
        # UI diff metadata is not a slicing input and its G-code encoding is not preset JSON encoding.
        data.pop("different_settings_to_system", None)

    for filename, data in (("machine.json", machine), ("process.json", process), ("filament.json", filament)):
        (OUT / filename).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    flat_overrides = {**lightweight, "filament_density": "1.24"}
    ini_count = write_flat_config(dump_raw(), flat_overrides, OUT / "dfis_flat.json")
    source = {
        "baseline_gcode": str(BASELINE),
        "current_machine": str(ORCA_USER / "machine" / "Creality Ender-3 0.6 nozzle - Copy.json"),
        "current_process": str(ORCA_USER / "process" / "functional_pla.json"),
        "current_filament": str(ORCA_USER / "filament" / "Black PLA.json"),
        "trial_overrides": lightweight,
        "uncertainty": "Trial settings are slicer/print unverified; CLI output is for mass/time estimation, not direct printing.",
    }
    (OUT / "SOURCE.json").write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")
    print(f"Complete presets written to {OUT}")
    print(f"Baseline settings recovered: {len(baseline)}")
    print(f"Flat CLI config lines: {ini_count}")
    print(f"Trial overrides: {lightweight}")


if __name__ == "__main__":
    main()
