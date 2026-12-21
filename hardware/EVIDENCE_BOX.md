# Evidence box v2 — printable enclosure

![Assembly](evidence_box_assembly.png)
![Open](evidence_box_open.png)
![Exploded](evidence_box_exploded.png)

The box that holds the phone for this project. It replaces the first design, which used printed
latches and a printed clip. The latches broke on the bench ("the latch didnt catch the nubbin or
reach till"), so v2 has **no snap fits, no press fits and no support material**: the lid closes
with four M3 × 6 screws into printed pilot holes, the only separately bonded part is the reed
holder, and everything else drops in.

## 1. Files

| File | Role |
|---|---|
| `evidence_box.scad` | **Authoritative CAD.** One source of truth: every dimension below is a named constant, and every fit claim is an `assert()` evaluated on every render |
| `export_enclosure.py` | Renders all 31 STL parts with the OpenSCAD CLI |
| `evidence_box_checks.py` | Recomputes the stack from the SCAD constants, then inspects the exported meshes (watertightness, collision volumes, contact areas, seating planes, sliced mass). Prints PASS / UNVERIFIED |
| `slice_evidence_box.py` | Slices the five printed parts with the live Orca presets and records mass |
| `render_evidence_box.py` | Renders the three PNGs above |
| `enclosure_stl/*.stl` | Exported parts, ready to slice |
| `enclosure_abs_slice_results.json` | Per-part sliced mass with the preset used |

Rebuild everything from the SCAD:

```powershell
python hardware/export_enclosure.py                 # 31 STLs
python hardware/slice_evidence_box.py --tag abs     # five printed parts
python hardware/evidence_box_checks.py              # PASS / UNVERIFIED
python hardware/render_evidence_box.py              # three PNGs
```

## 2. Envelope and parts

Shell 166 × 86 × 58.0 mm (overall 59.2 mm with the lid). Wall, floor and lid 1.2 mm — two 0.6 mm
extrusions at the live 0.6 mm line width. All dimensions in millimetres.

| Part | Size (mm) | Sliced mass (g) | Notes |
|---|---|---:|---|
| `base` | 166 × 86 × 58.0 | 54.380 | shell, 4 corner bosses, platform ledge, rear USB-C slot |
| `lid_print` | 166 × 86 × 1.2 + bosses | 22.120 | lip, 2 LED bosses, magnet boss, ribbon slot, 4 screw holes |
| `switch_platform_print` | 162 × 80 | 10.150 | 4 cups, 4 guide pegs, windows, notches |
| `evidence_platform_print` | 160 × 80 | 10.210 | ring + tongue + 4 lever pads + 4 guide tubes, LDR slot |
| `reed_holder_print` | 9.9 × 20 × 4 | 0.960 | open-top channel, solvent-welded to the right wall |
| **total** | | **97.820** | Orca, 15 mm brim included (see §7) |

## 3. Vertical stack

`+Z` from the desk. Every boundary is a formula on the constants in `evidence_box.scad`; the
values are printed by `evidence_box_checks.py`.

| z (mm) | Item | Derivation |
|---|---|---|
| 0.0 – 1.2 | floor | `floor_t` |
| 1.2 – 17.2 | electronics bay | `floor_t + bay_clear` (bay_clear = 16.0) |
| 15.4 | switch pin tips | `sw_plat_top − switch_pin_z` = 18.4 − 3.0 |
| 16.0 – 17.2 | platform ledge | `sw_plat_z − ledge_t` … `sw_plat_z`, ledge 3.0 wide |
| 17.2 – 18.4 | switch plate | `sw_plat_z` … `sw_plat_z + sw_plat_t` |
| 18.4 – 21.4 | switch cups, guide pegs | `sw_plat_top` … `+ cup_h / guide_h` (3.0) |
| 18.4 – 28.4 | switch body | MEASURED 21 × 6 × 10 |
| 28.4 – 30.4 | switch lever | `+ lever_h` (2.0 ASSUMED) |
| 20.4 – 30.4 | guide tubes | `ev_plat_z − tube_len` … `ev_plat_z` |
| 30.4 – 31.6 | evidence plate | `ev_plat_z` … `+ ev_plat_t` |
| 31.6 – 47.6 | evidence envelope | ASSUMED 155 × 75 × 16 |
| 41.6 – 52.1 | corner corbels | taper 41.6 → 52.1, then 7 × 7 to 58.0 |
| 49.0 – 53.0 | reed holder | bottom 1.4 mm above the evidence |
| 52.6 | reed glass top | `magnet_face_z − reed_gap` = 53.8 − 1.2 |
| 53.8 | magnet face, LED boss underside | `base_h − magnet_boss_h` = 58.0 − 4.2 |
| 54.4 – 58.0 | lid lip | `base_h − lip_h` … `base_h` |
| 58.0 – 59.2 | lid | `base_h` … `+ lid_t` |

`bay_clear = 16.0` is a design choice: a 2.54 mm header plus a female Dupont plug on a module PCB
is about 12.5 mm (UNVERIFIED), which a 14 mm bay cannot hold above the 15.4 mm switch pin tips.
Each extra millimetre of bay adds about 0.62 g of wall.

## 4. What the box must do

1. **Evidence presence** — a 155 × 75 mm phone lies on the evidence plate, which sits on four
   roller-switch levers. All four switches must read LOW at once (`1111`); partial support fails
   closed as `EVIDENCE_PARTIAL_MASK`. Guide pegs (Ø4 × 3 on the switch plate) engage blind bores
   (Ø5.4 × 3.0) in the plate's tubes, allowing **2.0 mm** of down-travel, so a switch with more
   travel than the guides can never push the plate off its seat. Each lever acts on a solid
   16 × 15 mm pad — the plate has no lightening hole over a contact point.
2. **Lid open/close** — a reed on GPIO5 sits in an open-top channel of the wall-mounted holder;
   a 20 × 5 × 2 mm magnet is epoxied in the lid boss above it. Modelled face-to-glass gap 1.2 mm.
   The lid's four M3 screws clamp the flat rim; there is no latch to break.
3. **Light on the evidence** — the LDR module is glued under the plate's front tongue and looks
   at the chamber through a 10 × 4 mm slot in the plate, ahead of the evidence envelope.
4. **Service access** — USB-C through a 12 × 7 mm rear slot; keypad ribbon through a 30 × 4 mm
   lid slot with matching notches in both plates and in the ledge, so the platforms can be lifted
   with the ribbon still connected.
5. **Printability** — every part prints flat without supports: `lid_print` and
   `evidence_platform_print` are printed upside down so their bosses/tubes grow upward;
   `switch_platform_print` and `reed_holder_print` print as modelled.

## 5. Feature dimensions

**Base.** Inner cavity 163.6 × 83.6, corner radius 1.8. Platform ledge 3.0 wide, 1.2 thick,
z 16.0–17.2, with gaps at x 68–98 (front and rear, ribbon) and y 24–38 (right, reed wires). The
four corner bosses are printable tapered corbels: they start as a hairline at the wall corner at
z = 41.6 and widen at 33.7° from vertical (`boss_taper` = 1.5 mm/mm) to the full 7 × 7 block at
z = 52.1, then run straight to z = 58.0. Pilot Ø2.5 × 5.0 deep for M3 × 6 (4.8 mm engagement),
centres (4.6, 4.6), (161.4, 4.6), (4.6, 81.4), (161.4, 81.4). Rear USB-C slot 12 × 7 at x centre
23.2, z 2.5–9.5.

**Switch platform.** 162 × 80 at x 2–164, y 3–83. Four cups 24 × 9 × 3.0 (0.3 mm clearance per
side around the 21 × 6 body, 1.2 mm walls) at cup origins (14, 13.5), (128, 13.5), (14, 63.5),
(128, 63.5). Each cup has a 4.4 × 4.0 terminal window at both ends (switch orientation
irrelevant); the terminal pitch itself is ASSUMED 9.5 mm. Lightening windows leave the plate as a
frame with four solid pads. Ribbon notches 30 × 7 on both plate edges at x 68–98; reed notch
x 161–164, y 24–38. Guide pegs at (46, 8), (120, 8), (46, 78), (120, 78).

**Evidence platform.** 160 × 80 at x 3–163, y 3–83: a 10 mm ring (inner opening 140 × 60), a
14 mm LDR tongue at x 52–66, four 16 × 15 lever pads at x 18/132 and y 10/61, and four Ø8 tubes
z 20.4–30.4 with Ø5.4 × 3.0 blind bores. LDR slot x 54–64, y 3–7, open to the front edge, 1 mm
ahead of the evidence envelope. Reed notch x 158–163, y 24–38.

**Reed holder.** 9.9 × 20 × 4, x 154.9–164.8 (flush with the right inner wall), y 20–40,
z 49.0–53.0, 0.6 mm floor, open-top 3.6 mm channel centred at x = 158, directly under the lid
magnet. Solvent-welded flat to the wall.

**Lid.** Flat shell z 58.0–59.2. Lip 3.6 deep × 1.2 thick with 0.3 mm clearance per side, corner
cut 8.4 × 8.4 around the 7 × 7 bosses. Ribbon slot 30 × 4 at y 77–81 (rear) or y 5–9 (front, if
`ribbon_side = "front"`). LED holes Ø5.1 with Ø6.0 × 1.0 flange recesses at (22, 43) and
(144, 43), bosses 10 × 10 × 4.2 on the inside. Magnet boss 10 × 24 × 4.2 at (158, 30) with a
5.6 × 20.6 × 2.2 pocket open downward; magnet face 0.4 mm above the reed holder tops. Screw holes
Ø3.4. Keypad sticker 76 × 69 on the flat top (no aperture, so no keypad fit risk).

## 6. Bay layout and keep-outs

Modules sit on the printed floor on foam tape or standoffs — there are no printed cradles, because
the header pin tails hang below the PCBs and no module outline has been measured. Suggested
footprints (visual only):

| Module | Footprint (x, y mm) |
|---|---|
| ESP32-S3 (25.4 × 62.74 PCB) | 10.5–35.9, 20.56–83.3 (rear-left; USB-C faces the rear slot) |
| microSD module | 40–82, 44–68 |
| DS3231 | 100–138, 14–36 |
| MPU6050 | 104–126, 46–63 |

Keep-out: the switch pins hang to z = 15.4, i.e. **14.2 mm above the floor**, inside the four cup
footprints (x 14–38 and 128–152, y 13.5–22.5 and 63.5–72.5). The ESP32 footprint overlaps the
rear-left cup, so the fitted board's top header + Dupont plugs must stay below 14.2 mm. Leave the
landing strips x 68–98 at the front and rear edges, and x 160.5–164.8 on the right, clear for the
ribbon and reed wires.

## 7. Print settings and mass

Orca presets as they live on this machine (`abs_functional` process, `wol3d ABS` filament, 0.6 mm
line width, 0.24 mm layer, 5 wall loops, 35 % gyroid, 5 top / 4 bottom layers, 260 °C nozzle /
265 °C first layer, 110 °C bed, no support, 15 mm outer brim, density 1.04 g/cm³).

| Part | Sliced (g) | Print time |
|---|---:|---|
| base | 54.380 | 3 h 07 m |
| lid_print | 22.120 | 1 h 24 m |
| switch_platform_print | 10.150 | 1 h 01 m |
| evidence_platform_print | 10.210 | 1 h 01 m |
| reed_holder_print | 0.960 | 7 m |
| **total** | **97.820** | ≈ 6 h 41 m |

Total solid volume is 91.079 cm³ → 94.72 g at 1.04 g/cm³ (upper bound if fully solid). The live
preset's 15 mm brim and 2-loop skirt add 8.22 g; the five parts without them are 89.59 g. Both
figures are under the 100 g target. Brim and skirt are peeled off after printing.

## 8. Assembly

1. Print the five parts (§7). Remove the brim, check the base outer size against
   `MEASUREMENT_TABLE.md` row 42.
2. Solvent-weld the reed holder flat to the right inner wall, channel centred at x = 158. Glue the
   reed into the channel with the leads exiting through the channel ends.
3. Glue the LDR module under the tongue (x 52–66, y 4–35), sensor facing the front slot; solder
   wires downward. Check the module and its header stay within 10.0 mm below the tongue underside
   (12.0 mm at rest, 10.0 mm at full 2.0 mm travel).
4. Drop the switch platform onto the ledge. Wire each switch: terminal through its window into the
   bay, C to its GPIO (42/41/40/39), NO to GND; keep a service loop so the plate lifts out.
5. Glue the magnet into the lid pocket, face flush with the boss underside.
6. Push the LEDs into the lid bosses from inside; run the leads to the ribbon run.
7. Rest the evidence plate on the four levers, tubes engaging the pegs, and test the 2.0 mm
   down-travel by pressing the plate; the LDR slot must stay clear of the evidence.
8. Place the modules on the floor, route the ribbon through the lid slot and the plate notches,
   plug the reed leads into GPIO5 and the LDR into GPIO6.
9. Close the lid and drive four M3 × 6 screws into the corner pilots until the lid seats on the
   wall rim; the lip locates inside with 0.3 mm clearance.

## 9. What is checked, and what is not

```powershell
python hardware/evidence_box_checks.py     # ALL DERIVED EVIDENCE-BOX CHECKS PASSED
```

The script re-derives the stack from the SCAD constants (13 checks: bay clearance vs the assumed
header stack, guide travel, lever seating, reed clearances, corbel-to-evidence plan clearance,
pilot depth, LDR slot, ribbon width, and a loop asserting every lever contact patch lies inside a
printed pad), then inspects the meshes: all five printed parts are watertight single bodies with
the expected extents, and all 17 collision intersections are empty or zero volume — the five that
are non-empty are the intended seating contacts (evidence on plate 4495 mm², plate on levers
72 mm², plate on ledge 625 mm², lid on base rim 745 mm², pressed-plate on switch plate 109 mm²).
It also probes points inside/outside every feature (cups, windows, notches, bores, pocket, pilot,
corbel, lip, USB slot) and reads the sliced mass from `enclosure_abs_slice_results.json`.

A PASS here is a derived or modelled result. **Nothing in this list has been tested on a printed
part:** physical fit, screw strength in ABS, shrinkage, ABS creep, light-tightness, the reed/magnet
gap, and the weighed mass. Everything marked UNVERIFIED below is a value that was never measured:

- Keypad type (sticker assumed), thickness, ribbon width, and the actual ribbon exit edge
  (`ribbon_side` is `"rear"`; change it before slicing if the real ribbon exits at the front).
- ESP32 clone outline, USB-C position, and the header + Dupont plug stack (~12.5 mm assumed).
- microSD / DS3231 / MPU6050 outlines, heights and the SD card-slot face.
- Switch lever height (2.0), terminal pitch, operating travel (assumed ≤ 2.0) and force — two
  switches are on hand, four are needed before the plate heights are signed off.
- Evidence envelope (155 × 75 × 16 assumed) and its weight.
- Reed glass size (16 × 3.0), pull-in/drop-out gap (1.2 modelled target), magnet grade and
  magnetisation axis.
- LED body/flange sizes, LDR module component height, sensor position and orientation under the
  tongue.
- M3 pilot Ø2.5 × 5.0 retention in printed ABS, the 0.3 mm lip clearance, and light-tightness.

## 10. Light-tightness

The LDR is a supporting indicator, and the box is not light-tight by construction. Light reaches
the chamber through the rear USB-C slot (12 × 7), the LED holes (Ø5.1), and the keypad ribbon slot
(30 × 4); the lid mates to the wall rim face-to-face with no gasket, and the lip has 0.3 mm
clearance per side. The firmware therefore never accepts the LDR alone as a tamper verdict, and
`LDR DARK` / `LDR LIGHT` must be recorded in the intended environment with the box in its final
position. A lid/reed event is the authoritative open/close signal.
