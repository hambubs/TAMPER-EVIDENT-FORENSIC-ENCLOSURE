# Printing the enclosure in ABS — 26MSDFR022

Five parts, no supports, no press fits. Everything below comes from the live Orca presets
(`abs_functional` process, `wol3d ABS` filament) as they exist on this machine — not from a
catalogue. Anything not measured is marked UNVERIFIED.

## 1. What to print

| Part | Orca mass (g) | Time | Print orientation in the STL |
|---|---:|---|---|
| `hardware/enclosure_stl/base.stl` | 54.380 | 3 h 07 m | open side up |
| `hardware/enclosure_stl/lid_print.stl` | 22.120 | 1 h 24 m | top face down, bosses up |
| `hardware/enclosure_stl/switch_platform_print.stl` | 10.150 | 1 h 01 m | as modelled, pegs up |
| `hardware/enclosure_stl/evidence_platform_print.stl` | 10.210 | 1 h 01 m | underside up, tubes up |
| `hardware/enclosure_stl/reed_holder_print.stl` | 0.960 | 7 m | as modelled, channel open up |
| **total** | **97.820** | ≈ 6 h 41 m | |

Both `*_print` STLs are already rotated so their bosses and tubes grow upward: nothing needs
support, and the print orientation is not a free choice. The live preset uses a **15 mm outer
brim** and a 2-loop skirt; they add 8.22 g to the total and are peeled off after printing. Without
them the five parts are 89.59 g (see `MEASUREMENT_TABLE.md` rows 54–61). The 100 g target is met
as sliced, with 2.18 g of margin.

Slice the mass yourself before printing:

```powershell
python hardware/slice_evidence_box.py --tag abs
```

## 2. Process settings (from the live preset dump)

| Setting | Value |
|---|---|
| Nozzle / first layer | 260 °C / 265 °C |
| Bed (first layer) | 110 °C |
| Layer height | 0.24 mm |
| Line width | 0.6 mm |
| Wall loops | 5 |
| Sparse infill | 35 % gyroid |
| Top / bottom shells | 5 / 4 layers |
| Support | off |
| Skirt / brim | 2 loops / 15 mm outer-only |
| Bed type named in the preset | Cool Plate |

The bed-type name in the preset says *Cool Plate* at 110 °C. That combination has not been
verified against the fitted bed surface on this printer — **UNVERIFIED**. If ABS is not sticking
or the part corners lift, check the bed type and adhesion before changing the model.

## 3. Practical notes

- **ABS and this printer:** the parts are large flat plates with 1.2 mm walls. Corner lift is the
  usual failure; the 15 mm brim is there for that. Print the base first (it is the largest and
  most time-consuming part) before committing to the others.
- **Small part:** `reed_holder_print` is 0.55 g of material with a 9.9 × 20 mm footprint. Print it
  on the same plate as the switch platform if adhesion is marginal; the slicer will keep the
  skirt apart.
- **No shrinkage correction is modelled.** The fit clearances (0.3 mm lip, 0.3 mm per side in the
  cups, 0.7 mm radial on the guide pegs) absorb ordinary ABS shrinkage, but the real number is a
  measurement, not an assumption — record it in `MEASUREMENT_TABLE.md` row 53.
- **Nozzle size matters:** the modelled 1.2 mm walls are two 0.6 mm extrusions. A 0.4 mm nozzle
  with the same preset changes every clearance and must be re-sliced and re-checked; do not
  re-use the masses in this file.

## 4. What this file does not prove

Sliced mass is not weighed mass, and a slicer cannot certify fit, strength or creep. The
checks in `hardware/evidence_box_checks.py` prove derived geometry and mesh integrity only.
See `hardware/EVIDENCE_BOX.md` §9 for the full list of what remains UNVERIFIED.
