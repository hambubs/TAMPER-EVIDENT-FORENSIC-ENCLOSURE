# Light-seal audit — current enclosure

Status: **NOT light-sealed in CAD.** `simple_evidence_box.scad` contains no gasket, groove,
O-ring or foam geometry. Light sealing is physical assembly work, not yet a printed feature.
This audit lists every path that can let outside light reach the evidence chamber.

Line numbers below are from the current SCAD after the 17 Dec lid overlap fix.

## Sealed boundary

From `simple_evidence_box.scad`:

- Outer box: `166 × 86 × 45` mm, lines `23–25`
- Wall/floor/lid: `1.2 mm`, lines `26–28`
- Inner chamber: `163.6 × 83.6`, lines `33–35`
- Base shell cuts chamber above `z=1.2`, lines `226–234`
- Lid underside: `z=45.0`, lines `404–407`

Mesh result after the 17 Dec fix:

```text
lid_print.stl
volume = 16035.16 mm3
triangles = 1204
degenerate = 0
non-manifold = 0
connected shell count = 1
```

The prior defect was real: the lip and magnet boss ended exactly at `z=45.0`, producing three
disconnected shells with duplicate coincident faces. Both now overlap the lid shell by `0.1 mm`.

## External-to-chamber openings

These are the only direct light paths from outside into the chamber.

### 1. Front LED holes ×2

SCAD:

- Parameters: `simple_evidence_box.scad:166–170`
- Cut loop: `simple_evidence_box.scad:359–365`

Geometry:

- `led_x = [45, 121]`
- `led_z = 12`
- `led_hole_d = 5.1`
- `led_recess_d = 6.0`
- `led_recess_h = 1.2`

This cuts through the 1.2 mm front wall from `y=0` to `y=1.2`, leaving a `5.1 mm` diameter open
hole and an outer counterbore approximately `6.0 mm` diameter. The base front-face mesh deficit
matches the two holes exactly.

Path:

```text
outside → front wall hole → chamber
```

### 2. Rear USB-C service inlet

SCAD:

- Parameters: `simple_evidence_box.scad:206–216`
- Cut: `simple_evidence_box.scad:366–368`

Geometry:

- `usb_slot_w = 11`
- `usb_slot_h = 5`
- `usb_center_z = 6.83`
- slot spans `z = 4.33–9.33`
- rear-wall slot spans `x = 77.5–88.5`, `y = 84.8–86`

Path:

```text
outside → USB slot → ESP32 cradle open rear → chamber
```

The ESP32 cradle uses an open rear frame, so the slot is not blocked by the cradle.

### 3. Keypad lid through-opening

SCAD:

- Parameters: `simple_evidence_box.scad:52–64`
- Lid cut: `simple_evidence_box.scad:474–477`
- Bezel window: `simple_evidence_box.scad:504–518`
- Backer: `simple_evidence_box.scad:489–502`

Geometry:

- `keypad_w = 76`
- `keypad_d = 69`
- keypad opening spans `x = 45–121`, `y = 8.5–77.5`
- goes through the lid at `z=45–46.2`

The backer and bezel create the recess, but the aperture remains open unless the actual keypad
membrane and glued backer cover the full opening with no edge gap.

Path:

```text
outside → keypad opening → chamber
```

### 4. Keypad ribbon slot

SCAD:

- Parameters: `simple_evidence_box.scad:60–64`
- Lid cut: `simple_evidence_box.scad:478–481`
- Backer notch: `simple_evidence_box.scad:497–500`
- Bezel relief: `simple_evidence_box.scad:513–516`

Geometry:

- `ribbon_w = 21`
- `ribbon_slot_w = 22`
- `ribbon_slot_d = 1.6`
- `backer_notch_d = 3.1`

This creates a ribbon exit at the front edge of the lid/bezel/backer stack. The ribbon itself is
not a light seal.

Path:

```text
outside → ribbon slot/notch → chamber
```

### 5. Lid-to-base perimeter seam

SCAD:

- Lip/clip parameters: `simple_evidence_box.scad:37–50`
- Lip module: `simple_evidence_box.scad:409–421`
- Base shell: `simple_evidence_box.scad:226–234`

Geometry:

- `lip_clear = 0.30`
- lip depth = `3.6 mm`
- continuous perimeter gap between lip and base inner wall

There is no gasket. The only designed closure is face contact between lid underside and base wall
top at `z=45`.

Path:

```text
outside → perimeter seam → chamber
```

### 6. Clip interfaces

SCAD:

- Ribs: `simple_evidence_box.scad:322–341`
- Hooks/clip bodies: `simple_evidence_box.scad:449–462`

Clips hold the lid mechanically but do not seal the seam. Clip ribs penetrate only 0.05 mm into the
wall for CAD fusion; they are not optical seals.

## Internal-only openings

These communicate with the chamber, not directly with outside.

| Feature | SCAD lines | Current role |
|---|---|---|
| Switch towers, oval slots and terminal windows | `simple_evidence_box.scad:236–262` | internal switch mounts; tower walls do not breach outer wall |
| PCB cradle walls and ledges | `simple_evidence_box.scad:284–320` | internal module retention |
| Reed channel | `simple_evidence_box.scad:104–141`, `268–278`, `373–378` | reed sits against solid right wall |
| LDR tray | `simple_evidence_box.scad:143–163`, `385–401`, `380–383` | supports LDR sensor upward; flange welds to solid rear wall |
| Magnet pocket | `simple_evidence_box.scad:123–141`, `435–447` | retains magnet inside lid boss; opens only downward |
| Ribbon tunnel | `simple_evidence_box.scad:423–433` | internal lid support/tunnel |
| Platform perimeter gap and notch | `simple_evidence_box.scad:520–569` | internal, chamber on both sides; useful for wiring, not a light barrier |
| Coupon parts | `simple_evidence_box.scad:576–624` | test coupons, not the production box |

## Mesh completeness result

For the current base mesh:

- Front-face area matches the outer rectangle minus exactly:
  - two LED holes
  - two clip ribs
- Rear-face area matches the outer rectangle minus exactly:
  - USB slot
  - two clip ribs
- Left and right outer faces have no side holes
- Bottom outer face has no floor holes
- Lid top face matches the expected area after the keypad opening, ribbon slot and clip plates

So the six entries above are the complete external-opening list, not a sampled subset.

## Printed-part light status

| Part | Light-tight as printed? |
|---|---|
| `base` | **No** — LED holes and USB slot |
| `lid_print` | **No** — keypad aperture, ribbon slot and perimeter seam |
| `keypad_backer` | **No** — ribbon notch remains |
| `keypad_bezel` | **No** — keypad window and ribbon relief remain |
| `reed_bracket_print` | Not an external path if welded to intact wall |
| `ldr_tray_print` | Not an external path if welded to intact wall |
| `platform_print` | Not external, but also not a light barrier |

Overall:

```text
NOT LIGHT-SEALED
```

No light-tightness claim is supported until `LIGHT_SEAL_KIT.md` is completed and physically tested.