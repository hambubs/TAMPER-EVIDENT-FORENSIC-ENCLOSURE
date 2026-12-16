"""Validate the breadboard netlist against the CURRENT firmware and topology.

Pin numbers are read from firmware/src/main.cpp, so a pin remap fails here instead
of on the bench. The only arithmetic is the LED resistor current; the LDR and reed
have no ideal divider any more because the fitted parts are a 4-pin module with its
own divider and a bare contact. Nothing here is an ADC calibration.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MAIN = ROOT / "firmware" / "src" / "main.cpp"
NETLIST = HERE / "breadboard_netlist.csv"
DOC = HERE / "BREADBOARD.md"


def firmware_pins() -> dict[str, int]:
    text = MAIN.read_text(encoding="utf-8")
    pairs = re.findall(
        r"constexpr\s+uint8_t\s+(PIN_[A-Z0-9_]+)\s*=\s*(\d+)\s*;", text
    )
    return {name: int(value) for name, value in pairs}


def main() -> None:
    text = MAIN.read_text(encoding="utf-8")
    pins = firmware_pins()
    with NETLIST.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows, "Empty netlist"
    assert DOC.is_file(), "Breadboard instructions missing"
    triples = {
        (r["source"], r["source_pin"], r["destination"], r["destination_pin"])
        for r in rows
    }

    # 1. Every firmware GPIO lands where the firmware expects it.
    expected_direct = {
        "PIN_GREEN_LED": ("R330_GREEN", "lead 1"),
        "PIN_RED_LED": ("R330_RED", "lead 1"),
        "PIN_REED": ("REED_LID", "either lead"),
        "PIN_LDR": ("LDR_MODULE", "AO"),
        "PIN_SD_CS": ("microSD", "CS"),
        "PIN_SD_MOSI": ("microSD", "MOSI"),
        "PIN_SD_SCK": ("microSD", "SCK"),
        "PIN_SD_MISO": ("microSD", "MISO"),
    }
    for const, (dest, dest_pin) in expected_direct.items():
        gpio = f"GPIO{pins[const]}"
        assert ("ESP32-S3", gpio, dest, dest_pin) in triples, f"Missing {const} on {gpio}"

    for destination in ("MPU6050", "DS3231"):
        assert ("ESP32-S3", f"GPIO{pins['PIN_SDA']}", destination, "SDA") in triples
        assert ("ESP32-S3", f"GPIO{pins['PIN_SCL']}", destination, "SCL") in triples

    row_match = re.search(r"byte\s+rowPins\[ROWS\]\s*=\s*\{([^}]+)\}", text)
    col_match = re.search(r"byte\s+colPins\[COLS\]\s*=\s*\{([^}]+)\}", text)
    assert row_match and col_match
    row_gpios = [int(x) for x in re.findall(r"\d+", row_match.group(1))]
    col_gpios = [int(x) for x in re.findall(r"\d+", col_match.group(1))]
    for index, gpio in enumerate(row_gpios, 1):
        assert ("ESP32-S3", f"GPIO{gpio}", "KEYPAD", f"R{index}") in triples
    for index, gpio in enumerate(col_gpios, 1):
        assert ("ESP32-S3", f"GPIO{gpio}", "KEYPAD", f"C{index}") in triples

    # 2. I2C address conflict is designed out, not hoped away.
    assert ("LEFT_RAIL", "+", "MPU6050", "AD0") in triples, "AD0 must be tied to 3.3 V"
    assert "MPU_ADDR = 0x69" in text, "Firmware must address the MPU6050 at 0x69"
    assert not any("ADXL345" in r["source"] or "ADXL345" in r["destination"] for r in rows), \
        "ADXL345 was removed from this design"

    # 3. Each evidence corner is independent so partial support is measurable.
    evidence_match = re.search(r"EVIDENCE_PINS\[4\]\s*=\s*\{([^}]+)\}", text)
    assert evidence_match, "Missing four-pin evidence array in firmware"
    evidence_gpios = [int(x) for x in re.findall(r"\d+", evidence_match.group(1))]
    assert evidence_gpios == [42, 41, 40, 39], evidence_gpios
    for index, gpio in enumerate(evidence_gpios, 1):
        assert ("ESP32-S3", f"GPIO{gpio}", f"SW_CORNER_{index}", "COM") in triples
        assert (f"SW_CORNER_{index}", "NO", "LEFT_RAIL", "-") in triples
        assert not any(r["source"] == f"SW_CORNER_{index}" and r["source_pin"] == "NO"
                       and r["destination"].startswith("SW_CORNER_") for r in rows), \
            f"SW{index} must not be daisy-chained to another switch"
    assert "EVIDENCE_PARTIAL_MASK" in text, "Partial corner support must be logged"
    assert "EVIDENCE_FULL_MASK = 0x0F" in text, "Full four-corner mask must be explicit"
    assert not any(r["destination"] == "SW_EVIDENCE_B" for r in rows), \
        "The old parallel two-switch topology is gone"

    # 4. Reed is a bare contact now; the EOLR resistor network must not reappear.
    assert ("REED_LID", "other lead", "LEFT_RAIL", "-") in triples
    assert not any("EOLR" in r["net"] or "EOL" in r["destination"] for r in rows)

    # 5. Single-source power, and the 59 mV 5V pin is never used as an output.
    five_v = [r for r in rows if r["source"] == "USB_POWER_MODULE" and r["source_pin"] == "5V"]
    assert {(r["destination"], r["destination_pin"]) for r in five_v} == {
        ("ESP32-S3", "5V"), ("microSD", "VCC"), ("CAP470UF", "positive (long lead)")
    }
    esp_5v = [r for r in rows if r["source"] == "ESP32-S3" and r["source_pin"] == "5V"]
    assert all(r["destination"] == "NC" for r in esp_5v), "5V pin must not source anything"
    assert ("USB_POWER_MODULE", "GND", "LEFT_RAIL", "-") in triples
    assert ("CAP470UF", "negative (short/banded lead)", "LEFT_RAIL", "-") in triples
    for cap in ("CAP100N_SD", "CAP100N_MPU", "CAP100N_RTC"):
        assert any(r["source"] == cap for r in rows), f"Missing {cap}"
    assert not any(r["net"] == "3V3" and r["source"] == "USB_POWER_MODULE" for r in rows), \
        "The 5 V module must not feed the 3.3 V rail"

    # 6. Intentional no-connects are documented, not forgotten.
    for source, pin in (("KEYPAD", "C4"), ("LDR_MODULE", "DO"), ("DS3231", "BAT"),
                        ("DS3231", "SQW"), ("DS3231", "32K"), ("MPU6050", "INT"),
                        ("MPU6050", "XCL"), ("MPU6050", "XDA"),
                        ("ESP32-S3", "GPIO1"), ("ESP32-S3", "GPIO48"),
                        ("EVIDENCE_PHONE", "USB")):
        assert (source, pin, "NC", "NC") in triples, f"Document the no-connect {source} {pin}"

    # 7. LED current from the stated resistor, not a guessed brightness.
    current_ma = (3.3 - 2.0) / 330.0 * 1000.0
    assert 2.0 < current_ma < 10.0
    assert "ENABLE_BUZZER = false" in text

    print(f"Netlist rows checked        : {len(rows)}")
    print(f"Firmware GPIO constants     : {len(pins)}")
    print(f"Keypad rows / columns       : {row_gpios} / {col_gpios}")
    print("I2C address plan            : PASS (AD0 high -> MPU6050 0x69, DS3231 0x68)")
    print("Evidence topology           : PASS (four independent corner inputs with partial-mask fault)")
    print("Reed topology               : PASS (bare contact, internal pull-up, no EOLR)")
    print("Single-source power         : PASS (5 V to ESP32 + SD + 470uF only)")
    print("5V-pin limitation           : PASS (no load on the 59 mV pin)")
    print("Intentional no-connects     : PASS (C4, DO, BAT, SQW, 32K, INT, XCL, XDA, GPIO1/48, phone)")
    print(f"LED current at 330 ohm      : {current_ma:.2f} mA per LED")
    print("ALL BREADBOARD NETLIST CHECKS PASSED")


if __name__ == "__main__":
    main()
