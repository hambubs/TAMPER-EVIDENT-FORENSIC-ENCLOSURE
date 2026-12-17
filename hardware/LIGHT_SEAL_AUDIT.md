# Light-seal audit — current enclosure

Status: **NOT light-tight in current SCAD**. `simple_evidence_box.scad` has no gasket, O-ring,
foam or seal feature. The lines below are all derived from the current file, not measurements.
`BREADBOARD.md`, `WIRING.md` and `SIMPLE_BOX_SPEC.md` list sealing as BLOCKED; this file makes the
blocker concrete.

## What the holes in the preview are

They are **not all the same kind of hole**.

- Some are **intentional external openings** into the evidence chamber.
- Some are **internal-only geometry** that only communicates with the interior chamber.
- Some are **module mounting holes** inside printed walls/trays.

An internal-only hole is not an external light path by itself. Direct daylight leakage requires an
opening that connects outside → chamber.

## External-to-chamber openings in current CAD

| Opening | CAD location | Size / geometry | Why it exists | Current leak status |
|---|---|---|---|---|
| Front LED holes | `simple_evidence_box.scad:359–364` | two holes, `d=5.1 mm`, through the 1.2 mm front wall at `z=12 mm`, `x=45/121`; `d=6.0 mm`, `h=1.2 mm` outer flange recess | LED indicator output | **Open path** unless LEDs are bonded/potted and covered |
| Rear USB-C service inlet | `simple_evidence_box.scad:366–368`; parameters at `206–213` | one rectangular slot, `11 × 5 mm`, through rear wall at `z=4.33–9.33` | ESP32 power/service inlet | **Open path** when no sealed cable gland or plug is fitted |
| Keypad lid opening | `simple_evidence_box.scad:474–477`; keypad parameters at `52–64` | through-opening, `76 × 69 mm`, through lid | keypad access | **Open path** unless the keypad membrane plus a perimeter seal closes it |
| Keypad ribbon slot | `simple_evidence_box.scad:478–481`, `ribbon` parameters at `60–64`; bezel relief at `513–516`; backer notch at `494–500` | front-edge slot, nominal `22 × 1.6 mm` through lid/bezel; backer relief is `22 × 3.1 mm` | keypad ribbon exit | **Open slot** unless filled/sealed around the ribbon |
| Lid-to-base seam / lip clearance | `simple_evidence_box.scad:37–50`, `411–423` | continuous perimeter gap; `lip_clear = 0.30 mm`; lid lip `3.6 mm` deep × `1.2 mm` | removable lid | **Continuous seam gap** unless a perimeter gasket/seal is added |
| Printed clip interfaces | `simple_evidence_box.scad:41–50`, `326–343`, `449–463` | two front/rear clips with a `0.8 mm` rib, hook ledge and 0.05 mm axial clearance | lid retention | **Mechanical seam discontinuity**; must be inspected after printing |

## Internal-only openings that are not currently daylight paths

These should not be confused with the lasers or daylight leak:

| Opening | CAD location | Purpose |
|---|---|---|
| Switch mounting ovals | `simple_evidence_box.scad:246–252` | M2 switch mounting, inside switch towers |
| Switch terminal windows | `simple_evidence_box.scad:254–258` | pass the measured 3 mm switch terminals |
| Switch tower interior | `simple_evidence_box.scad:236–258` | internal tower cavity |
| PCB cradle walls/ledges | `simple_evidence_box.scad:287–315` | internal module retention; no external wall breach |
| Reed channel | `simple_evidence_box.scad:106–140`, `222–235`, `266–278`, `372–378` | reed sits above the phone and opens into the chamber, not outside |
| LDR tray | `simple_evidence_box.scad:145–160` region and `380–403` | supports LDR module; sensor faces the chamber |
| Magnet pocket | `simple_evidence_box.scad:116–125`, `432–444` | retains magnet inside the lid boss; opens downward only |
| Platform notch / pads / ribs | `simple_evidence_box.scad:457–568` | internal mechanical structure |
| Coupon-only USB gauge | `simple_evidence_box.scad:594–602` | test coupon, not the production box |

## Conclusion

The current printed parts are **not sufficient for “no light can leak”** unless the critical paths
are sealed with external hardware:

1. Perimeter lid gasket or silicone seam seal.
2. Keypad aperture and ribbon slot sealing.
3. USB inlet cable gasket, grommet, or light-tight closure.
4. LED hole sealing, or relocation of the visible LEDs outside the sealed boundary.
5. Physical light-leak test before any LDR dark calibration is trusted.

No physical light-tightness claim is currently supported.