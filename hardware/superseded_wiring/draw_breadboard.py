"""Draw the single-rail breadboard arrangement and connection schematic.

The GPIO labels are extracted from the same firmware checked by
breadboard_checks.py. These are documentation diagrams, not clone-specific
header-order drawings: always follow the module silkscreen.
"""
from pathlib import Path
import re

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

HERE = Path(__file__).resolve().parent
MAIN = HERE.parent / "firmware" / "src" / "main.cpp"
TEXT = MAIN.read_text(encoding="utf-8")
PINS = {
    name: int(value)
    for name, value in re.findall(
        r"constexpr\s+uint8_t\s+(PIN_[A-Z0-9_]+)\s*=\s*(\d+)\s*;", TEXT
    )
}

C = {
    "3v3": "#d62728", "gnd": "#222222", "i2c": "#9467bd",
    "spi": "#1f77b4", "key": "#2ca02c", "analog": "#ff7f0e",
    "int": "#8c564b", "five": "#e377c2", "board": "#dbe9f6",
    "module": "#fff2cc", "unused": "#d9d9d9", "paper": "#ffffff",
}


def box(ax, xy, w, h, title, lines=(), fc="white", ec="#333333", size=9):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08",
        linewidth=1.4, edgecolor=ec, facecolor=fc, zorder=3,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h - 0.25, title, ha="center", va="top",
            fontsize=size + 1, fontweight="bold", zorder=4)
    if lines:
        ax.text(x + 0.18, y + h - 0.65, "\n".join(lines), ha="left", va="top",
                fontsize=size, family="monospace", linespacing=1.4, zorder=4)
    return patch


def label(ax, x, y, text, color="#222222", size=9, **kwargs):
    ax.text(x, y, text, color=color, fontsize=size, family="monospace", **kwargs)


def layout() -> None:
    fig, ax = plt.subplots(figsize=(16, 13))
    ax.set_xlim(0, 20)
    ax.set_ylim(0, 16)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.set_title("26MSDFR022 — one power-rail pair; all modules above ESP32-S3",
                 fontsize=18, fontweight="bold", pad=16)

    # Terminal area and central groove.
    ax.add_patch(Rectangle((4.6, 2.1), 8.3, 12.7, facecolor="#f8f8f8",
                           edgecolor="#555555", linewidth=2))
    for x in [6.1, 6.6, 7.1, 7.6, 9.4, 9.9, 10.4, 10.9]:
        for y in [2.6 + i * 0.42 for i in range(28)]:
            ax.add_patch(plt.Circle((x, y), 0.035, color="#aaaaaa", zorder=1))
    ax.add_patch(Rectangle((8.38, 2.1), 0.72, 12.7, facecolor="#e3e3e3",
                           edgecolor="none", zorder=2))
    label(ax, 8.74, 14.45, "CENTRE GROOVE", ha="center", size=8)

    # Only the left rails carry power.
    ax.plot([3.75, 3.75], [2.2, 14.6], color=C["3v3"], linewidth=4)
    ax.plot([4.2, 4.2], [2.2, 14.6], color=C["gnd"], linewidth=4)
    label(ax, 3.75, 14.85, "+  3V3", color=C["3v3"], ha="center", fontweight="bold")
    label(ax, 4.2, 14.45, "−  GND", color=C["gnd"], ha="center", fontweight="bold")
    ax.plot([13.45, 13.45], [2.2, 14.6], color=C["unused"], linewidth=4)
    ax.plot([13.9, 13.9], [2.2, 14.6], color=C["unused"], linewidth=4)
    label(ax, 13.68, 14.85, "RIGHT RAILS: NC", color="#777777", ha="center", fontweight="bold")

    box(ax, (5.0, 10.8), 3.0, 2.5, "ADXL345", ["VCC→3V3  GND→GND", "SCL→9    SDA→8", "CS→3V3   SDO→GND", "INT1→1   INT2→NC"], C["module"])
    box(ax, (9.5, 10.8), 3.0, 2.5, "microSD", ["VCC→5V direct", "GND→GND", "MISO→13 MOSI→11", "SCK→12   CS→10"], C["module"])
    box(ax, (5.0, 7.6), 3.0, 2.4, "DS3231", ["VCC→3V3 GND→GND", "SCL→9    SDA→8", "SQW/32K→NC", "NO CR2032"], C["module"])
    box(ax, (9.5, 7.1), 3.0, 3.0, "ANalog / indicators", ["E node: EOLR→GPIO5", "L node: LDR→GPIO6", "green: 4→330Ω→LED", "red: 47→330Ω→LED", "evidence SW: 7→COM", "NO→GND; NC unused"], "#fce4d6", size=8)
    box(ax, (5.25, 2.65), 7.0, 3.55, "ESP32-S3 DevKitC-1-class board",
        ["USB sockets toward you ↓", "3V3→left + rail     GND→left − rail", "5V→microSD VCC only", "Use GPIO labels on both factory headers", "GPIO48 and keypad C4: NC"], C["board"], size=9)

    # Keypad and contacts live off-board, with short labelled harnesses.
    box(ax, (0.25, 7.2), 2.8, 3.5, "KEYPAD", ["R1..R4", "→14,15,16,17", "C1,C2,C3", "→2,18,21", "C4→NC"], "#e2f0d9", size=8)
    box(ax, (0.25, 3.1), 2.8, 3.2, "TAMPER LOOP", ["Node E→reed", "→service COM/NO", "→10kΩ EOL→GND", "evidence SW", "uses COM + NO"], "#fff2cc", size=8)

    # Power jumpers shown explicitly; right side remains empty.
    ax.annotate("", xy=(3.75, 4.0), xytext=(5.25, 4.0),
                arrowprops=dict(arrowstyle="-", color=C["3v3"], lw=3))
    ax.annotate("", xy=(4.2, 3.55), xytext=(5.25, 3.55),
                arrowprops=dict(arrowstyle="-", color=C["gnd"], lw=3))
    ax.annotate("", xy=(9.5, 11.2), xytext=(11.8, 6.2),
                arrowprops=dict(arrowstyle="->", color=C["five"], lw=2.4,
                                connectionstyle="arc3,rad=-0.22"))
    label(ax, 13.0, 8.7, "5V direct to SD only", color=C["five"], size=8, rotation=90, ha="center")

    box(ax, (15.0, 10.4), 4.55, 4.2, "BREADBOARD RULES",
        ["1. Power off while wiring.", "2. Left rails only: + = 3V3, − = GND.", "3. Right rails completely unused.", "4. Follow module pin silkscreen.", "5. Check split rails with meter.", "6. Modules above; USB accessible below."], "#eef5ea", size=9)
    box(ax, (15.0, 5.6), 4.55, 4.1, "SHARED BUSES",
        ["I2C: GPIO8 = SDA", "      GPIO9 = SCL", "ADXL345 + DS3231 share both.", "", "SPI: 13=MISO  11=MOSI", "     12=SCK   10=CS", "microSD is the only SPI device."], "#e8f1fa", size=9)
    box(ax, (15.0, 1.8), 4.55, 3.1, "DO NOT GUESS",
        ["Keypad ribbon order → meter", "Switch COM/NO → meter", "SD regulator/shifter → inspect", "CR2032 charging → leave cell out"], "#fde9e7", size=9)

    label(ax, 10, 0.85, "Diagram shows functional placement, not a clone-specific physical pin order. Full netlist: breadboard_netlist.csv",
          ha="center", size=9, color="#555555")
    fig.tight_layout()
    fig.savefig(HERE / "breadboard_layout.svg", bbox_inches="tight")
    fig.savefig(HERE / "breadboard_layout.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def schematic() -> None:
    fig, ax = plt.subplots(figsize=(18, 13))
    ax.set_xlim(0, 22)
    ax.set_ylim(0, 16)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.set_title("26MSDFR022 — exact breadboard connection schematic",
                 fontsize=19, fontweight="bold", pad=16)

    box(ax, (0.4, 11.4), 6.6, 3.9, "POWER — ONE RAIL PAIR",
        ["ESP32 3V3 ───── left + rail (3.3 V)", "ESP32 GND ───── left − rail (GND)", "ESP32 5V  ───── microSD VCC only", "right + / − rails ─ not connected", "ADXL345 + DS3231 VCC = 3.3 V", "all modules share GND"], "#fdeeee", size=10)
    box(ax, (7.6, 11.4), 6.6, 3.9, "I²C — ADXL345 + DS3231",
        ["GPIO8 SDA ──┬── ADXL345 SDA", "           └── DS3231 SDA", "GPIO9 SCL ──┬── ADXL345 SCL", "           └── DS3231 SCL", "ADXL CS→3V3; SDO→GND; INT1→GPIO1", "ADXL INT2 + RTC SQW/32K = NC"], "#f1e8f7", size=10)
    box(ax, (14.8, 11.4), 6.6, 3.9, "SPI — microSD",
        ["GPIO13 ───── MISO", "GPIO11 ───── MOSI", "GPIO12 ───── SCK", "GPIO10 ───── CS", "5V ──────── VCC (verified HW-125 type)", "GND ─────── GND"], "#e8f1fa", size=10)

    box(ax, (0.4, 6.5), 6.6, 4.1, "KEYPAD — 7 CONDUCTORS",
        ["R1 → GPIO14       C1 → GPIO2", "R2 → GPIO15       C2 → GPIO18", "R3 → GPIO16       C3 → GPIO21", "R4 → GPIO17       C4 → NC", "", "Identify R/C conductors by continuity;", "do not assume membrane ribbon order."], "#e8f4e4", size=10)
    box(ax, (7.6, 6.5), 6.6, 4.1, "LEDS + EVIDENCE SWITCH",
        ["GPIO4  →330Ω→ green anode; cathode→GND", "GPIO47 →330Ω→ red anode;   cathode→GND", "GPIO48 → NC (buzzer disabled)", "", "GPIO7 → evidence SW COM", "GND   → evidence SW NO; NC unused", "pressed/seated = GPIO7 LOW"], "#fff4df", size=10)

    # EOLR schematic is drawn as a real branch network.
    box(ax, (14.8, 5.3), 6.6, 5.3, "SUPERVISED EOLR LOOP", (), "#fff4df")
    label(ax, 15.3, 9.25, "3V3 ──10kΩ──┬──────────── GPIO5 (Node E)", size=10)
    label(ax, 15.3, 8.55, "             ├──22kΩ panel──────── GND", size=10)
    label(ax, 15.3, 7.85, "             └──outer reed──service COM/NO", size=10)
    label(ax, 15.3, 7.15, "                                  └──10kΩ EOL──GND", size=10)
    label(ax, 15.3, 6.25, "Ideal: short=0mV; closed=1344.4mV; open=2268.8mV", size=8, color="#9a4c00")
    label(ax, 15.3, 5.72, "Calculated values; measure actual ADC states.", size=8, color="#9a4c00")

    box(ax, (0.4, 1.2), 6.6, 4.1, "LDR DIVIDER",
        ["3V3 ──2.2kΩ──LDR──┬──── GPIO6 (Node L)", "                    └────10kΩ────GND", "", "LDR is non-polarized.", "Use a separate terminal row for Node L.", "Calibrate light/dark readings on the bench."], "#fff4df", size=10)
    box(ax, (7.6, 1.2), 6.6, 4.1, "INTENTIONAL NO-CONNECTS",
        ["keypad C4 (A/B/C/D column)", "ADXL345 INT2", "DS3231 SQW and 32K", "GPIO48 / buzzer", "both microswitch NC terminals", "right power rails", "CR2032 during breadboard testing"], "#eeeeee", size=10)
    box(ax, (14.8, 1.2), 6.6, 3.1, "BEFORE USB POWER",
        ["No 3V3–GND or 5V–GND short.", "No 5V connection to any GPIO/sensor.", "MISO/MOSI not swapped; both switches COM+NO.", "SD type, keypad order and switch pins verified."], "#fde9e7", size=9)

    label(ax, 11, 0.4, "Sources: firmware/src/main.cpp pin map; WIRING.md; design_calculations.py ideal divider equations. Physical clones still require meter inspection.",
          ha="center", size=9, color="#555555")
    fig.tight_layout()
    fig.savefig(HERE / "breadboard_schematic.svg", bbox_inches="tight")
    fig.savefig(HERE / "breadboard_schematic.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    layout()
    schematic()
    print("Wrote breadboard_layout.svg/.png and breadboard_schematic.svg/.png")
