/*
  26MSDFR022 — Parametric Forensic Custody Vault
  OpenSCAD 2021.01 compatible, no external libraries.

  IMPORTANT: Dimensions marked ASSUMED are starting design parameters, not measured
  component dimensions. Measure your components and edit the parameter block before
  printing. Run design_calculations.py to check the fit equations.

  Parts: base, outer_lid, service_deck, service_cover, evidence_tray, fit_coupon, assembly.
  Example:
    openscad -D part=\"base\" -o base.stl custody_vault.scad
*/

part = "assembly";
$fn = 48;

// ------------------------- measured-parameter block -------------------------
// ASSUMED evidence envelope: replace with the largest evidence object's dimensions.
evidence_x = 155;       // mm, ASSUMED
evidence_y = 75;        // mm, ASSUMED
evidence_z = 16;        // mm, ASSUMED

// ASSUMED power-bank envelope, including cable bend allowance.
powerbank_x = 105;      // mm, ASSUMED
powerbank_y = 55;       // mm, ASSUMED
powerbank_z = 25;       // mm, ASSUMED

// ASSUMED external keypad cutout, not its bezel.
keypad_cut_x = 70;      // mm, ASSUMED
keypad_cut_z = 32;      // mm, ASSUMED

// ASSUMED switch/magnet/sensor envelopes.
reed_length = 16;       // mm, ASSUMED, glass body + end clearance
reed_diameter = 3;      // mm, ASSUMED
magnet_x = 12;          // mm, ASSUMED
magnet_y = 7;           // mm, ASSUMED
magnet_z = 3;           // mm, ASSUMED
lever_switch_x = 21;    // mm, ASSUMED
lever_switch_y = 11;    // mm, ASSUMED
lever_switch_z = 8;     // mm, ASSUMED

// Fastener fit — VERIFY against the actual inserts/screws with a fit coupon.
m3_clearance_d = 3.3;   // mm, ASSUMED
insert_hole_d = 4.2;    // mm, ASSUMED, insert-specific
insert_hole_depth = 8;  // mm, ASSUMED, insert-specific

// ------------------------- enclosure design parameters ----------------------
wall = 2.4;
floor_t = 2.4;
divider_t = 2.4;
evidence_clearance = 5; // per-side clearance beyond evidence envelope
service_clearance = 3;  // per-side clearance beyond power-bank envelope
module_clearance = 14;  // mm above the service deck for PCBs + wiring, DESIGN PARAMETER
deck_t = 2.0;
base_h = 48;
lid_top_t = 2.4;
lid_rim_h = 8;
lid_rim_t = 1.6;
fit_clearance = 0.25;   // per-side running clearance; print a fit coupon
service_cover_t = 1.8;
tray_t = 2.0;
boss_d = 10;
wire_channel = 6;

// Derived dimensions — do not edit directly.
inner_x = evidence_x + 2 * evidence_clearance;
evidence_inner_y = evidence_y + 2 * evidence_clearance;
service_inner_y = powerbank_y + 2 * service_clearance;
outer_x = inner_x + 2 * wall;
outer_y = evidence_inner_y + divider_t + service_inner_y + 2 * wall;
service_y0 = wall + evidence_inner_y + divider_t;
service_inner_x = inner_x;
service_deck_z = floor_t + powerbank_z + 2;

// Parametric physical-fit guards.
assert(powerbank_x <= service_inner_x, "Power bank is wider than the service bay");
assert(powerbank_y <= service_inner_y, "Power bank is deeper than the service bay");
assert(service_deck_z + deck_t + module_clearance + service_cover_t <= base_h,
       "Insufficient module clearance above the service deck");
assert(evidence_z + floor_t + tray_t < base_h, "Evidence is taller than the bay");
assert(keypad_cut_x < outer_x - 2 * wall, "Keypad cutout is wider than the rear wall");

lid_positions = [
  [wall + 7, wall + 7],
  [outer_x - wall - 7, wall + 7],
  [wall + 7, outer_y - wall - 7],
  [outer_x - wall - 7, outer_y - wall - 7]
];

service_screw_positions = [
  [outer_x / 2 - 35, service_y0 + 9],
  [outer_x / 2 + 35, service_y0 + 9]
];

deck_support_positions = [
  [wall + 8, service_y0 + 8],
  [outer_x - wall - 8, service_y0 + 8],
  [wall + 8, service_y0 + service_inner_y - 8],
  [outer_x - wall - 8, service_y0 + service_inner_y - 8]
];

module cylinder_hole(d, h, x, y, z) {
  translate([x, y, z]) cylinder(d = d, h = h);
}

module base_shell() {
  difference() {
    cube([outer_x, outer_y, base_h]);
    translate([wall, wall, floor_t])
      cube([inner_x, outer_y - 2 * wall, base_h]);
  }
  // Fixed full-height evidence/electronics divider.
  translate([wall, wall + evidence_inner_y, floor_t])
    cube([inner_x, divider_t, base_h - floor_t]);
}

module base_bosses() {
  for (p = lid_positions) {
    translate([p[0], p[1], 0]) cylinder(d = boss_d, h = base_h);
  }
  for (p = service_screw_positions) {
    translate([p[0], p[1], 0]) cylinder(d = boss_d - 1, h = base_h);
  }
  // Removable service-deck supports; power bank is installed before the deck.
  for (p = deck_support_positions) {
    translate([p[0], p[1], 0]) cylinder(d = boss_d - 2, h = service_deck_z);
  }
}

module seal_tabs(z0, tab_h) {
  // Two aligned external tabs for a numbered wire seal or tamper label.
  for (x = [0, outer_x]) {
    difference() {
      translate([x - 4, outer_y - 17, z0]) cube([8, 12, tab_h]);
      translate([x, outer_y - 11, z0 - 0.1]) cylinder(d = 2.2, h = tab_h + 0.2);
    }
  }
}

module base() {
  difference() {
    union() {
      base_shell();
      base_bosses();
      seal_tabs(base_h - 4, 4);
    }

    // Blind insert holes; keep a solid bottom beneath each hole.
    for (p = lid_positions) {
      cylinder_hole(insert_hole_d, insert_hole_depth + 0.2,
                    p[0], p[1], base_h - insert_hole_depth);
    }
    for (p = service_screw_positions) {
      cylinder_hole(insert_hole_d, insert_hole_depth + 0.2,
                    p[0], p[1], base_h - insert_hole_depth);
    }
    for (p = deck_support_positions) {
      cylinder_hole(insert_hole_d, insert_hole_depth + 0.2,
                    p[0], p[1], service_deck_z - insert_hole_depth);
    }

    // Protected wiring channel through the fixed divider.
    translate([outer_x / 2 - wire_channel / 2,
               wall + evidence_inner_y - 0.1,
               floor_t + 3])
      cube([wire_channel, divider_t + 0.2, wire_channel]);

    // Outer-lid reed pocket through the front wall.
    translate([outer_x / 2 - reed_length / 2, -0.1, base_h - 7])
      cube([reed_length, wall + 0.2, reed_diameter]);

    // Service-cover switch/reed pocket in the rear wall.
    translate([outer_x / 2 - reed_length / 2,
               outer_y - wall - 0.1, base_h - 7])
      cube([reed_length, wall + 0.2, reed_diameter]);

    // LDR aperture and interior hood relief in the evidence bay.
    translate([outer_x / 2 + 28, -0.1, base_h - 10])
      rotate([-90, 0, 0]) cylinder(d = 5.4, h = wall + 0.2);

    // Evidence-tray lever-switch pocket; switch body remains inside the bay.
    translate([outer_x / 2 - lever_switch_x / 2,
               wall + 5, floor_t])
      cube([lever_switch_x, lever_switch_y, lever_switch_z]);

    // Rear service-bay keypad cutout.
    translate([outer_x / 2 - keypad_cut_x / 2,
               outer_y - wall - 0.1,
               base_h / 2 - keypad_cut_z / 2])
      cube([keypad_cut_x, wall + 0.2, keypad_cut_z]);

    // LED apertures, sized for 5 mm LEDs plus a small fit allowance.
    for (x = [14, outer_x - 14]) {
      translate([x, outer_y - wall - 0.1, base_h - 12])
        rotate([-90, 0, 0]) cylinder(d = 5.3, h = wall + 0.2);
    }

    // Buzzer sound aperture; buzzer body remains inside the service bay.
    translate([outer_x - 14, outer_y - wall - 0.1, base_h - 24])
      rotate([-90, 0, 0]) cylinder(d = 10, h = wall + 0.2);
  }
}

module outer_lid() {
  rim_outer_x = inner_x - 2 * fit_clearance;
  rim_outer_y = outer_y - 2 * wall - 2 * fit_clearance;

  difference() {
    union() {
      // Local z=0 is the underside of the lid top plate.
      translate([0, 0, 0]) cube([outer_x, outer_y, lid_top_t]);
      // Internal stepped rim provides a light-trapping overlap.
      translate([wall + fit_clearance, wall + fit_clearance, -lid_rim_h])
        difference() {
          cube([rim_outer_x, rim_outer_y, lid_rim_h]);
          translate([lid_rim_t, lid_rim_t, -0.1])
            cube([rim_outer_x - 2 * lid_rim_t,
                  rim_outer_y - 2 * lid_rim_t,
                  lid_rim_h + 0.2]);
        }
      seal_tabs(0, 3);
    }

    for (p = lid_positions) {
      cylinder_hole(m3_clearance_d, lid_top_t + lid_rim_h + 1,
                    p[0], p[1], -lid_rim_h - 0.5);
    }

    // Magnet pocket on the underside, aligned to the base reed pocket.
    translate([outer_x / 2 - magnet_x / 2,
               (wall - magnet_y) / 2, -0.05])
      cube([magnet_x, magnet_y, magnet_z]);
  }
}

module service_deck() {
  deck_x = service_inner_x - 2 * fit_clearance;
  deck_y = service_inner_y - 2 * fit_clearance;
  origin_x = wall + fit_clearance;
  origin_y = service_y0 + fit_clearance;

  difference() {
    cube([deck_x, deck_y, deck_t]);

    // Power-bank strap slots, converted from global to deck-local coordinates.
    for (x = [outer_x / 2 - powerbank_x / 2 + 8,
              outer_x / 2 + powerbank_x / 2 - 8]) {
      for (y = [service_y0 + 8, service_y0 + service_inner_y - 20]) {
        translate([x - 1.5 - origin_x, y - origin_y, -0.1])
          cube([3, 12, deck_t + 0.2]);
      }
    }

    // Universal module-retaining slots; no board-specific holes are assumed.
    for (x = [22, 58, 98, 132]) {
      for (y = [service_y0 + 20, service_y0 + 40]) {
        translate([x - origin_x, y - origin_y, -0.1])
          cube([9, 3, deck_t + 0.2]);
      }
    }

    for (p = deck_support_positions) {
      translate([p[0] - origin_x, p[1] - origin_y, -0.1])
        cylinder(d = m3_clearance_d, h = deck_t + 0.2);
    }
  }
}

module service_cover() {
  cover_x = service_inner_x - 2 * fit_clearance;
  cover_y = service_inner_y - 2 * fit_clearance;

  difference() {
    cube([cover_x, cover_y, service_cover_t]);
    // Convert global screw positions to service-cover-local coordinates.
    for (p = service_screw_positions) {
      translate([p[0] - (wall + fit_clearance),
                 p[1] - (service_y0 + fit_clearance), -0.1])
        cylinder(d = m3_clearance_d, h = service_cover_t + 0.2);
    }
    // Magnet/actuator pocket for the service-cover sensor.
    translate([cover_x / 2 - magnet_x / 2,
               cover_y - magnet_y - 2, -0.05])
      cube([magnet_x, magnet_y, magnet_z]);
  }
}

module evidence_tray() {
  tray_x = inner_x - 2 * fit_clearance;
  tray_y = evidence_inner_y - 2 * fit_clearance;

  difference() {
    union() {
      cube([tray_x, tray_y, tray_t]);
      // Rear capture lip prevents uncontrolled tray lift.
      translate([0, tray_y - 3, tray_t]) cube([tray_x, 3, 4]);
    }
    // Front relief for the evidence lever, without removing the tray stop.
    translate([tray_x / 2 - lever_switch_x / 2, 2, -0.1])
      cube([lever_switch_x, lever_switch_y, tray_t + 0.2]);
  }
}

module fit_coupon() {
  // Print this first to validate insert and lid fits before printing the enclosure.
  difference() {
    union() {
      cube([35, 25, 8]);
      translate([25, 5, 0]) cylinder(d = boss_d, h = 15);
    }
    translate([5, 5, -0.1]) cylinder(d = m3_clearance_d, h = 8.2);
    translate([30, 10, 7]) cylinder(d = insert_hole_d, h = insert_hole_depth + 0.2);
  }
}

module assembly() {
  color("lightgray") base();
  color("orange")
    translate([wall + fit_clearance, wall + fit_clearance, floor_t + 2])
      evidence_tray();
  color("goldenrod")
    translate([wall + fit_clearance, service_y0 + fit_clearance, service_deck_z])
      service_deck();
  color("steelblue")
    translate([wall + fit_clearance, service_y0 + fit_clearance,
               base_h - service_cover_t]) service_cover();
  color("green", 0.65)
    translate([0, 0, base_h + lid_rim_h]) outer_lid();
}

module exploded() {
  color("lightgray") base();
  color("orange")
    translate([wall + fit_clearance, wall + fit_clearance, floor_t + 12])
      evidence_tray();
  color("goldenrod")
    translate([wall + fit_clearance, service_y0 + fit_clearance, service_deck_z + 12])
      service_deck();
  color("steelblue")
    translate([wall + fit_clearance, service_y0 + fit_clearance,
               base_h + 18]) service_cover();
  color("green", 0.65)
    translate([0, 0, base_h + lid_rim_h + 45]) outer_lid();
}

// ------------------------- part selection / export --------------------------
if (part == "base") {
  base();
} else if (part == "outer_lid") {
  translate([0, 0, lid_rim_h]) outer_lid();
} else if (part == "service_deck") {
  service_deck();
} else if (part == "service_cover") {
  service_cover();
} else if (part == "evidence_tray") {
  evidence_tray();
} else if (part == "fit_coupon") {
  fit_coupon();
} else if (part == "assembly") {
  assembly();
} else if (part == "exploded") {
  exploded();
} else {
  assert(false, "Unknown part. Use base, outer_lid, service_deck, service_cover, evidence_tray, fit_coupon, assembly or exploded.");
}
