# Compact evidence box — design and verification status

Status: **CAD complete, meshes clean, Orca-sliced at 93.780 g ABS, revised latch not yet printed.** Physical fit,
clip strength, light-tightness, switch actuation, reed pull-in and printed mass remain UNVERIFIED.
The old `PRINT_LIGHT_100G/` package is untouched and stays the compliant fallback; the 245 g
solid-wall predecessor is archived as `simple_evidence_box_solid_245g.scad`.

Authoritative source: `simple_evidence_box.scad`. Derived gate: `simple_box_checks.py`
(**ALL DERIVED COMPACT-BOX CHECKS PASSED**). Sliced masses: `simple_abs_slice_results.json`.

## 1. Requirements this design answers

Single chamber, keypad in the lid, four corner lever switches under an evidence platform,
reed/magnet, LDR, two front 5 mm LEDs, printed side clips, keypad ribbon at the **front** edge,
**no internal power bank**, target ≈100 g on an Ender 3 / Klipper with a 0.6 mm hardened nozzle,
205 × 220 mm bed, ABS, user Orca presets used unchanged. It is tamper-**evident**, not tamper-proof.

## 2. Geometry as built

Dimensions marked DESIGN are choices; ASSUMED values are **not measured** and gate printing.

| Item | Value | Source |
|---|---:|---|
| Outer footprint | 166 × 86 mm | DESIGN: 155 × 75 evidence + margins + 1.2 walls |
| Base height / overall / bezel top | 45 / 46.2 / 47.88 mm | DESIGN |
| Wall / floor / lid | 1.2 / 1.2 / 1.2 mm | 2 × 0.6 mm extrusion |
| Corner radius | 3.0 mm | DESIGN |
| Lid lip | 3.6 mm deep × 1.2 mm thick, 0.30 mm clearance | DESIGN TARGET, coupon required |
| Lid retention | 2 printed side clips, 12 mm wide x 2.4 mm thick, 8 mm root buttress, front and rear centre | DESIGN, 19 Dec revision |
| Catch rib | z = 20-24, 1.0 mm lower projection, 0.80 mm minimum section, flat underside, ramped top | DESIGN, 19 Dec revision; DfAM feature minimum, strength unverified |
| Hook engagement / axial play | 0.80 mm / 0.05 mm | derived, measured in `simple_box_checks.py` |
| Clip root overlap / beam length | 0.60 mm body, 0.50 mm flange / 26.85 mm | derived, `simple_box_checks.py` |
| Keypad opening | 76 × 69 mm through the lid | user input |
| Keypad backer / bezel | 80 × 73 × 0.96 mm / 1.68 mm | 4 × 0.24 and 7 × 0.24 mm layers |
| Keypad face recess | 1.28 mm | lid_t + bezel_t − **assumed** 1.6 mm pad |
| Ribbon slot / tunnel | 22 × 1.6 mm front edge / 30 × 14 × 6 mm | DESIGN |
| Evidence platform | 160 × 80 × 1.2 mm at z = 18–19.2 | DESIGN |
| Platform structure | 0.6 mm skin + 12 mm rim + 4 corner pads 32 × 28 + 3 ribs 6 mm | DESIGN, replaces a solid 19 g plate |
| Evidence envelope | 155 × 75 × 16 mm, top z = 35.2, headroom 9.8 mm | ASSUMED phone |
| Switch towers | 24 × 9 mm, interior 21.6 × 6.6 mm, 1.8 mm plate, top z = 5.5 | DESIGN around the MEASURED 21 × 6 × 10 mm switch body; 2 mm lever and terminal row still ASSUMED |
| Switch mounting | 9.5 mm pitch oval slots, full-height 6 × 4 screw pillars | DESIGN; pitch ASSUMED |
| Lever clearance to platform | 0.50 mm | DESIGN, unmeasured operating force |
| Reed bracket | separate part, 16.8 × 20 × 4.6 mm at z = 36–40.6 | DESIGN |
| Reed channel | 3.6 mm wide × 4.0 mm deep, 0.6 mm floor, **open top and both ends** | DESIGN |
| Magnet boss / pocket | 10 × 24 × 4.2 mm boss / 5.6 × 20.6 × 2.2 mm pocket, open downward | DESIGN around the MEASURED 20 × 5 × 2 mm magnet |
| Magnet face to reed glass | **1.20 mm** | derived; pull-in UNVERIFIED |
| LDR tray | separate part, 17 × 34 mm, floor 1.2, ribs 5.0, weld flange to z = 41.0 | DESIGN |
| LDR module position | tray floor z = 36.0; board underside 37.2; board top 41.8; highest module body 43.8 (lid underside 45) | module 31 × 14 mm MEASURED; component height ASSUMED |
| LEDs | 5.1 mm holes at x = 45 and 121, z = 12; 6.0 × 1.2 mm flange recess | user input |
| Rear USB-C inlet | 11 × 5 mm at z = 4.33–9.33, centre 6.83 mm | DESIGN, ESP32 supply only |
| ESP32 cradle | open frame for a 25.40 × 62.74 mm PCB, centred in X | Espressif DXF v1.1 callouts |
| ESP32 rear board edge to wall | 1.45 mm | derived |
| PCB cradles (all four) | open frame, ledge z = 3.0–3.6, locating wall to 4.2 | DESIGN, see §4 |

## 3. Why the reed and LDR brackets are separate parts

The 155 × 75 mm phone leaves only a 4.3 mm gap at each wall, so anything mounted above it at
z = 36 is a horizontal overhang hanging in the sealed chamber. An integral bracket would have
needed support material that could only be removed through the open top, and the first reed design
also had a **0.2 mm printed roof** over the glass, which was neither printable nor serviceable.

Both brackets therefore print flat on the bed with no support and are **acetone solvent-welded**
to the ABS wall — a chemical weld, not a glue layer. Consequences:

- The base has **no floating geometry** and slices without support.
- The reed channel is open-topped, so the glass is visible and its leads leave straight through
  the open ends. Retain the reed with a small silicone dab, not a rigid clamp.
- An unmeasured LDR module only forces a **bracket** reprint, never a base reprint.
- Weld areas: reed 20 × 4.6 = 92 mm² on the right wall at x = 164.8; LDR flange 17 × 5 = 85 mm²
  on the rear wall at y = 84.8, stopping at z = 41.0 so it clears the 41.4 mm lip underside.
- Weld positioning still needs a fitting trial; it is listed as BLOCKED.

The magnet pocket is open toward the reed and blind at 44.0, leaving a 1.0 mm roof. The magnet is
retained with epoxy or a solvent-welded ABS foil. A printed pocket floor was rejected because it
would add directly to the 1.2 mm face-to-glass distance that decides pull-in.

## 4. Why the PCB cradles have no floors

`BREADBOARD.md` records **factory headers on both sides** of the ESP32, and the SD/RTC/MPU
breakouts have 2.54 mm headers too. A header soldered with its plastic body on the PCB top leaves
3.0 − 1.6 = **1.4 mm of pin tail below the board**, so a board laid on a printed floor sits on —
and can short against — its own pins.

Each cradle is now a perimeter wall with a **1.0 mm inward ledge at z = 3.0–3.6**. The board rests
only on its outer 0.65 mm, inside the ≥1.27 mm header-row inset, and the tails hang in the open
centre with **2.4 mm** clearance above the base floor. A 0.6 mm wall above the ledge locates the
board laterally. The ESP32 frame has an open rear end so the USB-C receptacle is unobstructed;
the front end wall takes the plug's insertion force. Removing the floors also removed the old
12 mm rail window — there is no longer a rail behind the connector to cut away.

**Pin-tail length is UNVERIFIED.** Measure it before printing; 2.4 mm covers a 1.4 mm tail with
1.0 mm spare, but a bottom-mounted header would need more.

## 5. Print orientation and mass

| Part | Orientation | Sliced ABS |
|---|---|---:|
| `base` | as modelled, floor on the bed, no support | 47.950 g |
| `lid_print` | visible top face on the bed; lip, tunnel, boss, clips grow upward | 18.570 g |
| `keypad_backer` | flat | 6.790 g |
| `keypad_bezel` | flat | 2.810 g |
| `platform_print` | **rotated 180°**, phone-side skin on the bed | 14.400 g |
| `reed_bracket_print` | channel floor on the bed, channel open upward | 1.650 g |
| `ldr_tray_print` | tray floor on the bed, ribs and weld flange upward | 1.610 g |
| **Total** | | **93.7800 g** |

`platform_print` must be sliced, not `platform`: in the assembly orientation the 0.6 mm skin would
be a 96 × 24 mm unsupported bridge. The lid is likewise exported rotated so the 76 × 69 keypad
opening needs no bridge. The rear USB-C inlet does require one **11 mm bridge**; up to 0.5 mm of
sag is harmless against 1.375 mm of plug side clearance, but it is on the inspection list.

Mass figures are Orca `total filament used [g]` **including brim**, not a weighed print. The
mesh-derived conservative bound is 84 623.93 mm3 x 1.04 g/cm3 = **88.01 g**, so the 93.780 g sliced
figure is the pessimistic one. Margin to 100 g: **6.220 g**.
(`coupon_base` 12.490 + `coupon_lid_print` 5.510 = **18.000 g**) are excluded from box mass.

Mesh quality: base 47 149.59 mm3, 3 512 triangles, **0 degenerate, 0 non-manifold**; every other
part is also degenerate- and non-manifold-free. Latches were revised on 19 Dec after the printed latch broke at its root: the clip body and flange now overlap the lid by 0.60/0.50 mm instead of butt-contacting it, an 8 mm buttress spreads the peel load, the clip wall is 2.4 mm, the rib moved to z=20-24 with a 1.0 mm lower projection, a 0.80 mm minimum section and 0.80 mm hook engagement. The former 0.10 mm rib-apex sliver was replaced by solid end sections; printed ABS strength is still a coupon test. The earlier faults found and fixed during the audit were
zero-volume contacts — screw bosses that only *touched* their plate, and clip ribs ending exactly
on the wall face — which left separate mesh components and 16 degenerate triangles. The bosses are
now full-height pillars standing on the floor, which also makes them printable: a boss suspended
under the plate would have been extruded into thin air inside the tower cavity.

## 6. Electronics and firmware

Pin map and power rules are in `WIRING.md`; the jumper list is `FOLLOW_THIS_WIRING.md`;
`breadboard_netlist.csv` (67 rows) is validated by `breadboard_checks.py` against the firmware's
own constants. MPU6050 at **0x69** (`AD0` to 3.3 V) with DS3231 at `0x68`, reed on GPIO5, **four
independent evidence-corner inputs** on GPIO42/41/40/39, LDR `AO` on GPIO6, LEDs on GPIO4/47 with 330 Ω (3.94 mA).

Firmware builds: **RAM 7.8 % (25 416 B), Flash 6.4 % (416 816 B)**. Three audit fixes are in:
`BOOT` is written before `setupMpu()` so an absent MPU cannot suppress the boot record; the hold
**reason** is persisted in NVS and restored on reboot instead of a bare boolean; and motion is
**log-only**, rate limited to one record per 10 s, because a 120 mg delta at 20 Hz is a 0.059 m/s
velocity change that ordinary carrying exceeds — latching a tamper hold on it would have
manufactured false evidence.

## 7. Fit/wiring audit — no blanket fit pass

`python hardware/enclosure_fit_matrix.py` re-evaluates every PCB cradle call site from the SCAD,
checks cradle/tower interference, slots and measured/assumed envelopes, the keypad-ribbon corridor,
module service access, and conservative DfAM facts. Current result: **37 CAD_PASS relationships,
24 UNVERIFIED items, 4 NEEDS_INFO printability items, and 0 hard CAD contradictions** (the last
five rows cover the optional loose wiring deck, which is not part of the enclosure). These counts
describe the model only; they are not physical-fit certification. In particular, the keypad
aperture has 0.00 mm nominal side clearance, the LED and USB fits rely on unmeasured parts, the SD
card face is unknown, and no dedicated USB/wire strain-relief geometry is modelled.

## 8. Optional loose wiring deck (not part of the base)

`electronics_platform` / `electronics_platform_print` is a separate insert for loose bench wiring,
not an exact-fit cradle and not part of the printed base. Numbers below are **design choices**:

| Feature | Value | Basis |
|---|---:|---|
| Plate | 110.00 x 60.00 x 1.20 mm | DESIGN, two 0.60 mm extrusions |
| Central pass-through | 40.00 x 30.00 mm | DESIGN, wiring/header access |
| Legs | 3.60 mm high, 6.00 mm square posts | DESIGN, 3 x 1.20 mm and 5 x 1.20 mm extrusions |
| Deck top height | 6.00 mm above the floor | derived `floor_t + deck_leg_h + deck_t` |
| Headroom under evidence platform | 12.00 mm | derived `platform_z - deck_top_z` |
| Clearance to switch towers | 2.90 mm in X and 2.90 mm in Y | derived `deck_x0 - (tower_inset + tower_x)` |

Mesh: **6994.24 mm³**, 288 triangles, 1 body, 0 degenerate, 0 non-manifold. Sliced mass **8.400 g**,
recorded in `simple_wiring_platform_slice_results.json` and **excluded** from the 93.780 g enclosure
total because the deck is optional.

The plate prints flat with the posts upward, so the 40 x 30 mm opening needs no bridge. Retention,
module placement, connector access and wire bend radius are **UNVERIFIED**: the deck is deliberately
not module-specific, and `enclosure_fit_matrix.py` reports all three as UNVERIFIED/NEEDS_INFO rather
than a fit pass.

## 9. BLOCKED — nothing below is verified

1. Keypad body thickness, button field and front ribbon exit; the 1.6 mm pad is assumed.
2. Evidence weight, and four switches' operating/release forces. Only two roller switches are on
   hand; the 21 × 6 × 10 mm switch body is now MEASURED, but the 9.5 mm hole pitch,
   2 mm lever height and 3 mm terminal layout still need one complete switch in hand.
3. LDR module plan size is MEASURED at 31 × 14 mm and `ldr_tray_print` matches it; the package
   height above the PCB is still assumed and must be checked before gluing the module in.
4. Header pin-tail length against the 2.4 mm cradle clearance.
5. Reed 16 × 3 mm, magnet 20 × 5 × 2 mm, magnetisation axis, and pull-in/drop-out at 1.2 mm.
6. Solvent-weld positioning and strength for both sensor brackets.
7. Rear USB-C inlet against the real cable: receptacle height, plug overmold, 11 mm bridge, and
   the foam light seal. The fitted board is a CH343 USB-C clone, not the official two-micro-USB
   board, so the DXF fixes the outline but not the connector.
8. Clip engagement, 0.30 mm lip fit, ABS shrinkage and warp - print the 18.00 g coupon first.
9. Printed mass, light-tightness at the lid seam/LED holes/inlet, and LDR dark/bright millivolts.
10. Full firmware has not been flashed with modules attached; the board's `5V` pin reads 59 mV on
    USB and must not be used as a supply output.

`collision_coupon` and `collision_lid_base` report −0.000 mm³ with 112/208 triangles: those are
**seating-contact artifacts, not fit passes**. Fit is only established by the printed coupon.
