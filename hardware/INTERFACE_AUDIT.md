# Interface audit — lightweight enclosure, 11 Dec 2026

Computed from `custody_vault_light.scad` by `hardware/interface_checks.py`. No printer and no
calipers were used, so this file separates **derived** facts from **measured** ones. A derived
check that passes is not a physical fit; it only proves the model is self-consistent.

## Command and result

```text
outer_x=166.20 outer_y=147.80 inner_x=165.00 evidence_inner_y=85.00 base_h=50.00
keypad opening: x 48.10..118.10 (70.00 wide), z 9.00..41.00 (32.00 tall)
keypad clear depth behind wall: 0.30 mm (deck rear y=146.90, wall inner y=147.20)
rear latch centre x=28.10, boss radius=7.10, clearance to opening=12.90 mm
front reed top z=46.40, magnet bottom z=47.00, gap=0.60 mm, Y overlap=3.70 mm
service reed top z=45.40, magnet bottom z=46.14, gap=0.74 mm, Y overlap=5.20 mm
wire channel 6.0 x 6.0 = 36.0 mm^2, 4 wires at 1.4 mm OD = 6.16 mm^2
service cover thickness=0.56 mm

PASS  keypad opening clear of rear latch boss      actual=   12.90 required>=  0.50
PASS  keypad opening clear of left LED aperture    actual=   31.45 required>=  0.50
PASS  keypad opening clear of right LED aperture   actual=   31.45 required>=  0.50
PASS  front reed-to-magnet vertical gap            actual=    0.60 required>=  0.10
PASS  service reed-to-magnet vertical gap          actual=    0.74 required>=  0.10
PASS  front magnet/reed Y overlap                  actual=    3.70 required>=  1.00
PASS  service magnet/reed Y overlap                actual=    5.20 required>=  1.00
PASS  lid keyhole edge margin                      actual=    1.20 required>=  0.00
PASS  wire channel area / 4-wire bundle            actual=    5.85 required>=  2.00

BLOCKED  keypad through-mount: deck z 27.84..28.96 sits 0.30 mm behind the 70.0 x 32.0 opening;
         a body inserted from outside cannot enter. Required depth = measured body thickness.
BLOCKED  keypad envelope: documented part is a 4x4 membrane pad, rotated, used band 3x4;
         body and button field are not in the repo. 70 x 32 mm is an assumption.
BLOCKED  USB-C and microSD: no wall opening. Access requires lid + service cover removal and
         lifting the board out of the cradle; port edge and height are unmeasured.
BLOCKED  power-bank compartment: z 0.84..25.84 lies behind the lower 16.84 mm of the keypad
         opening; power-bank Y position is free.
BLOCKED  magnet pull-in distance, switch lever travel, printed mass and ABS shrinkage require
         the loose parts, a scale and the shrink coupon.

9/9 derived checks pass; 5 interface(s) blocked on measurement.
```

## Findings

### F1 — HIGH: the keypad opening cannot accept the documented pad

The documented keypad is a **4×4 membrane keypad**, mounted rotated; its visible rows are
`* 7 4 1 / 0 8 5 2 / # 9 6 3 / D C B A` (`BREADBOARD.md:170,200-207`). The firmware uses rows
14–17 and columns 2/18/21, leaving the fourth column `A B C D` unconnected. The used band is
therefore **3 rows × 4 columns** — landscape, so a landscape opening is the right *orientation*.

The size is the problem. The opening is **70.0 × 32.0 mm**, but the pad's body and button pitch
are not recorded anywhere in the repo. 32 mm divided by three button rows is 10.7 mm per row before
any bezel; the actual pitch is unmeasured, so the opening cannot be validated.

Two derived obstructions make this unbuildable as drawn, independent of the pad's size:

1. **The service deck sits 0.30 mm behind the opening.** Deck rear y = 146.90, wall inner face
   y = 147.20. A pad inserted from outside passes the 0.6 mm wall and immediately hits the deck
   edge, whose z band is 27.84–28.96. The opening is split into a 18.84 mm lower band and a
   12.04 mm upper band — neither can pass a one-piece body.
2. **The lower 16.84 mm of the opening faces the power-bank compartment** (floor 0.84 to power-bank
   top 25.84). Even if the deck were cut, an inward-protruding pad would occupy the battery space.
   The power bank's Y position is not fixed, so this is a collision risk rather than a certainty.
   The window is also a direct probe path into the Li-ion compartment unless the pad fully covers
   it; a ribbon slot removes that path.
3. **Ribbon path.** The ESP32 cradle is on top of the deck. The opening's upper band
   (z 28.96–41.00, **12.04 mm**) is the only deck-free route from the rear wall to the controller;
   the lower band is behind the deck and the battery. The deck's four 3 × 12 mm slots at
   x = 38.6/127.6 and y = 94.2/127.2 lie outside the opening (x = 48.1–118.1) and inside the
   battery footprint, so they are not a ribbon path. A ribbon slot must be placed in the upper band
   after measuring the ribbon's exit edge and width.

**Likely correct interface:** most membrane keypads are adhesive-backed and mount on the outside
face, in which case the wall needs only a **ribbon slot**, not a 70 × 32 through-window. Confirm the
actual pad's backing, then measure the ribbon exit edge and width before placing that slot. Do not
print `base.stl` until rows 1–6 of `MEASUREMENT_TABLE.md` are filled and the mounting method is
chosen.

### F2 — MEDIUM: no keypad retention or bezel

A plain through-cut gives no lip, pocket or bezel. If the pad is mounted externally with adhesive,
adhesive is the only retention and it is a tamper surface. If it is mounted internally, nothing
stops it pushing inward. A bezel with a 2–3 mm lip needs the measured body thickness; it is not
modelled because that dimension is unknown.

### F3 — INFO: no USB-C or microSD access (deliberate, but procedural)

`base()` has no opening for the ESP32 USB-C port or the SD card. Consequences:

- flashing, `EXPORT` over serial and card removal all require removing the lid, removing the
  service cover and lifting the board out of its cradle;
- the power bank is removed through the service cover for charging, so no external power inlet is
  needed;
- `EXPORT` (`main.cpp:809-814`) cannot be used with the enclosure closed.

This is a valid prototype choice because the evidence boundary is the tray/reed, not the service
bay. It must be written into the build procedure. Field re-flashing would need a measured port
opening; the current model has no basis for placing one.

### F4 — PASS: divider wire channel is adequate

Channel is 6 × 6 = 36 mm² at the divider. Only four conductors cross it: 5 V, GND and the
service-reed pair. Four 1.4 mm-OD wires occupy ≈ 6.16 mm², so the channel is at ≈ 17 % fill
(5.85× area margin). This assumes ≤ 24 AWG; thicker or sleeved wire is UNVERIFIED.

Inside the evidence bay there is no dedicated harness channel. The 5 mm `evidence_clearance` around
the module envelopes is the only routing space — adequate for loose 24 AWG, not for a sleeved
bundle.

### F5 — PASS (derived), UNVERIFIED (physical): reed/magnet gaps

| Interface | Reed top z | Magnet bottom z | Gap | Y overlap |
|---|---:|---:|---:|---:|
| Front (lid) | 46.40 | 47.00 | **0.60 mm** | 3.70 mm |
| Service (cover) | 45.40 | 46.14 | **0.74 mm** | 5.20 mm |

Both gaps are positive and both magnets overlap the reed channel in X and Y. Whether the magnets
actually close the reeds across those gaps depends on grade and orientation; test with the loose
parts before assembly (row 16). A reed is omnipolar, so magnet orientation affects strength, not
logic polarity.

### F6 — PASS: layout clearances

| Interface | Clearance |
|---|---:|
| Keypad opening to rear bayonet boss | 12.90 mm |
| Keypad opening to left/right LED apertures | 31.45 mm |
| Lid keyhole stem to lid edge | 1.20 mm |
| Front bayonet centre to keypad span | 20.00 mm |
| Wire channel area / 4-wire bundle | 5.85× |

### F7 — LOW: undocumented notch in the service cover

`service_cover()` cuts an **8 × 2 mm, full-thickness** notch at the divider-side edge
(`custody_vault_light.scad:320`). It is at z = 49.14, while the divider wire channel is at
z = 3.84–9.84, so it is **not** a wire pass-through despite sharing the X span. It has no matching
base opening. Most likely a finger/pry slot for lifting the cover; confirm intent. If it was meant
as a cable slot, it leads nowhere.

### F8 — INFO: true base footprint is set by ribs and latch bosses

Measured from the current meshes: base span **168.6 × 161.4 × 50.0 mm**, lid span
**174.2 × 155.8 × 6.56 mm** (`lightweight_enclosure_checks.mesh_stats`, 11 Dec 2026). The latch
bosses protrude **2.8 mm beyond the lid edge** at front and rear and are exposed at z = 50. This is
the real outer envelope, not the 166.2 × 147.8 mm wall envelope quoted in the parameter block. Bed
fit still passes (168.6 × 161.4 < 205 × 220). The exposed boss edges are a potential snag point;
whether that is acceptable is a user decision, not a defect proven by the geometry.

The fit coupon's part A now contains the real bayonet **bore, entry slot and locking chamber**
(9 mm block, 0.7 mm floor), so locking can be tested before printing the base. Its test latch sits
1 mm clear of the block to avoid fusing the cross-pin to the coupon.

## Blocked interfaces and the measurement that clears them

| Blocked interface | Clearing measurement |
|---|---|
| Keypad body/button field and mounting method | `MEASUREMENT_TABLE.md` rows 1–6 |
| Deck obstruction / ribbon-slot position | rows 1–6, then a model change |
| USB-C and microSD access | rows 7–12 |
| Power-bank fit and keypad intrusion | row 13 |
| Reed closure across 0.60 / 0.74 mm | rows 14–16 |
| Switch lever travel | rows 17–18 |
| ABS shrinkage | rows 19–21 |
| Printed mass | rows 22–28 |

Every blank row keeps its interface **UNVERIFIED**. Nothing in this audit certifies physical fit.
