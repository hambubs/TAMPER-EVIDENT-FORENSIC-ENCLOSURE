"""Generate the two-breadboard placement diagram for 26MSDFR022."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

HERE = Path(__file__).resolve().parent
fig, ax = plt.subplots(figsize=(17, 10))
ax.set_xlim(0, 20)
ax.set_ylim(0, 13)
ax.axis("off")
fig.patch.set_facecolor("white")
ax.set_title("26MSDFR022 — two-breadboard bench placement", fontsize=18, fontweight="bold")


def board(x, title):
    ax.add_patch(Rectangle((x, 1.0), 7.4, 10.4, facecolor="#f7f7f7", edgecolor="#555555", linewidth=2))
    ax.add_patch(Rectangle((x + 3.42, 1.0), 0.55, 10.4, facecolor="#dddddd", edgecolor="none"))
    ax.text(x + 3.7, 11.12, "centre groove", ha="center", fontsize=7, color="#666666")
    for rx, color, label in [(x - 0.35, "#d62728", "+"), (x - 0.05, "#222222", "−"),
                             (x + 7.45, "#d9d9d9", "+"), (x + 7.75, "#d9d9d9", "−")]:
        ax.plot([rx, rx], [1.2, 11.0], color=color, linewidth=4)
        ax.text(rx, 11.32, label, ha="center", fontsize=9, color=color, fontweight="bold")
    ax.text(x + 3.7, 0.45, title, ha="center", fontsize=14, fontweight="bold")


def block(x, y, w, h, title, lines, fc="#fff2cc"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", facecolor=fc, edgecolor="#333333", linewidth=1.3))
    ax.text(x + w / 2, y + h - 0.25, title, ha="center", va="top", fontsize=10, fontweight="bold")
    ax.text(x + 0.18, y + h - 0.68, "\n".join(lines), ha="left", va="top", fontsize=8.5, family="monospace", linespacing=1.35)


board(1.2, "Breadboard A — controller, I²C and SPI")
board(10.4, "Breadboard B — analog, keypad and tamper I/O")
block(1.65, 8.0, 3.0, 2.2, "ADXL345", ["VCC 3V3  GND", "SDA→8  SCL→9", "CS→3V3  SDO→GND", "INT1→1", "100nF: VCC↔GND"])
block(5.15, 8.0, 3.0, 2.2, "microSD", ["VCC→5V direct", "GND→GND", "MISO→13 MOSI→11", "SCK→12 CS→10", "100nF: VCC↔GND"])
block(1.65, 5.2, 3.0, 1.9, "DS3231", ["VCC 3V3  GND", "SDA→8  SCL→9", "100nF: VCC↔GND", "NO CR2032"])
block(5.15, 5.2, 3.0, 1.9, "470 µF electrolytic", ["+ lead→ESP32 5V", "− lead→GND", "place at 5 V branch", "watch polarity"], "#fce4d6")
block(2.1, 1.6, 5.6, 2.8, "ESP32-S3 across centre groove", ["3V3→A + rail    GND→A − rail", "5V→microSD VCC only", "GPIO labels on both factory headers", "USB sockets toward you"], "#dbe9f6")
block(10.85, 8.0, 3.0, 2.2, "EOLR resistors", ["Node E→GPIO5", "10k top: 3V3→E", "22k panel: E→GND", "10k EOL: SW NO→GND", "reed→SW COM"], "#fce4d6")
block(14.35, 8.0, 2.7, 2.2, "LDR resistors", ["Node L→GPIO6", "2.2k series", "10k pull-down", "LDR non-polar"], "#fce4d6")
block(10.85, 5.2, 6.2, 1.9, "Keypad connector", ["R1..R4→14,15,16,17", "C1..C3→2,18,21", "C4→NC", "identify ribbon with multimeter"], "#e2f0d9")
block(10.85, 2.2, 3.0, 2.2, "Evidence switch", ["GPIO7→COM", "NO→GND", "NC→NC", "pressed=LOW"], "#fce4d6")
block(14.35, 2.2, 2.7, 2.2, "LED resistors", ["GPIO4→330Ω→green", "GPIO47→330Ω→red", "cathodes→GND"], "#fff4df")
# Common supply bridge: one + pair and one - pair across both boards.
ax.annotate("", xy=(10.0, 10.7), xytext=(8.95, 10.7), arrowprops=dict(arrowstyle="<->", color="#d62728", lw=3))
ax.annotate("", xy=(10.0, 1.5), xytext=(8.95, 1.5), arrowprops=dict(arrowstyle="<->", color="#222222", lw=3))
ax.text(9.47, 10.92, "3V3", color="#d62728", ha="center", fontsize=8, fontweight="bold")
ax.text(9.47, 1.12, "GND", color="#222222", ha="center", fontsize=8, fontweight="bold")
ax.text(10.0, 6.15, "Only inter-board supply jumpers:\n3V3→3V3 and GND→GND", ha="center", va="center", fontsize=8, color="#444444", bbox=dict(boxstyle="round", fc="white", ec="#aaaaaa"))
ax.text(10, 0.15, "Right rail pairs remain unused. If either board has split rails, bridge same-polarity segments only.", ha="center", fontsize=9, color="#555555")
fig.tight_layout()
fig.savefig(HERE / "dual_breadboard_layout.svg", bbox_inches="tight")
fig.savefig(HERE / "dual_breadboard_layout.png", dpi=180, bbox_inches="tight")
print("Wrote dual_breadboard_layout.svg/.png")
