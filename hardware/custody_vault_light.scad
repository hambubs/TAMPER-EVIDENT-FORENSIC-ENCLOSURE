/*
  26MSDFR022 — lightweight screwless forensic custody enclosure
  OpenSCAD 2021.01; no screws, inserts, standoffs or flexing lid snaps.

  Manufacturing sources:
  - Ender 3 / Klipper / direct drive / 0.6 mm nozzle; Orca 205 x 220 mm area:
    CrackTheUncrackable/SUMMARY.md:5-12,52 and live Orca machine JSON.
  - functional_pla: 0.28 mm layers, 0.6 mm line widths:
    Orca user/default/process/functional_pla.json:23,26,58.
  - PLA density for the separate mass bound: Orca G-code dump line 6856 = 1.24 g/cm^3.

  All dimensions are mm. Component envelopes and fits inherited from
  custody_vault_snap.scad remain ASSUMED until the physical parts are measured.
  Thin walls are enclosure panels, not certified impact-resistant armour.
*/

part = "assembly";
$fn = 40;

// Component envelopes: inherited assumptions, except the cited ESP32 dimensions.
evidence_x = 155;
evidence_y = 75;
evidence_z = 16;
powerbank_x = 105;
powerbank_y = 55;
powerbank_z = 25;
keypad_cut_x = 70;
keypad_cut_z = 32;
esp_x = 62.74;       // Espressif DXF_ESP32-S3-DevKitC-1_V1.1_20220429.pdf
esp_y = 25.40;       // same authority; other module sizes below are UNVERIFIED clones
adxl_x = 20;
adxl_y = 16;
rtc_x = 38;
rtc_y = 22;
sd_x = 42;
sd_y = 24;
reed_length = 16;
reed_diameter = 3;
magnet_x = 12;
magnet_y = 7;
magnet_z = 3;
lever_switch_x = 21;
lever_switch_y = 11;
lever_switch_z = 8;

// Printer-derived geometry: formulas, not independently measured print results.
extrusion_w = 0.6;
layer_h = 0.28;
printable_x = 205;
printable_y = 220;
wall = extrusion_w;
rib = 3 * extrusion_w;
floor_t = 3 * layer_h;
divider_t = extrusion_w;
lid_top_t = 2 * layer_h;
service_cover_t = 2 * layer_h;
deck_t = 4 * layer_h;
tray_t = 3 * layer_h;
cradle_floor_t = 3 * layer_h;
lid_rim_t = 2 * extrusion_w;

// Retained enclosure/layout parameters from the validated earlier layout.
evidence_clearance = 5;
service_clearance = 3;
base_h = 50;
lid_rim_h = 6;
lid_rib_h = 1.8;
lid_overhang = 4;
service_cover_top_clearance = 0.30;
module_clearance = 14;
wire_channel = 6;
slide_clearance = 0.30;
cradle_clearance = 0.35;
pcb_corner_cut = 2.0;
grid_pitch = 30;
latch_count = 2;
twist_stem_d = 4.0;
twist_bore_d = 4.3;
twist_lid_clearance = 0.40;
twist_lid_stem_clear_d = 5.0;
twist_handle_length = 18;
twist_handle_width = 4;
twist_handle_t = 2;
bayonet_pin_d = 3.0;
bayonet_pin_length = 10.0;
bayonet_chamber_h = 3.2;
bayonet_slot_length = bayonet_pin_length + 2 * slide_clearance;
bayonet_slot_width = bayonet_pin_d + 2 * slide_clearance;
bayonet_chamber_d = bayonet_pin_length + 2 * slide_clearance;
latch_boss_d = bayonet_chamber_d + 2 * rib;
switch_clearance = 0.40; // total XY allowance; inherited coupon starting point, UNVERIFIED fit
reed_fit_clearance = 0.40; // total length/diameter allowance, UNVERIFIED until measured
front_reed_depth = reed_diameter + 2 * wall;
service_reed_depth = 8;
service_reed_offset = 8;
front_reed_center_y = 1.5;

// Derived envelopes.
inner_x = evidence_x + 2 * evidence_clearance;
evidence_inner_y = evidence_y + 2 * evidence_clearance;
service_inner_y = powerbank_y + 2 * service_clearance;
outer_x = inner_x + 2 * wall;
outer_y = evidence_inner_y + divider_t + service_inner_y + 2 * wall;
service_y0 = wall + evidence_inner_y + divider_t;
service_inner_x = inner_x;
service_deck_z = floor_t + powerbank_z + 2;
cover_bottom_z = base_h - service_cover_t - service_cover_top_clearance;
module_top_z = service_deck_z + deck_t + module_clearance;
tray_x = inner_x - 2 * slide_clearance;
tray_y = evidence_inner_y - 2 * slide_clearance;
switch_a_x = tray_x / 3;
switch_b_x = 2 * tray_x / 3;
switch_y = tray_y / 2;
reed_x = outer_x / 2 - 25;
latch_sites = [[outer_x / 2, wall / 2], [outer_x / 2 - 55, outer_y - wall / 2]];

assert(latch_count == 2 && len(latch_sites) == latch_count);
assert(powerbank_x <= service_inner_x && powerbank_y <= service_inner_y);
assert(module_top_z < cover_bottom_z, "Module envelope collides with service cover");
assert(evidence_z + floor_t + 2 + tray_t < base_h, "Evidence too tall above supported tray");
assert(outer_x + 2 * lid_overhang <= printable_x && outer_y + 2 * lid_overhang <= printable_y,
       "Lid exceeds grounded Orca printable area");
assert(front_reed_depth > wall && service_reed_depth > wall, "Reed boss must reinforce thin wall");
assert(magnet_z > lid_top_t && magnet_z > service_cover_t, "Use a cup; do not recess thin skin");
assert(switch_b_x - switch_a_x > lever_switch_x + switch_clearance, "Evidence switch pockets overlap");
assert(latch_boss_d >= bayonet_chamber_d + 2 * rib, "Bayonet boss lacks radial reinforcement");
assert(wall / 2 + lid_overhang >= twist_lid_stem_clear_d / 2 + wall,
       "Latch keyhole breaks out of the lid edge");

module rectangular_cut(x, y, z, sx, sy, sz) {
  translate([x, y, z]) cube([sx, sy, sz]);
}

module rectangular_frame(sx, sy, width, height) {
  difference() {
    cube([sx, sy, height]);
    translate([width, width, -0.1]) cube([sx - 2 * width, sy - 2 * width, height + 0.2]);
  }
}

module grid_panel(sx, sy, height, pitch) {
  rectangular_frame(sx, sy, rib, height);
  for (x = [pitch:pitch:sx - rib]) translate([x - rib / 2, 0, 0]) cube([rib, sy, height]);
  for (y = [pitch:pitch:sy - rib]) translate([0, y - rib / 2, 0]) cube([sx, rib, height]);
}

// Boss is open from below in assembly orientation; the separate thin skin closes its top.
module magnet_cup(cx, cy) {
  translate([cx - (magnet_x + 2 * rib) / 2, cy - (magnet_y + 2 * rib) / 2, -magnet_z])
    cube([magnet_x + 2 * rib, magnet_y + 2 * rib, magnet_z + 0.1]);
}

module magnet_pocket(cx, cy) {
  translate([cx - magnet_x / 2, cy - magnet_y / 2, -magnet_z - 0.05])
    cube([magnet_x, magnet_y, magnet_z + 0.05]);
}

module reed_bosses() {
  translate([reed_x - reed_length / 2 - rib, 0, base_h - 7 - rib])
    cube([reed_length + 2 * rib, front_reed_depth, reed_diameter + rib]);
  translate([reed_x - reed_length / 2 - rib, outer_y - service_reed_depth, base_h - service_reed_offset - rib])
    cube([reed_length + 2 * rib, service_reed_depth, reed_diameter + rib]);
}

module latch_bosses() {
  for (p = latch_sites) translate([p[0], p[1], base_h - 8]) cylinder(d = latch_boss_d, h = 8);
}

module evidence_switch_pads() {
  for (sx = [switch_a_x, switch_b_x]) {
    translate([wall + slide_clearance + sx - (lever_switch_x + 2 * rib) / 2,
               wall + slide_clearance + switch_y - (lever_switch_y + 2 * rib) / 2, 0])
      cube([lever_switch_x + 2 * rib, lever_switch_y + 2 * rib, floor_t]);
  }
}

module base_shell() {
  // One-extrusion enclosure panels; reinforcing ribs are external to preserve lid-rim clearance.
  difference() {
    cube([outer_x, outer_y, base_h]);
    // Open the entire interior; grid_panel below is the floor, not a duplicate full slab.
    translate([wall, wall, 0]) cube([inner_x, outer_y - 2 * wall, base_h]);
  }
  translate([wall, wall + evidence_inner_y, floor_t])
    cube([inner_x, divider_t, base_h - floor_t]);

  grid_panel(outer_x, outer_y, floor_t, grid_pitch);
  evidence_switch_pads();

  for (x = [0, outer_x / 3, 2 * outer_x / 3, outer_x - rib]) {
    translate([x, -(rib - wall), 0]) cube([rib, rib - wall, base_h]);
    translate([x, outer_y, 0]) cube([rib, rib - wall, base_h]);
  }
  for (y = [outer_y / 3, 2 * outer_y / 3]) {
    translate([-(rib - wall), y, 0]) cube([rib - wall, rib, base_h]);
    translate([outer_x, y, 0]) cube([rib - wall, rib, base_h]);
  }

  // Evidence tray is positively seated at floor_t + 2, not left floating on switch bodies.
  for (x = [wall, outer_x - wall - rib])
    translate([x, wall, floor_t + 2 - rib]) cube([rib, evidence_inner_y, rib]);
  for (y = [wall, wall + evidence_inner_y - rib])
    translate([wall, y, floor_t + 2 - rib]) cube([inner_x, rib, rib]);

  // Deck and service-cover support ledges.
  for (x = [wall, outer_x - wall - rib]) {
    translate([x, service_y0, service_deck_z - rib]) cube([rib, service_inner_y, rib]);
    translate([x, service_y0, cover_bottom_z - rib]) cube([rib, service_inner_y, rib]);
  }
  reed_bosses();
  latch_bosses();
}

module base() {
  difference() {
    base_shell();
    rectangular_cut(outer_x / 2 - wire_channel / 2,
                    wall + evidence_inner_y - 0.1, floor_t + 3,
                    wire_channel, divider_t + 0.2, wire_channel);

    // Reed channels open from the inside; the 0.6 mm outer enclosure face stays closed.
    rectangular_cut(reed_x - (reed_length + reed_fit_clearance) / 2, wall, base_h - 7,
                    reed_length + reed_fit_clearance, front_reed_depth - wall + 0.1,
                    reed_diameter + reed_fit_clearance);
    rectangular_cut(reed_x - (reed_length + reed_fit_clearance) / 2,
                    outer_y - service_reed_depth - 0.1, base_h - service_reed_offset,
                    reed_length + reed_fit_clearance, service_reed_depth - wall + 0.2,
                    reed_diameter + reed_fit_clearance);

    // LDR and LED apertures.
    translate([outer_x / 2 + 28, -0.1, base_h - 10]) rotate([-90, 0, 0]) cylinder(d = 5.4, h = wall + 0.2);
    for (x = [14, outer_x - 14])
      translate([x, outer_y - wall - 0.1, base_h - 12]) rotate([-90, 0, 0]) cylinder(d = 5.3, h = wall + 0.2);

    // Rear keypad opening; second latch is deliberately outside this span.
    rectangular_cut(outer_x / 2 - keypad_cut_x / 2,
                    outer_y - wall - 0.1, base_h / 2 - keypad_cut_z / 2,
                    keypad_cut_x, wall + 0.2, keypad_cut_z);

    // Two evidence-switch body pockets; the floor remains below each body.
    for (sx = [switch_a_x, switch_b_x])
      rectangular_cut(wall + slide_clearance + sx - (lever_switch_x + switch_clearance) / 2,
                      wall + slide_clearance + switch_y - (lever_switch_y + switch_clearance) / 2, floor_t,
                      lever_switch_x + switch_clearance, lever_switch_y + switch_clearance, lever_switch_z);

    // Lid magnet cup enters this clearance without striking the reinforced front rim.
    rectangular_cut(reed_x - (magnet_x + 2 * rib) / 2 - slide_clearance,
                    front_reed_center_y - (magnet_y + 2 * rib) / 2 - slide_clearance,
                    base_h - magnet_z - 0.1,
                    magnet_x + 2 * rib + 2 * slide_clearance,
                    magnet_y + 2 * rib + 2 * slide_clearance,
                    magnet_z + 0.2);

    for (p = latch_sites)
      translate([p[0], p[1], base_h - 8]) {
        // Vertical entry slot accepts the cross-pin; the lower round chamber lets it rotate.
        cylinder(d = twist_bore_d, h = 8.2);
        translate([-bayonet_slot_length / 2, -bayonet_slot_width / 2, bayonet_chamber_h])
          cube([bayonet_slot_length, bayonet_slot_width, 8.2 - bayonet_chamber_h]);
        translate([0, 0, -0.05]) cylinder(d = bayonet_chamber_d, h = bayonet_chamber_h + 0.05);
      }
  }
}

module outer_lid() {
  rim_outer_x = inner_x - 2 * slide_clearance;
  rim_outer_y = outer_y - 2 * wall - 2 * slide_clearance;
  difference() {
    union() {
      translate([-lid_overhang, -lid_overhang, 0])
        cube([outer_x + 2 * lid_overhang, outer_y + 2 * lid_overhang, lid_top_t]);
      translate([wall + slide_clearance, wall + slide_clearance, -lid_rim_h])
        difference() {
          cube([rim_outer_x, rim_outer_y, lid_rim_h + 0.1]);
          translate([lid_rim_t, lid_rim_t, -0.1])
            cube([rim_outer_x - 2 * lid_rim_t, rim_outer_y - 2 * lid_rim_t, lid_rim_h + 0.2]);
        }
      // Interior ribs support the two-layer top skin; service-bay ribs are removed below.
      for (x = [grid_pitch:grid_pitch:inner_x - rib])
        translate([x, wall + slide_clearance, -lid_rib_h]) cube([rib, rim_outer_y, lid_rib_h + 0.1]);
      for (y = [grid_pitch:grid_pitch:outer_y - 2 * wall - rib])
        translate([wall + slide_clearance, y, -lid_rib_h]) cube([rim_outer_x, rib, lid_rib_h + 0.1]);
      magnet_cup(reed_x, front_reed_center_y);
    }

    // Service cover occupies the volume below this part of the lid.
    rectangular_cut(wall - 0.1, service_y0 - 0.1, -lid_rim_h - 0.1,
                    inner_x + 0.2, service_inner_y + 0.2, lid_rim_h + 0.1);
    rectangular_cut(wall - 0.1, wall + evidence_inner_y - 0.1,
                    -lid_rim_h - 0.1, inner_x + 0.2, divider_t + 0.2, lid_rim_h + 0.1);
    // Front reed boss has its own rim relief; only the thin top plate bridges this region.
    rectangular_cut(reed_x - reed_length / 2 - rib - slide_clearance, -0.1,
                    -lid_rim_h - 0.1, reed_length + 2 * rib + 2 * slide_clearance,
                    front_reed_depth + 0.2, lid_rim_h + 0.1);
    magnet_pocket(reed_x, front_reed_center_y);

    for (p = latch_sites) {
      // Large clearance only through the guide rim; a closed keyhole crosses the top plate.
      translate([p[0], p[1], -lid_rim_h - 0.1]) cylinder(d = latch_boss_d + 2 * slide_clearance, h = lid_rim_h + 0.1);
      translate([p[0], p[1], -0.1]) cylinder(d = twist_lid_stem_clear_d, h = lid_top_t + 0.2);
      translate([p[0] - bayonet_slot_length / 2, p[1] - bayonet_slot_width / 2, -0.1])
        cube([bayonet_slot_length, bayonet_slot_width, lid_top_t + 0.2]);
    }
  }
}

module service_cover() {
  cover_x = service_inner_x - 2 * slide_clearance;
  cover_y = service_inner_y - 2 * slide_clearance;
  service_magnet_x = cover_x / 2 - 25;
  service_magnet_y = cover_y - 2 - magnet_y / 2;
  difference() {
    union() {
      cube([cover_x, cover_y, service_cover_t]);
      // Downward ribs remain clear of the module envelope and outer lid.
      for (x = [cover_x / 3, 2 * cover_x / 3])
        translate([x - rib / 2, 0, -lid_rib_h]) cube([rib, cover_y, lid_rib_h + 0.1]);
      magnet_cup(service_magnet_x, service_magnet_y);
    }
    rectangular_cut(cover_x / 2 - 4, -0.1, -magnet_z - 0.1, 8, 2, magnet_z + service_cover_t + 0.2);
    // Rear bayonet boss passes through the service-cover region.
    translate([latch_sites[1][0] - (wall + slide_clearance),
               latch_sites[1][1] - (service_y0 + slide_clearance), -magnet_z - 0.1])
      cylinder(d = latch_boss_d + 2 * slide_clearance, h = magnet_z + service_cover_t + 0.2);
    magnet_pocket(service_magnet_x, service_magnet_y);
  }
}

module pcb_entry_reliefs(floor_y, rail_t, rail_h) {
  for (side = [0, 1])
    translate([-0.01, side == 0 ? rail_t : floor_y - rail_t, cradle_floor_t - 0.01])
      intersection() {
        cylinder(r = pcb_corner_cut, h = rail_h + 0.11);
        translate([0.01, side == 0 ? -pcb_corner_cut : -0.01, 0])
          cube([pcb_corner_cut, pcb_corner_cut, rail_h + 0.11]);
      }
}

// Drop-in flush cradle with a rigid end stop; the service cover supplies vertical retention.
module pcb_cradle(x, y, length, width) {
  rail_t = 2 * extrusion_w;
  rail_h = 4.0;
  floor_x = length + 4;
  floor_y = width + 2 * cradle_clearance + 2 * rail_t;
  assert(pcb_corner_cut > 0 && pcb_corner_cut <= min(length, width) / 2);
  translate([x, y, 0]) {
    cube([floor_x, floor_y, cradle_floor_t]);
    difference() {
      union() {
        for (ry = [0, floor_y - rail_t])
          translate([0, ry, cradle_floor_t - 0.1]) cube([floor_x, rail_t, rail_h + 0.1]);
        translate([floor_x - rail_t, 0, cradle_floor_t - 0.1]) cube([rail_t, floor_y, rail_h + 0.1]);
      }
      pcb_entry_reliefs(floor_y, rail_t, rail_h);
    }
  }
}

module service_deck() {
  deck_x = service_inner_x - 2 * slide_clearance;
  deck_y = service_inner_y - 2 * slide_clearance;
  origin_x = wall + slide_clearance;
  origin_y = service_y0 + slide_clearance;
  difference() {
    union() {
      grid_panel(deck_x, deck_y, deck_t, grid_pitch);
      translate([0, 0, deck_t - 0.1]) {
        pcb_cradle(4, 4, esp_x, esp_y);
        pcb_cradle(75, 4, sd_x, sd_y);
        pcb_cradle(4, 34, rtc_x, rtc_y);
        pcb_cradle(50, 35, adxl_x, adxl_y);
      }
    }
    for (x = [outer_x / 2 - powerbank_x / 2 + 8, outer_x / 2 + powerbank_x / 2 - 8])
      for (y = [service_y0 + 8, service_y0 + service_inner_y - 20])
        translate([x - 1.5 - origin_x, y - origin_y, -0.1]) cube([3, 12, deck_t + 0.2]);
  }
}

module evidence_tray() {
  difference() {
    union() {
      grid_panel(tray_x, tray_y, tray_t, grid_pitch);
      translate([0, tray_y - rib, tray_t - 0.1]) cube([tray_x, rib, 4]);
    }
    for (sx = [switch_a_x, switch_b_x])
      rectangular_cut(sx - (lever_switch_x + switch_clearance) / 2,
                      switch_y - (lever_switch_y + switch_clearance) / 2, -0.1,
                      lever_switch_x + switch_clearance, lever_switch_y + switch_clearance, tray_t + 0.2);
  }
}

module twist_latch() {
  handle_z = 8 + lid_top_t + twist_lid_clearance;
  cylinder(d = twist_stem_d, h = handle_z + 0.1);
  // Cross-pin enters the base slot, then turns inside the bayonet chamber.
  translate([0, 0, bayonet_chamber_h / 2])
    rotate([0, 90, 0]) cylinder(d = bayonet_pin_d, h = bayonet_pin_length, center = true);
  translate([0, -twist_handle_width / 2, handle_z]) cube([twist_handle_length, twist_handle_width, twist_handle_t]);
  translate([3, -1.5, handle_z + twist_handle_t - 0.1]) cube([3, 3, 2]);
}

module locked_twist_latch(index) {
  // Handles rotate toward the enclosure interior; the cross-pin locks under the chamber roof.
  rotate([0, 0, index == 0 ? 90 : -90]) twist_latch();
}

module twist_latch_print() {
  handle_z = 8 + lid_top_t + twist_lid_clearance;
  // Handle on the bed and stem upward: no unsupported 16 mm handle cantilever.
  translate([0, 0, handle_z + twist_handle_t]) rotate([180, 0, 0]) twist_latch();
}

module roller_switch_platform_coupon() {
  difference() {
    cube([40, 25, 4]);
    translate([(40 - lever_switch_x - switch_clearance) / 2,
               (25 - lever_switch_y - switch_clearance) / 2, -0.1])
      cube([lever_switch_x + switch_clearance, lever_switch_y + switch_clearance, 4.2]);
  }
}

module shrink_coupon() {
  // ABS shrinkage gauge. Measure the outer X, outer Y and tower Z with calipers.
  // scale = nominal / measured, applied to every enclosure part in the slicer.
  cube([100, 8, 3]);                       // X gauge: nominal 100.00 mm
  cube([8, 60, 3]);                        // Y gauge: nominal 60.00 mm
  translate([92, 0, 0]) cube([8, 8, 10]);  // Z gauge tower: nominal 10.00 mm
}

module fit_coupon() {
  // A: working bayonet — bore, entry slot and locking chamber, not just a bore.
  // 9 mm block with a 0.7 mm floor captures the cross-pin under the chamber roof.
  // Insert the printed latch from the top; it must turn 90 degrees and resist lift.
  coupon_floor = 0.7;
  difference() {
    cube([20, 20, 9]);
    translate([10, 10, coupon_floor]) cylinder(d = twist_bore_d, h = 9.3);
    translate([10 - bayonet_slot_length / 2, 10 - bayonet_slot_width / 2,
               coupon_floor + bayonet_chamber_h])
      cube([bayonet_slot_length, bayonet_slot_width, 9 - bayonet_chamber_h]);
    translate([10, 10, coupon_floor]) cylinder(d = bayonet_chamber_d, h = bayonet_chamber_h + 0.05);
  }
  translate([26, 10, 0]) twist_latch_print();
  // B: PCB cradle sample with the retained 90-degree entry reliefs.
  translate([45, 25, 0]) pcb_cradle(0, 0, 20, 16);
  // C: roller-switch platform.
  translate([45, 0, 0]) roller_switch_platform_coupon();
  // D: thin-skin magnet cup sample, printed open-side up.
  translate([0, 25, magnet_z]) rotate([180, 0, 0]) {
    difference() {
      union() {
        cube([magnet_x + 2 * rib, magnet_y + 2 * rib, lid_top_t]);
        magnet_cup((magnet_x + 2 * rib) / 2, (magnet_y + 2 * rib) / 2);
      }
      magnet_pocket((magnet_x + 2 * rib) / 2, (magnet_y + 2 * rib) / 2);
    }
  }
}

module assembly() {
  color("lightgray") base();
  color("orange") translate([wall + slide_clearance, wall + slide_clearance, floor_t + 2]) evidence_tray();
  color("goldenrod") translate([wall + slide_clearance, service_y0 + slide_clearance, service_deck_z]) service_deck();
  color("steelblue") translate([wall + slide_clearance, service_y0 + slide_clearance, cover_bottom_z]) service_cover();
  color("green", 0.65) translate([0, 0, base_h]) outer_lid();
  color("red") for (i = [0:latch_count - 1])
    translate([latch_sites[i][0], latch_sites[i][1], base_h - 8]) locked_twist_latch(i);
}

module exploded() {
  color("lightgray") base();
  color("orange") translate([wall + slide_clearance, wall + slide_clearance, floor_t + 12]) evidence_tray();
  color("goldenrod") translate([wall + slide_clearance, service_y0 + slide_clearance, service_deck_z + 12]) service_deck();
  color("steelblue") translate([wall + slide_clearance, service_y0 + slide_clearance, base_h + 12]) service_cover();
  color("green", 0.65) translate([0, 0, base_h + 30]) outer_lid();
  color("red") for (i = [0:latch_count - 1])
    translate([latch_sites[i][0] + 20, latch_sites[i][1], base_h + 10]) locked_twist_latch(i);
}

// Print orientation: thin lid/cover skins sit on the bed, ribs and open cups face upward.
module outer_lid_print() {
  translate([0, outer_y, lid_top_t]) rotate([180, 0, 0]) outer_lid();
}
module service_cover_print() {
  cover_y = service_inner_y - 2 * slide_clearance;
  translate([0, cover_y, service_cover_t]) rotate([180, 0, 0]) service_cover();
}

if (part == "base") {
  base();
} else if (part == "outer_lid") {
  outer_lid_print();
} else if (part == "service_deck") {
  service_deck();
} else if (part == "service_cover") {
  service_cover_print();
} else if (part == "evidence_tray") {
  evidence_tray();
} else if (part == "twist_latch") {
  twist_latch_print();
} else if (part == "fit_coupon") {
  fit_coupon();
} else if (part == "shrink_coupon") {
  shrink_coupon();
} else if (part == "assembly") {
  assembly();
} else if (part == "exploded") {
  exploded();
} else if (part == "collision_lid_base") {
  intersection() { base(); translate([0, 0, base_h + 0.02]) outer_lid(); }
} else if (part == "collision_cover_lid") {
  intersection() {
    translate([0, 0, base_h]) outer_lid();
    translate([wall + slide_clearance, service_y0 + slide_clearance, cover_bottom_z]) service_cover();
  }
} else if (part == "collision_swivel_lid") {
  for (i = [0:latch_count - 1])
    intersection() {
      translate([0, 0, base_h]) outer_lid();
      translate([latch_sites[i][0], latch_sites[i][1], base_h - 8]) locked_twist_latch(i);
    }
} else if (part == "collision_latch_base") {
  for (i = [0:latch_count - 1])
    intersection() {
      base();
      translate([latch_sites[i][0], latch_sites[i][1], base_h - 8]) locked_twist_latch(i);
    }
} else if (part == "collision_tray_base") {
  intersection() {
    base();
    translate([wall + slide_clearance, wall + slide_clearance, floor_t + 2]) evidence_tray();
  }
} else if (part == "collision_deck_base") {
  intersection() {
    base();
    translate([wall + slide_clearance, service_y0 + slide_clearance, service_deck_z]) service_deck();
  }
} else if (part == "collision_cover_base") {
  intersection() {
    base();
    translate([wall + slide_clearance, service_y0 + slide_clearance, cover_bottom_z]) service_cover();
  }
} else if (part == "retention_lid_lift") {
  // Positive result is REQUIRED: after a 1 mm lid lift, locked handles must obstruct it.
  for (i = [0:latch_count - 1])
    intersection() {
      translate([0, 0, base_h + 1]) outer_lid();
      translate([latch_sites[i][0], latch_sites[i][1], base_h - 8]) locked_twist_latch(i);
    }
} else {
  assert(false, "Unknown part");
}
