/*
  26MSDFR022 — Screwless Forensic Custody Vault
  OpenSCAD 2021.01, no external libraries, no screws/inserts/standoffs.

  Retention:
  - Outer lid: four printed snap fingers + secondary 90-degree twist latch.
  - Electronics service cover: guided friction fit with removal notch.
  - Service deck: drop-in ledges, retained by service cover.
  - PCBs: flush slide-in cradles with side rails and printed entry snaps.

  FIT IS PRINTER-DEPENDENT. Print fit_coupon.stl first. All dimensions are mm.
  Official ESP32-S3-DevKitC-1 dimension source:
  Espressif DXF_ESP32-S3-DevKitC-1_V1.1_20220429.pdf: 62.74 x 25.40 mm,
  with an 8.00 mm USB-end envelope. Other module dimensions are editable
  common-module starting assumptions, not verified measurements of your clones.
*/

part = "assembly";
$fn = 40;

// ------------------------- component envelopes ------------------------------
evidence_x = 155;       // ASSUMED largest evidence object
evidence_y = 75;
evidence_z = 16;
powerbank_x = 105;      // ASSUMED power bank + cable allowance
powerbank_y = 55;
powerbank_z = 25;
keypad_cut_x = 70;      // ASSUMED membrane-keypad cutout
keypad_cut_z = 32;

esp_x = 62.74;          // VERIFIED Espressif dimension drawing
esp_y = 25.40;          // VERIFIED Espressif dimension drawing
adxl_x = 20;            // ASSUMED GY-291-class clone
adxl_y = 16;
rtc_x = 38;             // ASSUMED ZS-042-class clone
rtc_y = 22;
sd_x = 42;              // ASSUMED Catalex-class clone
sd_y = 24;

reed_length = 16;
reed_diameter = 3;
magnet_x = 12;
magnet_y = 7;
magnet_z = 3;
lever_switch_x = 21;
lever_switch_y = 11;
lever_switch_z = 8;

// ------------------------- enclosure parameters -----------------------------
wall = 2.4;
floor_t = 2.4;
divider_t = 2.4;
evidence_clearance = 5;
service_clearance = 3;
base_h = 50;
lid_top_t = 3.2;
lid_rim_h = 8;
lid_rim_t = 1.6;
lid_overhang = 2;
service_cover_t = 3.2;
service_cover_top_clearance = 0.30; // free gap below closed outer-lid plate
deck_t = 2.0;
module_clearance = 14;
tray_t = 2.0;
wire_channel = 6;

// Printer/tolerance parameters: TEST WITH FIT COUPON, not universal FDM constants.
slide_clearance = 0.30; // per side for deck/cover/running fits
cradle_clearance = 0.35; // per side around PCB envelope
pcb_corner_cut = 2.0;   // DESIGN PARAMETER: 90-degree quarter-circle rail-entry relief
snap_thickness = 1.2;
snap_length = 14;       // longer finger reduces cantilever strain; coupon-test material
snap_width = 6;
snap_hook = 1.0;
snap_side_clearance = 0.20; // lateral gap between finger side and outer wall
snap_pocket_clearance = 0.30; // per side and below hook; verify with coupon
twist_stem_d = 4.0;
twist_bore_d = 4.3;     // 0.30 mm diametral clearance; adjust after coupon
twist_lid_clearance = 0.40; // axial gap between swivel arm and closed-lid top
twist_lid_stem_clear_d = 5.0; // lid hole for 4.0 mm pivot stem
twist_handle_length = 18;
twist_handle_width = 4;
twist_handle_t = 2;

// Derived enclosure geometry.
inner_x = evidence_x + 2 * evidence_clearance;
evidence_inner_y = evidence_y + 2 * evidence_clearance;
service_inner_y = powerbank_y + 2 * service_clearance;
outer_x = inner_x + 2 * wall;
outer_y = evidence_inner_y + divider_t + service_inner_y + 2 * wall;
service_y0 = wall + evidence_inner_y + divider_t;
service_inner_x = inner_x;
service_deck_z = floor_t + powerbank_z + 2;

assert(powerbank_x <= service_inner_x, "Power bank too wide");
assert(powerbank_y <= service_inner_y, "Power bank too deep");
assert(service_deck_z + deck_t + module_clearance + service_cover_t <= base_h,
       "Insufficient module clearance");
assert(evidence_z + floor_t + tray_t < base_h, "Evidence too tall");
assert(outer_x + 2 * lid_overhang < 220 && outer_y + 2 * lid_overhang < 220,
       "Default exceeds a 220 mm bed; verify your printer");

// ------------------------- utility geometry ---------------------------------
module rectangular_cut(x, y, z, sx, sy, sz) {
  translate([x, y, z]) cube([sx, sy, sz]);
}

module lid_snap_pockets() {
  for (y = [25, outer_y - 25]) {
    // Left and right outer-wall pockets for the lid hooks.
    rectangular_cut(-0.1, y - snap_width / 2 - snap_pocket_clearance,
                    base_h - snap_length - snap_pocket_clearance,
                    wall + 0.2, snap_width + 2 * snap_pocket_clearance,
                    3 + 2 * snap_pocket_clearance);
    rectangular_cut(outer_x - wall - 0.1,
                    y - snap_width / 2 - snap_pocket_clearance,
                    base_h - snap_length - snap_pocket_clearance,
                    wall + 0.2, snap_width + 2 * snap_pocket_clearance,
                    3 + 2 * snap_pocket_clearance);
  }
}

module base_shell() {
  difference() {
    cube([outer_x, outer_y, base_h]);
    translate([wall, wall, floor_t])
      cube([inner_x, outer_y - 2 * wall, base_h]);
  }
  translate([wall, wall + evidence_inner_y, floor_t])
    cube([inner_x, divider_t, base_h - floor_t]);

  // Deck-support ledges: power bank is installed before the drop-in deck.
  for (x = [wall, outer_x - wall - 3]) {
    translate([x, service_y0, service_deck_z - 1.5])
      cube([3, service_inner_y, 1.5]);
  }
  // Service-cover ledges leave a measured free gap below the outer-lid plate.
  for (x = [wall, outer_x - wall - 3]) {
    translate([x, service_y0,
               base_h - service_cover_t - service_cover_top_clearance - 1.5])
      cube([3, service_inner_y, 1.5]);
  }
}

module base() {
  difference() {
    base_shell();
    lid_snap_pockets();

    // Divider wiring channel.
    rectangular_cut(outer_x / 2 - wire_channel / 2,
                    wall + evidence_inner_y - 0.1, floor_t + 3,
                    wire_channel, divider_t + 0.2, wire_channel);

    // Reed moved off-centre so the quarter-turn latch has its own space.
    rectangular_cut(outer_x / 2 - 25 - reed_length / 2, -0.1, base_h - 7,
                    reed_length, wall + 0.2, reed_diameter);
    // Service-cover reed pocket.
    rectangular_cut(outer_x / 2 - 25 - reed_length / 2,
                    outer_y - wall - 0.1, base_h - 7,
                    reed_length, wall + 0.2, reed_diameter);
    // LDR aperture.
    translate([outer_x / 2 + 28, -0.1, base_h - 10])
      rotate([-90, 0, 0]) cylinder(d = 5.4, h = wall + 0.2);
    // Evidence lever pocket.
    rectangular_cut(outer_x / 2 - lever_switch_x / 2, wall + 5, floor_t,
                    lever_switch_x, lever_switch_y, lever_switch_z);
    // Rear keypad cutout.
    rectangular_cut(outer_x / 2 - keypad_cut_x / 2,
                    outer_y - wall - 0.1, base_h / 2 - keypad_cut_z / 2,
                    keypad_cut_x, wall + 0.2, keypad_cut_z);
    // LED apertures.
    for (x = [14, outer_x - 14]) {
      translate([x, outer_y - wall - 0.1, base_h - 12])
        rotate([-90, 0, 0]) cylinder(d = 5.3, h = wall + 0.2);
    }
    // Buzzer aperture.
    translate([outer_x - 14, outer_y - wall - 0.1, base_h - 24])
      rotate([-90, 0, 0]) cylinder(d = 10, h = wall + 0.2);
    // Quarter-turn latch bore through the front wall top.
    translate([outer_x / 2, wall / 2, base_h - 8])
      cylinder(d = twist_bore_d, h = 8.2);
  }
}

module left_snap_finger(y) {
  rectangular_cut(-snap_thickness - snap_side_clearance,
                  y - snap_width / 2, -snap_length,
                  snap_thickness, snap_width, snap_length + 0.1);
  // Inward hook at the lower end, entering the left wall pocket.
  rectangular_cut(-snap_thickness - snap_side_clearance,
                  y - snap_width / 2, -snap_length,
                  snap_thickness + snap_hook, snap_width, 1.6);
}

module right_snap_finger(y) {
  rectangular_cut(outer_x + snap_side_clearance,
                  y - snap_width / 2, -snap_length,
                  snap_thickness, snap_width, snap_length + 0.1);
  rectangular_cut(outer_x + snap_side_clearance - snap_hook,
                  y - snap_width / 2, -snap_length,
                  snap_thickness + snap_hook, snap_width, 1.6);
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
            cube([rim_outer_x - 2 * lid_rim_t,
                  rim_outer_y - 2 * lid_rim_t, lid_rim_h + 0.2]);
        }
      for (y = [25, outer_y - 25]) {
        left_snap_finger(y);
        right_snap_finger(y);
      }
    }
    // Magnet pocket aligned with the off-centre reed.
    rectangular_cut(outer_x / 2 - 25 - magnet_x / 2,
                    (wall - magnet_y) / 2, -0.05,
                    magnet_x, magnet_y, magnet_z);
    // Remove the guide rim over the service bay. Otherwise it would occupy
    // the same volume as the separately fitted service cover.
    rectangular_cut(wall - 0.1, service_y0 - 0.1, -lid_rim_h - 0.1,
                    inner_x + 0.2, service_inner_y + 0.2, lid_rim_h + 0.1);
    // The internal divider crosses both side runs of the guide rim.
    rectangular_cut(wall - 0.1, wall + evidence_inner_y - 0.1,
                    -lid_rim_h - 0.1, inner_x + 0.2, divider_t + 0.2,
                    lid_rim_h + 0.1);
    // Clear hole through plate and front rim for the swivel pivot stem.
    translate([outer_x / 2, wall / 2, -lid_rim_h - 0.1])
      cylinder(d = twist_lid_stem_clear_d,
               h = lid_rim_h + lid_top_t + 0.2);
  }
}

module service_cover() {
  cover_x = service_inner_x - 2 * slide_clearance;
  cover_y = service_inner_y - 2 * slide_clearance;
  difference() {
    cube([cover_x, cover_y, service_cover_t]);
    // Removal notch on the divider-facing edge.
    rectangular_cut(cover_x / 2 - 4, -0.1, -0.1, 8, 2, service_cover_t + 0.2);
    rectangular_cut(cover_x / 2 - 25 - magnet_x / 2,
                    cover_y - magnet_y - 2, -0.05,
                    magnet_x, magnet_y, magnet_z);
  }
}

// Two exact 90-degree quarter-cylinder cuts at the insertion-side rail corners.
// The cradle floor below z=1.2 is untouched, so the PCB still sits flush.
module pcb_entry_reliefs(floor_y, rail_t, rail_h) {
  for (side = [0, 1]) {
    translate([-0.01, side == 0 ? rail_t : floor_y - rail_t, 1.19])
      intersection() {
        cylinder(r = pcb_corner_cut, h = rail_h + 0.11);
        // Keep one quadrant of the cylinder: a 90-degree pie cut. The 0.01 mm
        // center offset avoids a zero-area tangent triangle in exported STL.
        translate([0.01, side == 0 ? -pcb_corner_cut : -0.01, 0])
          cube([pcb_corner_cut, pcb_corner_cut, rail_h + 0.11]);
      }
  }
}

// Flush PCB cradle. Board enters along +X and is stopped by the entry snap.
module pcb_cradle(x, y, length, width, end_stop = false) {
  rail_t = 1.2;
  rail_h = 4.0;
  floor_x = length + 4;
  floor_y = width + 2 * cradle_clearance + 2 * rail_t;
  assert(pcb_corner_cut > 0 && pcb_corner_cut <= min(length, width) / 2,
         "pcb_corner_cut must be >0 and <= half the smallest board dimension");
  translate([x, y, 0]) {
    cube([floor_x, floor_y, 1.2]);
    difference() {
      union() {
        // Side rails; the PCB rests flush on the floor, not on standoffs.
        for (ry = [0, floor_y - rail_t]) {
          translate([0, ry, 1.1]) cube([floor_x, rail_t, rail_h + 0.1]);
        }
        // Entry finger and inward lip; flexes along X during insertion.
        translate([-snap_thickness, floor_y / 2 - 3, 1.1])
          cube([snap_thickness, 6, 5.1]);
        translate([-snap_thickness, floor_y / 2 - 3, 5.2])
          cube([snap_thickness + snap_hook, 6, 1.0]);
        if (end_stop) {
          translate([floor_x - rail_t, 0, 1.1]) cube([rail_t, floor_y, rail_h + 0.1]);
        }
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
      cube([deck_x, deck_y, deck_t]);
      // Cradle bases overlap the deck by 0.1 mm to form one printable solid.
      translate([0, 0, deck_t - 0.1]) {
        pcb_cradle(4, 4, esp_x, esp_y, false);
        pcb_cradle(75, 4, sd_x, sd_y, false);
        pcb_cradle(4, 34, rtc_x, rtc_y, true);
        pcb_cradle(50, 35, adxl_x, adxl_y, true);
      }
    }

    // Power-bank strap slots remain accessible after the deck is removed.
    for (x = [outer_x / 2 - powerbank_x / 2 + 8,
              outer_x / 2 + powerbank_x / 2 - 8]) {
      for (y = [service_y0 + 8, service_y0 + service_inner_y - 20]) {
        translate([x - 1.5 - origin_x, y - origin_y, -0.1])
          cube([3, 12, deck_t + 0.2]);
      }
    }
  }
}

module evidence_tray() {
  tray_x = inner_x - 2 * slide_clearance;
  tray_y = evidence_inner_y - 2 * slide_clearance;
  difference() {
    union() {
      cube([tray_x, tray_y, tray_t]);
      translate([0, tray_y - 3, tray_t]) cube([tray_x, 3, 4]);
    }
    rectangular_cut(tray_x / 2 - lever_switch_x / 2, 2, -0.1,
                    lever_switch_x, lever_switch_y, tray_t + 0.2);
  }
}

module twist_latch() {
  // One-sided 90-degree swivel clip. With the arm rotated outward, the lid can
  // be seated. Rotate the arm over the lid afterward; it never passes through
  // the lid plate. The primary retention remains the four snap fingers.
  handle_z = 8 + lid_top_t + twist_lid_clearance;
  cylinder(d = twist_stem_d, h = handle_z + 0.1);
  translate([0, -twist_handle_width / 2, handle_z])
    cube([twist_handle_length, twist_handle_width, twist_handle_t]);
  // Thumb grip above the arm; all joints overlap by 0.1 mm for one solid.
  translate([3, -1.5, handle_z + twist_handle_t - 0.1])
    cube([3, 3, 2]);
}

module roller_switch_platform_coupon() {
  // Test platform for the photographed roller microswitch. The switch body
  // passes through the central pocket from below; its roller must finish just
  // above the plate so an object bridges the plate and depresses the roller.
  difference() {
    cube([40, 25, 4]);
    translate([(40 - lever_switch_x - 0.4) / 2,
               (25 - lever_switch_y - 0.4) / 2, -0.1])
      cube([lever_switch_x + 0.4, lever_switch_y + 0.4, 4.2]);
  }
}

module fit_coupon() {
  // Five disconnected test articles in one print: bore/latch, snap pocket,
  // PCB cradle with 90-degree reliefs, and roller-switch platform.
  // A: bore test.
  difference() {
    cube([20, 20, 8]);
    translate([10, 10, -0.1]) cylinder(d = twist_bore_d, h = 8.2);
  }
  // B: latch, shifted aside for printing.
  translate([25, 10, 0]) twist_latch();
  // C: snap-wall and mating finger samples with the main-model clearances.
  difference() {
    translate([0, 25, 0]) cube([20, 15, 12]);
    translate([-0.1, 32.5 - snap_width / 2 - snap_pocket_clearance, 5])
      cube([3, snap_width + 2 * snap_pocket_clearance,
            3 + 2 * snap_pocket_clearance]);
  }
  translate([25, 25, snap_length]) left_snap_finger(32.5);
  // D: cradle sample for a 20 x 16 mm dummy PCB.
  translate([45, 25, 0]) pcb_cradle(0, 0, 20, 16, true);
  // E: roller-switch platform coupon; object weight should operate the switch.
  translate([45, 0, 0]) roller_switch_platform_coupon();
}

module assembly() {
  color("lightgray") base();
  color("orange")
    translate([wall + slide_clearance, wall + slide_clearance, floor_t + 2])
      evidence_tray();
  color("goldenrod")
    translate([wall + slide_clearance, service_y0 + slide_clearance, service_deck_z])
      service_deck();
  color("steelblue")
    translate([wall + slide_clearance, service_y0 + slide_clearance,
               base_h - service_cover_t - service_cover_top_clearance]) service_cover();
  color("green", 0.65) translate([0, 0, base_h]) outer_lid();
  color("red") translate([outer_x / 2, wall / 2, base_h - 8]) twist_latch();
}

module exploded() {
  color("lightgray") base();
  color("orange")
    translate([wall + slide_clearance, wall + slide_clearance, floor_t + 12])
      evidence_tray();
  color("goldenrod")
    translate([wall + slide_clearance, service_y0 + slide_clearance, service_deck_z + 12])
      service_deck();
  color("steelblue")
    translate([wall + slide_clearance, service_y0 + slide_clearance,
               base_h + 18]) service_cover();
  color("green", 0.65) translate([0, 0, base_h + 40]) outer_lid();
  color("red") translate([outer_x / 2 + 25, wall / 2, base_h + 15]) twist_latch();
}

if (part == "base") {
  base();
} else if (part == "outer_lid") {
  translate([0, 0, snap_length]) outer_lid();
} else if (part == "service_deck") {
  service_deck();
} else if (part == "service_cover") {
  service_cover();
} else if (part == "evidence_tray") {
  evidence_tray();
} else if (part == "twist_latch") {
  twist_latch();
} else if (part == "fit_coupon") {
  fit_coupon();
} else if (part == "cradle_detail") {
  pcb_cradle(0, 0, 20, 16, true); // inspection view only; not an eighth print part
} else if (part == "assembly") {
  assembly();
} else if (part == "exploded") {
  exploded();
} else if (part == "collision_lid_base") {
  // 0.02 mm lift excludes the intended lid/base seating-plane contact.
  intersection() { base(); translate([0, 0, base_h + 0.02]) outer_lid(); }
} else if (part == "collision_cover_lid") {
  intersection() {
    translate([0, 0, base_h]) outer_lid();
    translate([wall + slide_clearance, service_y0 + slide_clearance,
               base_h - service_cover_t - service_cover_top_clearance]) service_cover();
  }
} else if (part == "collision_swivel_lid") {
  intersection() {
    translate([0, 0, base_h]) outer_lid();
    translate([outer_x / 2, wall / 2, base_h - 8]) twist_latch();
  }
} else {
  assert(false, "Unknown part");
}
