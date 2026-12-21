# Evidence box report — visual and assembly record

This public page documents the proposed evidence box and the three rendered views. It does
not contain CAD/STL source or export/build scripts; those are intentionally omitted from the
public repository. The values marked ASSUMED or UNVERIFIED remain unapproved until measured.

![Assembly](evidence_box_assembly.png)
![Open](evidence_box_open.png)
![Exploded](evidence_box_exploded.png)

## 1. Design intent

The box provides a small evidence chamber with a lid, an evidence platform, four corner switches,
a reed/magnet lid sensor and a separate LDR viewing slot. The public version does not claim snap
fits, press fits or a manufactured hinge.

### Planned parts

| Planned part | Purpose |
|---|---|
| base | shell, screw bosses and platform ledge |
| lid | keypad surface, LED/magnet boss and closure interface |
| switch platform | four switch cups and guide pegs |
| evidence platform | lever pads, guide tubes and LDR tongue |
| reed holder | open-top wall-mounted reed channel |

## 2. Proposed envelope

The earlier design used a 166 × 86 × 58 mm base and 1.2 mm wall/floor/lid thickness. The overall
height with the lid was 59.2 mm. These are historical model dimensions, not measured production
acceptance values.

The earlier guide stack was:

| z (mm) | Item | Status |
|---|---|---|
| 0.0–1.2 | floor | proposed |
| 1.2–17.2 | electronics bay | 16 mm proposed; real module heights unmeasured |
| 17.2–18.4 | switch plate | proposed |
| 18.4–30.4 | switch cups, body and lever | switch height partially measured |
| 30.4–31.6 | evidence plate | proposed |
| 31.6–47.6 | 155 × 75 × 16 evidence envelope | ASSUMED |
| 41.6–58.0 | corner boss/corbel | proposed M3 screw interface |
| 49.0–53.0 | reed holder | proposed |
| 58.0–59.2 | lid | proposed |

## 3. Closure options

### M3 screw closure

The proposed lid used four M3 × 6 screws into Ø2.5 × 5 mm pilot holes. It had 0.3 mm lip clearance
and no latch. Screw retention, print shrinkage and lid warp remain UNVERIFIED.

### Printable hinge — not approved

A print-in-place hinge should be held to a coupon test rather than added to the full box:

1. Use a separate Ø2–3 mm pin or metal wire rather than a printed pin.
2. Start with 0.2–0.4 mm radial clearance per side.
3. Start with 0.3–0.6 mm axial clearance.
4. Cycle the coupon at least 50 times.
5. Inspect for pin ovalisation, wall cracks and hinge leaf creep.
6. Print the full lid only after the coupon survives repeated opening and closing.

A standard pair of metal hinges is the lower-risk alternative if coupon testing fails.

## 4. Physical assembly sequence

1. Measure all real hardware and update `MEASUREMENT_TABLE.md`.
2. Print a mechanical coupon for the lid/screw or hinge interface, not the full box.
3. Make the reed holder from the real reed and magnet pair, then test the closing/opening gap.
4. Build switch cups from the real switch body and lever travel.
5. Route the keypad ribbon, reed lead and LDR lead with service loops.
6. Seat the electronics on the flat floor; do not assume breadboard dimensions fit in the box.
7. Seat the evidence platform on all four switches and confirm partial/1111 masks.
8. Close the lid and verify screw/hinge retention before a custody test.

## 5. Wiring summary

See `WIRING.md` and `FOLLOW_THIS_WIRING.md`. The authoritative GPIO map is also in firmware:

| GPIO | Signal |
|---:|---|
| 5 | reed, LOW = closed |
| 6 | LDR AO |
| 8/9 | I²C |
| 10/11/12/13 | SD SPI |
| 14/15/16/17 | keypad rows |
| 2/18/21 | keypad columns |
| 39/40/41/42 | evidence switches |
| 4/47 | LEDs |

## 6. Public verification boundary

The three PNGs show the proposed assembly, open state and exploded layout. They do not prove:

- Printed dimensions or shrinkage.
- Base/lid fit or screw strength.
- Hinge pin clearance or cycle life.
- Reed/magnet closing distance.
- Evidence switch travel/force.
- LDR light-tightness or sensor position.
- Module/USB/keypad fit.
- Weighed 100 g result.

The public report is therefore a proposal and assembly record, not a certified mechanical drawing.
