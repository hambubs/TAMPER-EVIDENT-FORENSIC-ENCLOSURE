"""Draw explicit resistor, capacitor, LED and sensor schematic for the breadboard."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

HERE = Path(__file__).resolve().parent
fig, ax = plt.subplots(figsize=(18, 14))
ax.set_xlim(0, 18)
ax.set_ylim(0, 14)
ax.axis("off")
fig.patch.set_facecolor("white")
ax.set_title("26MSDFR022 — breadboard component schematic (resistors and capacitors explicit)", fontsize=18, fontweight="bold")


def panel(x, y, w, h, title):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", facecolor="#fbfbfb", edgecolor="#555555", linewidth=1.5))
    ax.text(x + w / 2, y + h - 0.25, title, ha="center", va="top", fontsize=13, fontweight="bold")


def box(x, y, w, h, title, lines=(), fc="#fff2cc"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03", facecolor=fc, edgecolor="#333333", linewidth=1.2))
    ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="top", fontsize=9.5, fontweight="bold")
    if lines:
        ax.text(x + 0.12, y + h - 0.52, "\n".join(lines), ha="left", va="top", fontsize=7.8, family="monospace", linespacing=1.25)


def line(x1, y1, x2, y2, color="#222222", lw=1.8):
    ax.plot([x1, x2], [y1, y2], color=color, lw=lw, solid_capstyle="round")


def ground(x, y, label="GND"):
    line(x, y, x, y - 0.22)
    line(x - 0.24, y - 0.22, x + 0.24, y - 0.22, lw=2.2)
    line(x - 0.14, y - 0.34, x + 0.14, y - 0.34, lw=2.2)
    line(x - 0.05, y - 0.46, x + 0.05, y - 0.46, lw=2.2)
    ax.text(x + 0.12, y - 0.25, label, fontsize=8, family="monospace")


def resistor_h(x, y, w, value):
    lead = w * 0.25
    zig = w * 0.50
    n = 6
    pts = [(x, y), (x + lead, y)]
    for i in range(n + 1):
        xx = x + lead + zig * i / n
        yy = y + (0.10 if i % 2 else -0.10)
        pts.append((xx, yy))
    pts += [(x + lead + zig, y), (x + w, y)]
    ax.plot(*zip(*pts), color="#222222", lw=1.8)
    ax.text(x + w / 2, y + 0.24, value, ha="center", fontsize=9, fontweight="bold")


def resistor_v(x, y, h, value):
    lead = h * 0.25
    zig = h * 0.50
    n = 6
    pts = [(x, y), (x, y - lead)]
    for i in range(n + 1):
        yy = y - lead - zig * i / n
        xx = x + (0.10 if i % 2 else -0.10)
        pts.append((xx, yy))
    pts += [(x, y - lead - zig), (x, y - h)]
    ax.plot(*zip(*pts), color="#222222", lw=1.8)
    ax.text(x + 0.16, y - h / 2, value, ha="left", va="center", fontsize=9, fontweight="bold")


def capacitor_v(x, y, h, value, polarized=False):
    lead = h * 0.30
    gap = 0.18
    line(x, y, x, y - lead)
    line(x - 0.28, y - lead, x + 0.28, y - lead, lw=2.4)
    line(x - 0.28, y - lead - gap, x + 0.28, y - lead - gap, lw=2.4)
    line(x, y - lead - gap, x, y - h)
    if polarized:
        ax.plot(x + 0.10, y - lead - 0.04, x + 0.10, y - lead - 0.14, color="#222222", lw=2)
    if polarized:
        ax.text(x + 0.13, y - lead - gap / 2, value, ha="left", va="center", fontsize=8.2, fontweight="bold", rotation=90)
    else:
        ax.text(x + 0.16, y - lead - gap / 2, value, ha="left", va="center", fontsize=8.5, fontweight="bold")


def led(x, y, color, label_text):
    # Horizontal LED: anode at left, cathode at right.
    line(x, y, x + 0.22, y)
    tri = Polygon([[x + 0.22, y - 0.18], [x + 0.22, y + 0.18], [x + 0.62, y]], closed=True, facecolor=color, edgecolor="#222222", lw=1.3)
    ax.add_patch(tri)
    line(x + 0.62, y, x + 0.95, y)
    line(x + 0.79, y - 0.12, x + 0.95, y + 0.12, lw=1.5)
    line(x + 0.79, y + 0.12, x + 0.95, y - 0.12, lw=1.5)
    ax.text(x + 0.45, y + 0.27, label_text, ha="center", fontsize=8.5, fontweight="bold")


# 1) Power and capacitors
panel(0.4, 7.3, 8.5, 6.1, "POWER, SD AND DECOUPLING")
box(0.9, 10.4, 2.4, 1.5, "ESP32-S3", ["5V", "3V3", "GND"], "#dbe9f6")
box(6.1, 10.4, 2.2, 1.5, "microSD", ["VCC", "GND", "MISO/MOSI/SCK/CS"], "#fff2cc")
line(3.3, 11.35, 6.1, 11.35)
ax.text(4.65, 11.52, "5 V branch", ha="center", fontsize=9)
capacitor_v(4.25, 11.35, 1.45, "470 µF electrolytic", True)
ax.text(4.42, 10.78, "+ at 5 V; − at GND", fontsize=7.5, color="#9a3d00")
capacitor_v(5.65, 11.35, 1.45, "100 nF ceramic")
line(6.1, 9.90, 8.0, 9.90)
ground(4.25, 9.90)
ground(5.65, 9.90)
line(6.8, 9.90, 6.8, 10.4)
box(0.9, 8.0, 2.35, 1.55, "ADXL345", ["VCC / GND", "SDA→8  SCL→9"], "#fff2cc")
box(3.55, 8.0, 2.35, 1.55, "DS3231", ["VCC / GND", "SDA→8  SCL→9"], "#fff2cc")
capacitor_v(2.05, 8.0, 1.05, "100 nF")
capacitor_v(4.70, 8.0, 1.05, "100 nF")
ground(2.05, 6.95)
ground(4.70, 6.95)
ax.text(6.25, 8.55, "100 nF ceramics are local\nand non-polar. Fit if the module\ndoes not already have local decoupling.", fontsize=8, va="center")

# 2) EOLR
panel(9.2, 7.3, 8.4, 6.1, "SUPERVISED EOLR — RESISTORS EXPLICIT")
ax.text(9.55, 12.65, "3.3 V", fontsize=9, family="monospace")
line(9.95, 12.5, 10.35, 12.5)
resistor_h(10.35, 12.5, 1.35, "10 kΩ")
line(11.70, 12.5, 13.0, 12.5)
ax.text(12.15, 12.72, "Node E", ha="center", fontsize=8)
line(13.0, 12.5, 16.95, 12.5)
ax.text(16.95, 12.72, "→ GPIO5", fontsize=9, family="monospace")
line(12.15, 12.5, 12.15, 11.95)
resistor_v(12.15, 11.95, 1.45, "22 kΩ")
ground(12.15, 10.50)
line(13.0, 12.5, 13.0, 11.5)
box(12.58, 10.95, 0.85, 0.55, "reed", (), "#fce4d6")
box(13.8, 10.95, 1.15, 0.55, "SW COM/NO", (), "#fce4d6")
line(13.43, 11.22, 13.8, 11.22)
line(13.0, 11.22, 12.58, 11.22)
line(14.95, 11.22, 15.35, 11.22)
resistor_v(15.35, 11.22, 1.35, "10 kΩ EOL")
ground(15.35, 9.87)
ax.text(9.55, 8.15, "Closed: both reeds closed.\nOpen: either open or wire cut. Ideal values:\nshort 0 mV; closed 1344.4 mV; open 2268.8 mV.", fontsize=8.5, va="center")

# 3) LDR
panel(0.4, 0.8, 8.5, 5.7, "LDR DIVIDER — RESISTORS EXPLICIT")
ax.text(0.9, 5.7, "3.3 V", fontsize=9, family="monospace")
line(1.3, 5.55, 1.7, 5.55)
resistor_h(1.7, 5.55, 1.35, "2.2 kΩ")
line(3.05, 5.55, 3.75, 5.55)
box(3.75, 5.12, 1.25, 0.85, "GL5528 LDR", ["non-polar"], "#fce4d6")
line(5.0, 5.55, 6.05, 5.55)
ax.text(5.45, 5.77, "Node L", ha="center", fontsize=8)
line(6.05, 5.55, 7.65, 5.55)
ax.text(7.65, 5.77, "→ GPIO6", fontsize=9, family="monospace")
line(5.55, 5.55, 5.55, 4.85)
resistor_v(5.55, 4.85, 1.45, "10 kΩ")
ground(5.55, 3.40)
ax.text(0.9, 2.3, "The LDR is a supporting breach indicator, not proof of opening.\nMeasure dark and bright values on the final hood/seam geometry.", fontsize=8.5, va="center")

# 4) LEDs and keypad
panel(9.2, 0.8, 8.4, 5.7, "LED SERIES RESISTORS + KEYPAD")
ax.text(9.55, 5.65, "GPIO4", fontsize=9, family="monospace")
line(10.15, 5.5, 10.55, 5.5)
resistor_h(10.55, 5.5, 1.25, "330 Ω")
line(11.8, 5.5, 12.15, 5.5)
led(12.15, 5.5, "#44cc44", "green")
line(13.1, 5.5, 14.0, 5.5)
ground(14.0, 5.5)
ax.text(9.55, 4.65, "GPIO47", fontsize=9, family="monospace")
line(10.15, 4.5, 10.55, 4.5)
resistor_h(10.55, 4.5, 1.25, "330 Ω")
line(11.8, 4.5, 12.15, 4.5)
led(12.15, 4.5, "#ff5555", "red")
line(13.1, 4.5, 14.0, 4.5)
ground(14.0, 4.5)
box(9.55, 1.35, 7.65, 2.15, "4×4 membrane keypad — 7 wires used", [
    "R1→GPIO14   R2→GPIO15   R3→GPIO16   R4→GPIO17",
    "C1→GPIO2    C2→GPIO18   C3→GPIO21   C4→NC",
    "Identify R/C conductors by continuity; do not assume ribbon order.",
    "Anode = long LED lead; cathode = short/flat-side lead.",
], "#e2f0d9")
ax.text(9, 0.35, "Every capacitor is across a supply and GND. Every LED has its own 330 Ω resistor.", fontsize=9, color="#555555")
fig.tight_layout()
fig.savefig(HERE / "breadboard_component_schematic.svg", bbox_inches="tight")
fig.savefig(HERE / "breadboard_component_schematic.png", dpi=180, bbox_inches="tight")
print("Wrote breadboard_component_schematic.svg/.png")
