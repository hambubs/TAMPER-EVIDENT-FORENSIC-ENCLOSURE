# Light-seal isolation plan — before LDR calibration

This is the physical protection for the current printed enclosure. The printed ABS geometry alone is
**not** light-tight and should not be represented as light-tight. The checks below are arranged in
the required light path: outside → chamber. Complete every item before recording LDR dark values.

## Rule

Do not calibrate or trust LDR thresholds until the box passes the closed-box darkness test.
If any LDR reading moves when external light changes with the box closed, the box is not sealed.

## 1. Lid perimeter seam

Current geometry: `simple_evidence_box.scad:37–50`, `411–423`; lip clearance is
`lip_clear = 0.30 mm`; clip clearance is `0.05 mm` axial.

Required:

1. Print all seven current parts from `PRINT_NOW.md`.
2. Dry-fit the lid and confirm clips close evenly.
3. Apply a black closed-cell foam or silicone sealing strip to the base-to-lid perimeter seam.
   A 3 mm wide, 1 mm thick strip is sufficient to span the printed seam and not require a new
   ABS print.
4. Close the lid with clips and trim squeezed excess. Do not leave a visible light line.

Test:

- Box closed in a bright room.
- Cover/uncover each side and watch `LDR_MV` from Stage 3.
- Any sustained millivolt change means a seam leak. Re-seal before proceeding.

## 2. Keypad lid opening

Current geometry: `simple_evidence_box.scad:474–477`, `513–516`; nominal opening is `76 × 69 mm`.

Required:

1. Cut the keypad membrane or black light-blocking membrane so it covers the full opening and
   overlaps the bezel by at least 3 mm on every side.
2. Bond it to the bezel as a light seal, not only as a keypad cover.
3. The membrane must not peel, wrinkle or transmit a visible gap at the ribbon edge.

Test:

- With the membrane temporarily lifted on one corner only, the LDR must show the leak.
- Re-bond and repeat. No movement is allowed.

## 3. Keypad ribbon slot

Current geometry: `simple_evidence_box.scad:478–481`, `494–500`, `513–516`; nominal slot is
`22 × 1.6 mm` with a backer notch 22 × 3.1 mm.

Required:

1. Seat the ribbon fully.
2. Fill the remaining slot with black silicone or an equivalent light-blocking seal.
3. Do not rely on the ribbon itself as a light barrier.
4. Cure before testing.

Test:

- Shine light at the front ribbon edge while watching `LDR_MV`. No response is allowed.

## 4. Front LED holes

Current geometry: `simple_evidence_box.scad:359–364`; two `5.1 mm` holes through the front wall.

These holes connect outside directly to the chamber. Choose one of these two fixes and complete it
before LED calibration.

Option A — keep LEDs inside and seal:

1. Fit each LED in its flange recess.
2. Pot the flange with black opaque epoxy around the leads.
3. Leave only a small clear exit for the LED light, then add an opaque light baffle so outside light
   cannot travel down the same path.

Option B — move LEDs outside the chamber, preferred if available:

1. Use the existing holes only for lead pass-through.
2. Mount the LEDs and 330 Ω resistors outside, behind a light block.
3. Pot the pass-through holes with opaque epoxy.
4. The LED light is emitted outside the sealed boundary.

Test:

- Cover each LED individually from outside with opaque tape. `LDR_MV` must not move.
- If it moves, the LED hole is a leak.

## 5. Rear USB-C inlet

Current geometry: `simple_evidence_box.scad:206–213`, `366–368`; inlet nominal `11 × 5 mm`.

Required for each possible state:

- Cable connected: install a light-blocking USB cable grommet or fill around the cable.
- Cable removed: install the printed/injected light plug or black grommet cap.

Test:

- Change external light with the inlet covered only by the plug/grommet.
- With a cable connected, repeat at several cable angles.
- No LDR change is allowed.

## 6. Final chamber darkness acceptance

After all five isolation steps:

1. Assemble the complete enclosure.
2. Put the LDR module in its final tray location.
3. Put a bright light source outside and rotate the box slowly.
4. Record `LDR_MV` during the rotation.
5. A valid dark-chamber baseline must be stable within the measured LDR noise band.

Acceptance evidence to record:

```text
LID_SEAM=PASS
KEYPAD_APERTURE=PASS
RIBBON_SLOT=PASS
LED_HOLES=PASS
USB_INLET=PASS
CLOSED_BOX_DARKNESS=PASS
```

Only after these six checks pass is `LDR DARK` calibration meaningful.

## Honest status

Until the six checks are completed, the enclosure must be documented as:

```text
NOT LIGHT-SEALED
```

The current CAD has no gasket geometry. The seal is physical assembly work, and it must be tested
with the assembled enclosure, not inferred from the 92.920 g sliced ABS mass.