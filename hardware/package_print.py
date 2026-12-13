"""Rebuild PRINT_LIGHT_100G from the current lightweight exports, with SHA-256 hashes."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).parent
SRC = ROOT / "light_stl"
PKG = ROOT.parent / "PRINT_LIGHT_100G"

MASS_PLA = {
    "base": 32.87, "outer_lid": 21.65, "service_deck": 9.23,
    "service_cover": 6.91, "evidence_tray": 3.54, "twist_latch": 0.38,
}
MASS_ABS = {
    "base": 29.09, "outer_lid": 20.16, "service_deck": 7.22,
    "service_cover": 6.43, "evidence_tray": 2.74, "twist_latch": 0.32,
}
ORDER = (
    ("shrink_coupon", 1), ("fit_coupon", 1), ("base", 1), ("outer_lid", 1),
    ("service_deck", 1), ("service_cover", 1), ("evidence_tray", 1), ("twist_latch", 2),
)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    PKG.mkdir(exist_ok=True)
    lines = [
        "DFIS 26MSDFR022 - lightweight enclosure print order",
        "Generated from hardware/light_stl; regenerate with python hardware/package_print.py",
        "",
        "SHA-256 below identifies this exact distributed file. OpenSCAD does not emit a stable",
        "facet order, so a re-export of identical geometry hashes differently; compare volume",
        "and topology (lightweight_enclosure_checks.py), not hashes, when regenerating.",
        "",
        "Slice at nominal scale in PLA, or run the ABS shrinkage procedure first:",
        "  ABS: print shrink_coupon, measure X/Y/Z, scale every part by nominal/measured,",
        "       then re-slice. See hardware/ABS_PRINT_GUIDE.md.",
        "",
        "DO NOT PRINT base.stl YET: the documented keypad is a 4x4 membrane pad, rotated,",
        "and the 70 x 32 mm opening is an assumption. The service deck also sits 0.30 mm",
        "behind that opening, so an inserted body cannot enter. Measure the pad, then choose",
        "the mounting method; external mounting with a ribbon slot in the upper band avoids the",
        "deck. See hardware/INTERFACE_AUDIT.md F1 and hardware/MEASUREMENT_TABLE.md rows 1-6.",
        "",
        "Orca-sliced mass (not a weighed print):",
        f"  PLA trial (2 walls, 5% gyroid): {sum(v for v in MASS_PLA.values()) + MASS_PLA['twist_latch']:.2f} g",
        f"  ABS abs_functional (4 walls, 25% gyroid): {sum(v for v in MASS_ABS.values()) + MASS_ABS['twist_latch']:.2f} g",
        "",
        "Print order, quantity, mass and SHA-256:",
        "",
    ]
    for name, copies in ORDER:
        source = SRC / f"{name}.stl"
        target = PKG / f"{name}.stl"
        target.write_bytes(source.read_bytes())
        pla = MASS_PLA.get(name)
        abs_g = MASS_ABS.get(name)
        mass = ""
        if pla is not None:
            mass = f"  PLA {pla * copies:.2f} g | ABS {abs_g * copies:.2f} g"
        lines.append(f"{name:<15} x{copies}{mass}")
        lines.append(f"  sha256 {sha256(target)}")
    lines += [
        "",
        "Latch note: twist_latch.stl is printed twice; both latches are identical.",
        "Coupons are test parts and are excluded from the enclosure mass totals.",
        "Physical fit, bayonet torque and printed mass remain UNVERIFIED until measured.",
        "",
    ]
    (PKG / "PRINT_ORDER_AND_HASHES.txt").write_text("\n".join(lines), encoding="utf-8")
    for item in sorted(PKG.iterdir()):
        print(f"{item.name:<28} {item.stat().st_size:>9} bytes")


if __name__ == "__main__":
    main()
