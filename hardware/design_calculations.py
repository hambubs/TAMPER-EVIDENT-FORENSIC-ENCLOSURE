"""Reproducible electrical and mechanical design checks for 26MSDFR022.

Run with Python 3. All inputs are explicit. Electrical results are idealized
calculations; measured component values and ADC calibration are still required.
Mechanical inputs in custody_vault.scad marked ASSUMED are not measurements.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAD = HERE / "custody_vault_snap.scad"


def scad_number(text: str, name: str) -> float:
    match = re.search(rf"^{re.escape(name)}\s*=\s*([0-9.]+)\s*;", text, re.M)
    if not match:
        raise ValueError(f"Missing scalar parameter {name}")
    return float(match.group(1))


def divider(vin: float, r_top: float, r_bottom: float) -> float:
    """Ideal unloaded divider: Vout = Vin * Rbottom / (Rtop + Rbottom)."""
    if vin < 0 or r_top <= 0 or r_bottom <= 0:
        raise ValueError("Divider inputs must be positive")
    return vin * r_bottom / (r_top + r_bottom)


def parallel(a: float, b: float) -> float:
    if a <= 0 or b <= 0:
        raise ValueError("Resistances must be positive")
    return a * b / (a + b)


def electrical_checks() -> None:
    vcc = 3.3
    r_top = 10_000.0
    r_panel = 22_000.0
    r_eol = 10_000.0

    closed = divider(vcc, r_top, parallel(r_panel, r_eol))
    opened = divider(vcc, r_top, r_panel)
    shorted = 0.0

    # Values calculated from the selected EOLR topology, not sensor measurements.
    assert math.isclose(closed, 1.3444444444, rel_tol=1e-9)
    assert math.isclose(opened, 2.26875, rel_tol=1e-9)
    assert 0 < closed < opened < 2.9

    print("EOLR ideal states (10k top, 22k panel, 10k EOL):")
    print(f"  SHORT/BYPASS : {shorted * 1000:.1f} mV")
    print(f"  CLOSED       : {closed * 1000:.1f} mV")
    print(f"  OPEN/CUT     : {opened * 1000:.1f} mV")
    print("  Proposed initial boundaries: SHORT <=500 mV; CLOSED 500–1900 mV; OPEN >=1900 mV")

    # LDR topology: Vcc -> 2.2k + LDR -> ADC -> 10k -> GND.
    print("\nLDR ideal divider examples (2.2k series limiter, 10k pull-down):")
    for label, r_ldr in (("dark", 1_000_000), ("crack", 50_000),
                         ("room", 5_000), ("bright", 500), ("R=0 limit", 0.001)):
        v = divider(vcc, 2_200 + r_ldr, 10_000)
        print(f"  {label:>10}: Rldr={r_ldr:10.1f} ohm, V={v * 1000:7.1f} mV")
        assert 0 <= v < 2.9  # below the design ceiling, not a claim of ADC linearity

    # LED currents are examples only: actual Vf must be measured or taken from the LED datasheet.
    print("\nLED example currents with 330 ohm at 3.3 V (Vf is an explicit assumption):")
    for colour, vf in (("red", 2.0), ("green", 2.1)):
        current_a = (vcc - vf) / 330
        print(f"  {colour}: Vf={vf:.1f} V assumed -> {current_a * 1000:.2f} mA")
        assert 0 < current_a < 0.010

    # Runtime uses measured quantities; no invented conversion efficiency.
    print("\nBattery runtime model: hours = usable_energy_Wh / average_power_W")
    print("  usable_energy_Wh and average_power_W must be measured; no estimate is asserted here.")


def mechanical_checks() -> None:
    text = SCAD.read_text(encoding="utf-8")
    names = [
        "evidence_x", "evidence_y", "powerbank_y", "powerbank_z", "wall",
        "floor_t", "divider_t", "evidence_clearance", "service_clearance",
        "base_h", "module_clearance", "deck_t", "service_cover_t",
        "service_cover_top_clearance", "lid_overhang", "pcb_corner_cut",
        "esp_x", "esp_y", "adxl_x", "adxl_y", "rtc_x", "rtc_y", "sd_x", "sd_y",
    ]
    v = {name: scad_number(text, name) for name in names}

    inner_x = v["evidence_x"] + 2 * v["evidence_clearance"]
    evidence_inner_y = v["evidence_y"] + 2 * v["evidence_clearance"]
    service_inner_y = v["powerbank_y"] + 2 * v["service_clearance"]
    outer_x = inner_x + 2 * v["wall"]
    outer_y = evidence_inner_y + v["divider_t"] + service_inner_y + 2 * v["wall"]

    assert inner_x > v["evidence_x"]
    assert evidence_inner_y > v["evidence_y"]
    assert service_inner_y > v["powerbank_y"]
    lid_x = outer_x + 2 * v["lid_overhang"]
    lid_y = outer_y + 2 * v["lid_overhang"]
    assert lid_x < 220 and lid_y < 220, "Default exceeds a 220 mm bed; change only after checking your printer"
    service_deck_z = v["floor_t"] + v["powerbank_z"] + 2
    deck_top = service_deck_z + v["deck_t"]
    module_top = deck_top + v["module_clearance"]
    cover_bottom = v["base_h"] - v["service_cover_t"] - v["service_cover_top_clearance"]
    assert module_top < cover_bottom, "Module envelope collides with service cover"
    assert cover_bottom + v["service_cover_top_clearance"] < v["base_h"] + 0.01

    boards = {
        "ESP32-S3": (v["esp_x"], v["esp_y"]),
        "microSD": (v["sd_x"], v["sd_y"]),
        "DS3231": (v["rtc_x"], v["rtc_y"]),
        "ADXL345": (v["adxl_x"], v["adxl_y"]),
    }
    for name, (length, width) in boards.items():
        assert 0 < v["pcb_corner_cut"] <= min(length, width) / 2, name

    print("\nMechanical fit (derived from the current screwless SCAD parameter block):")
    print(f"  Evidence bay clear envelope : {inner_x:.1f} × {evidence_inner_y:.1f} mm")
    print(f"  Service-bay Y clear envelope: {service_inner_y:.1f} mm")
    print(f"  Nominal body footprint      : {outer_x:.1f} × {outer_y:.1f} mm")
    print(f"  Outer lid incl. overhang    : {lid_x:.1f} × {lid_y:.1f} mm")
    print(f"  Nominal base height         : {v['base_h']:.1f} mm")
    print(f"  Service deck top            : {deck_top:.1f} mm")
    print(f"  Module envelope top         : {module_top:.1f} mm")
    print(f"  Service-cover bottom        : {cover_bottom:.1f} mm")
    print(f"  Module/cover free gap       : {cover_bottom - module_top:.1f} mm")
    print(f"  PCB entry relief            : 90°, radius {v['pcb_corner_cut']:.1f} mm")
    print("  STATUS: fit equations pass; clone/evidence/power-bank dimensions remain ASSUMED until measured.")


if __name__ == "__main__":
    electrical_checks()
    mechanical_checks()
    print("\nALL CALCULATION CHECKS PASSED")
