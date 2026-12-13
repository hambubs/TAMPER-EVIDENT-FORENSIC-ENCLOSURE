/*
  26MSDFR022 — simple single-chamber evidence box
  OpenSCAD 2021.01

  This is a SEPARATE design from custody_vault_light.scad. The old file remains
  the 100 g thin-wall package. This box is the "solid feel" alternative requested
  by the user; it does NOT meet the old 100 g clause without shrinking or thinning.

  SOURCE / STATUS OF EVERY NUMBER
  - Printer bed 205 x 220 mm, 0.6 mm nozzle: hardware/LIGHTWEIGHT_ENCLOSURE_SPEC.md:5-7.
  - ESP32-S3-DevKitC-1 62.74 x 25.40 mm: Espressif DXF_ESP32-S3-DevKitC-1_V1.1_20220429.pdf,
    cited in custody_vault_light.scad:29-30.
  - Keypad 76 x 69 mm, ribbon 21 mm wide: user message, 11 Dec 2026. DESIGN INPUT.
  - Evidence 155 x 75 x 16 mm, power bank 105 x 55 x 25 mm, microSD 42 x 24 mm,
    DS3231 38 x 22 mm, ADXL 20 x 16 mm, lever switch 21 x 11 x 8 mm,
    reed 16 x 3 mm, magnet 12 x 7 x 3 mm: inherited envelopes from
    custody_vault_light.scad:21-44. UNVERIFIED clones; measure before printing.
  - 5 mm LEDs: user message. DESIGN INPUT.
  - Wall 2.0 mm, floor 2.0 mm, lid 3.0 mm, platform 3.0 mm, 3 mm corner radius:
    DESIGN CHOICES for rigidity and de-sharping, not measured strengths.
  - 0.30 mm FDM clearance, 2.5 mm M3 pilot in ABS, 0.8 mm reed/magnet gap:
    DESIGN TARGETS. Print the coupon and measure; they are not certified fits.

  NO physical fit, strength, light-tightness, switch actuation or magnetic closure
  is claimed until the printed coupon/assembly is measured.
*/

part = "assembly";
$fn = 48;

// ---------------------------------------------------------------------------
// 1. Shell
// ---------------------------------------------------------------------------
box_x = 190;              // DESIGN: 180 platform + 2*2 wall + 2*3 side gap
box_y = 120;              // DESIGN: 110 platform + 2*2 wall + 2*3 side gap
base_h = 60;              // DESIGN: 2 floor + 25 power bank + 5 clear + 3 platform + 16 evidence + 9 headroom
wall_t = 2.0;             // DESIGN: solid-feel wall; old 100 g design used 0.6
floor_t = 2.0;            // DESIGN
lid_t = 3.0;              // DESIGN
corner_r = 3.0;           // DESIGN: de-sharp vertical corners
printable_x = 205;        // Orca machine JSON / LIGHTWEIGHT_ENCLOSURE_SPEC.md:6
printable_y = 220;        // same

// ---------------------------------------------------------------------------
// 2. Lid lip and retention
// ---------------------------------------------------------------------------
lip_h = 4.0;              // DESIGN: labyrinth depth
lip_t = 1.2;              // DESIGN: printable lip wall
lip_clear = 0.30;         // DESIGN TARGET: FDM sliding clearance, UNVERIFIED
screw_block = 12.0;       // DESIGN: 12 x 12 x 12 corner block
screw_pilot_d = 2.5;      // DESIGN TARGET: M3 self-tapping in ABS, UNVERIFIED
screw_clear_d = 3.4;      // ISO M3 clearance
screw_cs_d = 6.5;         // ISO M3 flat-head head diameter
screw_cs_h = 1.8;         // ISO M3 flat-head head height
screw_positions = [[8, 8], [182, 8], [8, 112], [182, 112]];

// ---------------------------------------------------------------------------
// 3. Keypad on lid (user input)
// ---------------------------------------------------------------------------
keypad_w = 76;            // user message
keypad_d = 69;            // user message
keypad_recess = 1.6;      // ASSUMED pad thickness; user "1-2 mm" recess
keypad_recess_r = 2.0;    // DESIGN
backer_t = 1.6;           // DESIGN: separate keypad seat, prints flat
backer_overlap = 2.0;     // DESIGN: glue land around the 76 x 69 opening
ribbon_w = 21;            // user message
ribbon_slot_w = ribbon_w + 1.0;   // DESIGN: 0.5 mm each side
ribbon_slot_d = 1.6;      // DESIGN: ribbon thickness clearance

// ---------------------------------------------------------------------------
// 4. Internal components (inherited, UNVERIFIED)
// ---------------------------------------------------------------------------
evidence_x = 155;
evidence_y = 75;
evidence_z = 16;
powerbank_x = 105;
powerbank_y = 55;
powerbank_z = 25;
esp_x = 62.74;            // Espressif drawing
esp_y = 25.40;            // Espressif drawing
sd_x = 42;
sd_y = 24;
rtc_x = 38;
rtc_y = 22;
adxl_x = 20;
adxl_y = 16;
lever_x = 21;
lever_y = 11;
lever_z = 8;
reed_length = 16;
reed_d = 3;
magnet_x = 12;
magnet_y = 7;
magnet_z = 3;

// ---------------------------------------------------------------------------
// 5. Platform and corner switches
// ---------------------------------------------------------------------------
platform_x = 180;         // DESIGN: 155 evidence + 2*12.5
platform_y = 110;         // DESIGN: 75 evidence + 2*17.5
platform_t = 3.0;         // DESIGN
platform_clear = 5.0;     // DESIGN: gap above 25 mm power bank
platform_z = floor_t + powerbank_z + platform_clear;   // 32
lever_clear = 0.5;        // DESIGN: gap from lever to platform underside
lever_t = 2.0;            // inherited lever thickness estimate, UNVERIFIED
tower_x = 22;             // DESIGN: switch body 21 + 1
tower_y = 12;             // DESIGN: switch body 11 + 1
tower_top_z = platform_z - lever_clear - lever_t - lever_z; // 21.5
tower_h = tower_top_z - floor_t;                            // 19.5
tower_plate_t = 3.0;      // DESIGN
tower_wall = 2.0;         // DESIGN
platform_supports = [[37, 11], [153, 11], [37, 109], [153, 109]]; // lever tips

// ---------------------------------------------------------------------------
// 6. Reed / magnet
// ---------------------------------------------------------------------------
reed_center_x = box_x / 2;                 // 95
reed_center_y = 12;                        // DESIGN: inboard of lid lip
reed_slot_x = reed_length + 0.6;           // 16.6, DESIGN clearance
reed_slot_y = reed_d + 0.6;                // 3.6
reed_slot_z = reed_d + 0.6;                // 3.6
reed_slot_z0 = 48.2;                       // DESIGN: shelf 48..52, slot 48.2..51.8
reed_gap = 0.8;                            // DESIGN TARGET, coupon test
magnet_boss_d = 16;                        // DESIGN
magnet_boss_h = 7.4;                       // DESIGN: 3.2 pocket + 4.2 roof
magnet_pocket_x = magnet_x + 0.6;          // 12.6
magnet_pocket_y = magnet_y + 0.6;          // 7.6
magnet_pocket_z = magnet_z + 0.2;          // 3.2

// ---------------------------------------------------------------------------
// 7. LDR tunnel (no wall hole)
// ---------------------------------------------------------------------------
ldr_x = 170;              // DESIGN: rear-right, inboard of corner block
ldr_y = 113;              // DESIGN: against rear wall inner face y=118
ldr_od = 10;              // DESIGN
ldr_id = 6;               // GL5528 5 mm + 1 mm clearance
ldr_top_z = 55.7;         // DESIGN: 0.3 mm below lid lip
ldr_bottom_z = 51.0;      // DESIGN: above evidence top 51
ldr_bore_z0 = 51.5;       // LDR sits on this blind floor

// ---------------------------------------------------------------------------
// 8. LEDs
// ---------------------------------------------------------------------------
led_x = [60, 130];        // DESIGN: front face, symmetric
led_z = 22;               // DESIGN: below platform, above floor
led_hole_d = 5.1;         // 5 mm LED + 0.1 clearance
led_recess_d = 6.0;       // 5.9 mm flange clearance
led_recess_h = 1.2;

// ---------------------------------------------------------------------------
// 9. Electronics area
// ---------------------------------------------------------------------------
electronics_x0 = 114;     // DESIGN: 1 mm clear of 105 mm power bank at x=8..113
electronics_x1 = 188;     // inner right wall
cover_clear = 0.30;       // DESIGN: wall clearance so the cover is not a press fit
cover_z = 8.0;            // DESIGN: above 4.84 mm cradle rails
cover_t = 2.0;            // DESIGN
cover_post_d = 6.0;       // DESIGN
cover_post_h = cover_z - floor_t - 0.1; // 0.1 mm gap; screws clamp the cover
cover_screws = [[118, 8], [158, 8], [118, 112], [158, 112]];
cover_cutouts = [[161, 3, 27, 16], [161, 101, 27, 16]]; // clear the right switch towers
cover_notch = [114, 23, 10, 10]; // x,y,w,d for ESP32 USB-C cable

// ---------------------------------------------------------------------------
// 10. Derived
// ---------------------------------------------------------------------------
inner_x = box_x - 2 * wall_t;              // 186
inner_y = box_y - 2 * wall_t;              // 116
inner_r = corner_r - wall_t;               // 1
platform_top_z = platform_z + platform_t;  // 35
evidence_top_z = platform_top_z + evidence_z; // 51
headroom = base_h - evidence_top_z;        // 9
side_gap_x = (box_x - 2 * wall_t - platform_x) / 2; // 3
side_gap_y = (box_y - 2 * wall_t - platform_y) / 2; // 3

assert(platform_x + 2 * wall_t + 2 * side_gap_x == box_x);
assert(platform_y + 2 * wall_t + 2 * side_gap_y == box_y);
assert(evidence_top_z <= base_h - 5, "Evidence has less than 5 mm headroom");
assert(platform_z >= floor_t + powerbank_z + 3, "Platform too close to power bank");
assert(tower_top_z >= floor_t + 10, "Switch tower too short");
assert(box_x <= printable_x && box_y <= printable_y, "Box exceeds bed");
assert(keypad_w < box_x - 2 * 4 && keypad_d < box_y - 2 * 4, "Keypad recess too close to edge");
assert(reed_slot_x <= 2 * (reed_center_x - 2) && reed_slot_y <= 2 * (reed_center_y - 1),
       "Reed slot breaks out of bracket");

// ---------------------------------------------------------------------------
// 11. 2D helpers
// ---------------------------------------------------------------------------
module rrect(x, y, r) {
  assert(r >= 0 && r < min(x, y) / 2 + 1e-6);
  offset(r = r) square([x - 2 * r, y - 2 * r], center = true);
}

module rounded_slab(x, y, z, t, r) {
  translate([x, y, z]) linear_extrude(height = t) rrect(x, y, r);
}

// ---------------------------------------------------------------------------
// 12. Base shell
// ---------------------------------------------------------------------------
module base_shell() {
  difference() {
    translate([box_x / 2, box_y / 2, 0])
      linear_extrude(height = base_h) rrect(box_x, box_y, corner_r);
    translate([box_x / 2, box_y / 2, floor_t])
      linear_extrude(height = base_h - floor_t + 1)
        rrect(inner_x, inner_y, inner_r);
  }
}

module corner_blocks() {
  for (p = screw_positions)
    translate([p[0] - screw_block / 2, p[1] - screw_block / 2, base_h - screw_block])
      cube([screw_block, screw_block, screw_block]);
}

module switch_tower(x0, y0, dir) {
  // Hollow 22 x 12 tower, 2 mm walls, 3 mm top plate.
  translate([x0, y0, floor_t]) difference() {
    cube([tower_x, tower_y, tower_h]);
    translate([tower_wall, tower_wall, 0.1])
      cube([tower_x - 2 * tower_wall, tower_y - 2 * tower_wall, tower_h - 0.1]);
  }
  translate([x0, y0, tower_top_z]) difference() {
    cube([tower_x, tower_y, tower_plate_t]);
    // M2 clearance slots allow 21 x 11 switch bodies with unknown hole pitch.
    for (sx = [7, 16.5])
      translate([sx, tower_y / 2, -0.1]) hull() {
        translate([-1, 0, 0]) cylinder(d = 2.2, h = tower_plate_t + 0.2);
        translate([1, 0, 0]) cylinder(d = 2.2, h = tower_plate_t + 0.2);
      }
  }
}

module switch_towers() {
  for (p = [[5, 5, 1], [163, 5, -1], [5, 103, 1], [163, 103, -1]])
    switch_tower(p[0], p[1], p[2]);
}

module reed_bracket() {
  // Shelf on the front wall. Slot opens to the inside; no through-wall hole.
  translate([reed_center_x - 15, wall_t, 48])
    cube([30, 16, 4]);
}

module ldr_tube() {
  translate([ldr_x, ldr_y, ldr_bottom_z])
    cylinder(d = ldr_od, h = ldr_top_z - ldr_bottom_z);
}

module powerbank_cradle() {
  // Four 6 x 6 x 4 corner blocks outside the 105 x 55 footprint.
  for (p = [[2, 29], [113, 29], [2, 90], [113, 90]])
    translate([p[0], p[1], floor_t]) cube([6, 6, 4]);
}

// Drop-in PCB cradle, reused from custody_vault_light.scad:340-357.
// Cover above supplies vertical retention through foam pads.
module pcb_cradle(x, y, length, width) {
  rail_t = 1.2;
  rail_h = 4.0;
  cradle_floor_t = 0.84;
  cradle_clearance = 0.35;
  pcb_corner_cut = 2.0;
  floor_x = length + 4;
  floor_y = width + 2 * cradle_clearance + 2 * rail_t;
  assert(pcb_corner_cut > 0 && pcb_corner_cut <= min(length, width) / 2);
  translate([x, y, floor_t]) {
    cube([floor_x, floor_y, cradle_floor_t]);
    difference() {
      union() {
        for (ry = [0, floor_y - rail_t])
          translate([0, ry, cradle_floor_t - 0.1])
            cube([floor_x, rail_t, rail_h + 0.1]);
        translate([floor_x - rail_t, 0, cradle_floor_t - 0.1])
          cube([rail_t, floor_y, rail_h + 0.1]);
      }
      for (side = [0, 1])
        translate([-0.01, side == 0 ? rail_t : floor_y - rail_t,
                   cradle_floor_t - 0.01])
          intersection() {
            cylinder(r = pcb_corner_cut, h = rail_h + 0.11);
            translate([0.01, side == 0 ? -pcb_corner_cut : -0.01, 0])
              cube([pcb_corner_cut, pcb_corner_cut, rail_h + 0.11]);
          }
    }
  }
}

module pcb_cradles() {
  pcb_cradle(118, 13.5, esp_x, esp_y);
  pcb_cradle(118, 48.5, sd_x, sd_y);
  pcb_cradle(118, 80.5, rtc_x, rtc_y);
  pcb_cradle(162, 80.5, adxl_x, adxl_y);
}

module cover_posts() {
  for (p = cover_screws)
    translate([p[0], p[1], floor_t]) cylinder(d = cover_post_d, h = cover_post_h);
}

module base() {
  difference() {
    union() {
      base_shell();
      corner_blocks();
      switch_towers();
      reed_bracket();
      ldr_tube();
      powerbank_cradle();
      pcb_cradles();
      cover_posts();
    }

    // Blind M3 pilot holes in the corner blocks.
    for (p = screw_positions)
      translate([p[0], p[1], base_h - screw_block + 0.5])
        cylinder(d = screw_pilot_d, h = screw_block - 0.4);

    // Front LED holes and external flange recesses.
    for (x = led_x) {
      translate([x, -0.1, led_z]) rotate([-90, 0, 0])
        cylinder(d = led_hole_d, h = wall_t + 0.2);
      translate([x, -0.1, led_z]) rotate([-90, 0, 0])
        cylinder(d = led_recess_d, h = led_recess_h);
    }

    // Reed slot: open to the chamber, closed toward the outside wall.
    translate([reed_center_x - reed_slot_x / 2, 6, reed_slot_z0])
      cube([reed_slot_x, 12.1, reed_slot_z]);

    // LDR blind bore: opens upward only; wall behind stays closed.
    translate([ldr_x, ldr_y, ldr_bore_z0])
      cylinder(d = ldr_id, h = ldr_top_z - ldr_bore_z0 + 0.2);

    // Electronics-cover post pilot holes.
    for (p = cover_screws)
      translate([p[0], p[1], cover_z - 5])
        cylinder(d = 2.5, h = 5.1);
  }
}

// ---------------------------------------------------------------------------
// 13. Lid
// ---------------------------------------------------------------------------
module lid_shell() {
  translate([box_x / 2, box_y / 2, base_h])
    linear_extrude(height = lid_t) rrect(box_x, box_y, corner_r);
}

module lid_lip() {
  lip_outer_x = inner_x - 2 * lip_clear;
  lip_outer_y = inner_y - 2 * lip_clear;
  lip_outer_r = inner_r - lip_clear;
  lip_inner_x = lip_outer_x - 2 * lip_t;
  lip_inner_y = lip_outer_y - 2 * lip_t;
  lip_inner_r = max(0.01, lip_outer_r - lip_t);
  translate([box_x / 2, box_y / 2, base_h - lip_h])
    difference() {
      linear_extrude(height = lip_h)
        rrect(lip_outer_x, lip_outer_y, lip_outer_r);
      translate([0, 0, -0.1])
        linear_extrude(height = lip_h + 0.2)
          rrect(lip_inner_x, lip_inner_y, lip_inner_r);
    }
}

module ribbon_tunnel() {
  translate([box_x / 2 - 15, box_y / 2 + keypad_d / 2 - 7, base_h - 8])
    difference() {
      cube([30, 14, 8]);
      translate([2, 2, -0.1]) cube([26, 10, 8.2]);
    }
}

// Separate 1.6 mm backer, glued to the lid underside after the lid is printed
// top-face-down. It gives the keypad a flat seat without a 76 x 69 bridge.
module keypad_backer() {
  difference() {
    translate([box_x / 2 - keypad_w / 2 - backer_overlap,
               box_y / 2 - keypad_d / 2 - backer_overlap,
               base_h - backer_t])
      cube([keypad_w + 2 * backer_overlap,
            keypad_d + 2 * backer_overlap, backer_t]);
    // Clear the ribbon tunnel footprint. The tunnel's top rim, not the backer,
    // supports the keypad's rear centre; a full backer would intersect the
    // tunnel's 2 mm walls.
    translate([box_x / 2 - 15, box_y / 2 + keypad_d / 2 - 7, base_h - backer_t - 0.1])
      cube([30, 9.1, backer_t + 0.2]);
  }
}

module magnet_boss() {
  translate([reed_center_x, reed_center_y, base_h - magnet_boss_h])
    difference() {
      cylinder(d = magnet_boss_d, h = magnet_boss_h);
      translate([-magnet_pocket_x / 2, -magnet_pocket_y / 2, -0.1])
        cube([magnet_pocket_x, magnet_pocket_y, magnet_pocket_z + 0.1]);
    }
}

module lid_print() {
  // Flip so the visible top face is on the bed and the lip, tunnel and magnet
  // boss all grow upward. No support is needed in this orientation.
  translate([0, box_y, base_h + lid_t]) rotate([180, 0, 0]) lid();
}

module lid() {
  difference() {
    union() {
      lid_shell();
      lid_lip();
      ribbon_tunnel();
      magnet_boss();
    }

    // Keypad opening is cut through the lid; a separate 1.6 mm backer is glued
    // underneath. This removes the 76 x 69 bridge that made the lid unprintable
    // top-face-down. Keypad face sits lid_t - pad_thickness below the rim.
    translate([box_x / 2, box_y / 2, base_h - 0.1])
      linear_extrude(height = lid_t + 0.2)
        rrect(keypad_w, keypad_d, keypad_recess_r);

    // Ribbon slot through the remaining lid skin at the keypad's rear edge.
    translate([box_x / 2 - ribbon_slot_w / 2,
               box_y / 2 + keypad_d / 2 - ribbon_slot_d / 2,
               base_h - 0.1])
      cube([ribbon_slot_w, ribbon_slot_d, lid_t + 0.2]);

    // M3 clearance and countersink.
    for (p = screw_positions) {
      translate([p[0], p[1], base_h - 0.1])
        cylinder(d = screw_clear_d, h = lid_t + 0.2);
      translate([p[0], p[1], base_h + lid_t - screw_cs_h])
        cylinder(d1 = screw_cs_d, d2 = screw_clear_d, h = screw_cs_h + 0.1);
    }

    // Remove lip at the four corner blocks; the block top is the seal face.
    for (p = screw_positions)
      translate([p[0] - 8, p[1] - 8, base_h - lip_h - 0.1])
        cube([16, 16, lip_h + 0.2]);
  }
}

// ---------------------------------------------------------------------------
// 14. Platform
// ---------------------------------------------------------------------------
module platform() {
  difference() {
    translate([box_x / 2, box_y / 2, platform_z])
      linear_extrude(height = platform_t) rrect(platform_x, platform_y, 3);

    // Switch lever cups on the underside; 1.5 mm skin remains.
    for (p = platform_supports)
      translate([p[0], p[1], platform_z - 0.1])
        cylinder(d = 10, h = platform_t - 1.5 + 0.2);

    // Rear ribbon notch.
    translate([box_x / 2 - 15, box_y - 15, platform_z - 0.1])
      cube([30, 10.2, platform_t + 0.2]);

    // Front finger notch.
    translate([box_x / 2 - 10, 4.9, platform_z - 0.1])
      cube([20, 10.2, platform_t + 0.2]);
  }
}

// ---------------------------------------------------------------------------
// 15. Electronics cover
// ---------------------------------------------------------------------------
module electronics_cover() {
  difference() {
    translate([electronics_x0, wall_t + cover_clear, cover_z])
      cube([electronics_x1 - electronics_x0 - cover_clear,
            inner_y - 2 * cover_clear, cover_t]);
    for (p = cover_screws) {
      translate([p[0], p[1], cover_z - 0.1])
        cylinder(d = 3.4, h = cover_t + 0.2);
      translate([p[0], p[1], cover_z + cover_t - 1.2])
        cylinder(d = 6.5, h = 1.3);
    }
    translate([cover_notch[0], cover_notch[1], cover_z - 0.1])
      cube([cover_notch[2], cover_notch[3], cover_t + 0.2]);
    for (c = cover_cutouts)
      translate([c[0], c[1], cover_z - 0.1])
        cube([c[2], c[3], cover_t + 0.2]);
  }
}

// ---------------------------------------------------------------------------
// 16. Interface coupon: lid lip + M3 pilot + reed/magnet + switch cup + ribbon slot
//     Print this before the 242 g box. It is ~19 g and tests the fits that
//     geometry alone cannot prove.
// ---------------------------------------------------------------------------
coupon_x = 50;
coupon_y = 40;
coupon_base_h = 16;
coupon_wall = 3;
coupon_floor = 3;
coupon_lip_t = 1.2;
coupon_clear = 0.30;
coupon_screw = [9, 9];
coupon_block = 12;
coupon_block_x0 = 3;
coupon_block_y0 = 3;
coupon_reed_x = 35;
coupon_reed_y = 15.8;
coupon_switch_x0 = 3;
coupon_switch_y0 = 25;
coupon_ribbon_x0 = 20;
coupon_ribbon_y0 = 30;

module coupon_base() {
  difference() {
    union() {
      cube([coupon_x, coupon_y, coupon_base_h]);
      // Screw block fused to the corner walls.
      translate([coupon_block_x0, coupon_block_y0, coupon_floor])
        cube([coupon_block, coupon_block, coupon_base_h - coupon_floor]);
      // Reed shelf on the right wall.
      translate([20, 14, 4]) cube([30, 10, 4]);
      // Switch mounting plate on the floor.
      translate([coupon_switch_x0, coupon_switch_y0, coupon_floor])
        cube([22, 12, 3]);
    }
    // Pocket.
    translate([coupon_wall, coupon_wall, coupon_floor])
      cube([coupon_x - 2 * coupon_wall, coupon_y - 2 * coupon_wall,
            coupon_base_h - coupon_floor + 1]);
    // M3 pilot, blind.
    translate([coupon_screw[0], coupon_screw[1], coupon_floor + 1.5])
      cylinder(d = 2.5, h = coupon_base_h - coupon_floor - 1.4);
    // Reed slot: 16.6 x 3.6 x 3.6, open to the pocket side.
    translate([coupon_reed_x - 8.3, 14, 4.2])
      cube([16.6, 3.7, 3.6]);
    // M2 switch slots.
    for (sx = [8, 17.5])
      translate([coupon_switch_x0 + sx, coupon_switch_y0 + 6, coupon_floor - 0.1])
        hull() {
          translate([-1, 0, 0]) cylinder(d = 2.2, h = 3.2);
          translate([1, 0, 0]) cylinder(d = 2.2, h = 3.2);
        }
  }
}

module coupon_lid() {
  difference() {
    union() {
      translate([0, 0, coupon_base_h]) cube([coupon_x, coupon_y, 3]);
      // Lip ring, 1.2 mm, 4 mm deep, 0.3 mm clearance to the 44 x 34 pocket.
      translate([coupon_x / 2, coupon_y / 2, coupon_base_h - 4])
        difference() {
          linear_extrude(height = 4)
            rrect(coupon_x - 2 * coupon_wall - 2 * coupon_clear,
                  coupon_y - 2 * coupon_wall - 2 * coupon_clear, 0.7);
          translate([0, 0, -0.1])
            linear_extrude(height = 4.2)
              rrect(coupon_x - 2 * coupon_wall - 2 * coupon_clear - 2 * coupon_lip_t,
                    coupon_y - 2 * coupon_wall - 2 * coupon_clear - 2 * coupon_lip_t, 0.05);
        }
      // Magnet boss on the lid underside.
      translate([coupon_reed_x, coupon_reed_y, coupon_base_h - magnet_boss_h])
        difference() {
          cylinder(d = magnet_boss_d, h = magnet_boss_h);
          translate([-magnet_pocket_x / 2, -magnet_pocket_y / 2, -0.1])
            cube([magnet_pocket_x, magnet_pocket_y, magnet_pocket_z + 0.1]);
        }
    }
    // Remove lip at the screw block; the block top is the seal face.
    translate([0, 0, coupon_base_h - 4.1]) cube([16, 16, 4.2]);
    // M3 clearance + countersink.
    translate([coupon_screw[0], coupon_screw[1], coupon_base_h - 0.1])
      cylinder(d = 3.4, h = 3.2);
    translate([coupon_screw[0], coupon_screw[1], coupon_base_h + 3 - 1.8])
      cylinder(d1 = 6.5, d2 = 3.4, h = 1.9);
    // Ribbon slot 22 x 1.6 through the lid.
    translate([coupon_ribbon_x0, coupon_ribbon_y0, coupon_base_h - 0.1])
      cube([22, 1.6, 3.2]);
  }
}

module coupon_lid_print() {
  // Same flip as the full lid: flat top face on the bed, lip and boss upward.
  translate([0, coupon_y, coupon_base_h + 3]) rotate([180, 0, 0]) coupon_lid();
}

// ---------------------------------------------------------------------------
// 17. Assembly / collision exports
// ---------------------------------------------------------------------------
module assembly() {
  base();
  lid();
  keypad_backer();
  platform();
  electronics_cover();
}

module collision_lid_base() {
  intersection() {
    base();
    lid();
  }
}

module collision_platform_base() {
  intersection() {
    base();
    platform();
  }
}

module collision_platform_lid() {
  intersection() {
    lid();
    platform();
  }
}

module collision_cover_base() {
  intersection() {
    base();
    electronics_cover();
  }
}

module collision_coupon() {
  intersection() {
    coupon_base();
    coupon_lid();
  }
}

module collision_backer_tunnel() {
  intersection() {
    keypad_backer();
    ribbon_tunnel();
  }
}

module exploded() {
  base();
  translate([0, 0, 12]) electronics_cover();
  translate([0, 0, 40]) platform();
  translate([0, 0, 70]) keypad_backer();
  translate([0, 0, 80]) lid();
}

if (part == "base") base();
else if (part == "lid") lid();
else if (part == "lid_print") lid_print();
else if (part == "keypad_backer") keypad_backer();
else if (part == "platform") platform();
else if (part == "electronics_cover") electronics_cover();
else if (part == "collision_lid_base") collision_lid_base();
else if (part == "collision_platform_base") collision_platform_base();
else if (part == "collision_platform_lid") collision_platform_lid();
else if (part == "collision_cover_base") collision_cover_base();
else if (part == "collision_coupon") collision_coupon();
else if (part == "collision_backer_tunnel") collision_backer_tunnel();
else if (part == "coupon_base") coupon_base();
else if (part == "coupon_lid") coupon_lid();
else if (part == "coupon_lid_print") coupon_lid_print();
else if (part == "exploded") exploded();
else assembly();
