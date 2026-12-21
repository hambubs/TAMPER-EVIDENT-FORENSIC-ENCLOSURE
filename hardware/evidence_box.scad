/*
  26MSDFR022 - simple evidence enclosure (v2)

  One box, five printed parts, no snap fits, no press fits, no support
  material. The only separately printed, bonded part is the reed holder
  (solvent-welded flat to the right inner wall). Clearances are loose
  (0.3 mm nominal) because nothing has been printed yet.

    base                     shell + 4 corner screw bosses (tapered corbels)
                             + full-perimeter platform ledge + rear USB-C slot
    lid_print                flat lid: 4 M3 screws, 2 LED holes with bosses,
                             keypad sticker on the outside (no aperture),
                             30 x 4 mm ribbon slot at rear (or front), magnet boss
    switch_platform_print    162 x 80 plate, 4 switch cups, 4 guide pegs,
                             lightening windows, terminal windows, notches
    evidence_platform_print  160 x 80 plate (ring + tongue + 4 lever pads),
                             4 guide tubes, LDR slot, notches
    reed_holder_print        U-block, 9.9 x 20 x 4 mm, solvent-welded to wall

  Vertical stack (mm) for bay_clear = 16.0, all along +Z from the desk:
     0.0 ..  1.2   floor
     1.2 .. 17.2   electronics bay (16.0 mm clear; header + plug stack UNVERIFIED)
    17.2 .. 18.4   switch plate        (supported on the ledge at z = 16.0..17.2)
    15.4           switch pin tips     (18.4 - 3.0 mm pins hang into the bay)
    18.4 .. 21.4   switch cups and guide pegs
    18.4 .. 28.4   switch body         (MEASURED 21 x 6 x 10 mm)
    28.4 .. 30.4   switch lever        (lever height 2.0 mm ASSUMED)
    30.4 .. 31.6   evidence plate      (rests on the four levers)
    31.6 .. 47.6   evidence envelope   (155 x 75 x 16 mm ASSUMED)
    41.6 .. 58.0   corner screw bosses (tapered corbel 41.6 -> 52.1, then 7x7)
    49.0 .. 53.0   reed holder         (bottom 1.4 mm above the evidence)
    53.8           magnet face and LED boss underside
    54.4 .. 58.0   lid lip
    58.0 .. 59.2   lid                 (overall height 59.2 mm)

  bay_clear = 16.0 is a DESIGN choice: a 2.54 mm header + female Dupont plug
  stack on a module PCB is about 12.5 mm (UNVERIFIED); the switch pin tips
  hang to z = 15.4, leaving 1.7 mm above that assumed stack (a 14 mm bay
  would collide). Raising bay_clear by 1 mm adds about 0.62 g of solid wall
  (perimeter x 1 mm x 1.2 mm wall = 0.6 cm3 x 1.04 g/cm3).

  Measured inputs: switch 21 x 6 x 10 mm (13 mm with terminals), magnet
  20 x 5 x 2 mm, LDR module 31 x 14 mm plan, keypad 76 x 69 mm (user input).
  Everything marked ASSUMED or UNVERIFIED is not a fit proof. OpenSCAD
  2021.01, millimetres.
*/
part = "assembly";
$fn = 48;

// ===================== 1. Shell ==========================================
box_x = 166;                  // DESIGN: 155 evidence + 5.5 each side + 2 x 1.2 wall
box_y = 86;                   // DESIGN: 75 evidence + 6.8 front + 1.8 rear + walls
wall_t = 1.2;                 // 2 x 0.6 mm extrusion
floor_t = 1.2;
lid_t = 1.2;
corner_r = 3.0;               // DESIGN
inner_x = box_x - 2 * wall_t; // 163.6
inner_y = box_y - 2 * wall_t; // 83.6
inner_r = corner_r - wall_t;  // 1.8
assert(inner_x > 0 && inner_y > 0 && inner_r > 0);

// ===================== 2. Vertical stack =================================
bay_clear = 16.0;             // DESIGN: module PCB + top header + Dupont plug (~12.5 UNVERIFIED)
                                  // + 1.7 mm clear of the switch pin tips
sw_plat_z = floor_t + bay_clear;              // 17.2 plate underside = ledge top
sw_plat_t = 1.2;
sw_plat_top = sw_plat_z + sw_plat_t;          // 18.4

switch_body_x = 21;           // MEASURED (user caliper)
switch_body_y = 6;            // MEASURED
switch_body_z = 10;           // MEASURED
switch_pin_z = 3.0;           // MEASURED: 13 mm overall - 10 mm body
pin_tip_z = sw_plat_top - switch_pin_z;       // 15.4
lever_h = 2.0;                // ASSUMED lever height above the body
lever_top_z = sw_plat_top + switch_body_z + lever_h;   // 30.4

ev_plat_z = lever_top_z;      // 30.4 evidence plate underside rests on the levers
ev_plat_t = 1.2;
ev_plat_top = ev_plat_z + ev_plat_t;          // 31.6

evidence_x = 155;             // ASSUMED phone envelope
evidence_y = 75;              // ASSUMED
evidence_z = 16;              // ASSUMED
evidence_x0 = (box_x - evidence_x) / 2;       // 5.5
evidence_y0 = 8.0;            // DESIGN: shifted rearward so the LDR slot (y 3..7) stays clear
evidence_top_z = ev_plat_top + evidence_z;    // 47.6
assert(evidence_y0 > 7.0, "evidence covers the LDR slot");
assert(evidence_y0 + evidence_y <= inner_y + wall_t - 1.0, "evidence hits the rear wall");
assert(evidence_x0 - wall_t >= 1.0, "evidence hits the side wall");
assert(pin_tip_z > floor_t + 12.5, "pin tips lower than the assumed header + plug stack");

// Corner screw boss envelope (geometry in section 5) sets the base height.
// The 7 x 7 block must hold the 5.0 mm pilot plus a 0.9 mm floor.
boss_w = 7.0;                 // DESIGN: 7 x 7 M3 boss
boss_inset = wall_t - 0.1;    // 1.1, merged 0.1 mm into both walls
boss_taper = 1.5;             // vertical run per 1 mm horizontal (33.7 deg from vertical)
boss_knee_z = evidence_top_z + 0.3;           // lowest corbel plane near the evidence corner
boss_knee_w = 4.2;            // corbel width at knee
boss_z_full = boss_knee_z + (boss_w - boss_knee_w) * boss_taper;
boss_tip_z = boss_knee_z - boss_knee_w * boss_taper;
boss_w_at_evidence = boss_knee_w - (boss_knee_z - evidence_top_z) / boss_taper;
boss_block_h = 5.9;           // full-width block height above boss_z_full
base_h = boss_z_full + boss_block_h;
assert(base_h > evidence_top_z + 6.0, "base too low");

// guide pegs (switch plate) and guide tubes (evidence plate)
guide_d = 4.0;                // guide peg diameter, DESIGN
guide_h = 3.0;                // peg height above the switch plate
guide_pos = [[46, 8], [120, 8], [46, 78], [120, 78]];
tube_od = 8.0;                // DESIGN
tube_len = 10.0;              // tube length below the plate underside
tube_bore_d = 5.4;            // 0.7 mm radial clearance around the peg
tube_bore = 3.0;              // blind bore depth at the tube mouth
tube_mouth_z = ev_plat_z - tube_len;          // 20.4
guide_travel = 2.0;           // free down-travel allowed by the guides; switch travel ASSUMED <= 2.0
assert(abs((tube_mouth_z - sw_plat_top) - guide_travel) < 1e-6,
       "guide tube mouth travel mismatch");
assert(abs(((tube_mouth_z + tube_bore) - (sw_plat_top + guide_h)) - guide_travel) < 1e-6,
       "guide peg / bore travel mismatch");
assert(tube_mouth_z > sw_plat_top, "guide tube touches the switch plate");

// ===================== 3. Lid features ===================================
keypad_w = 76;                // USER INPUT: membrane keypad stuck on the flat lid top
keypad_d = 69;                // USER INPUT
keypad_t = 1.6;               // ASSUMED sticker thickness (visual only)
keypad_x0 = box_x / 2 - keypad_w / 2;         // 45.0
keypad_y0 = box_y / 2 - keypad_d / 2;         // 8.5
ribbon_w = 21;                // ASSUMED ribbon width
ribbon_slot_w = 30.0;         // DESIGN: 21 mm ribbon + 4.5 mm each side for one LED wire
ribbon_x0 = box_x / 2 - ribbon_slot_w / 2;    // 68.0
ribbon_slot_d = 4.0;
ribbon_side = "rear";         // "rear" (default) or "front"; change only if the real ribbon exits there
assert(ribbon_side == "rear" || ribbon_side == "front", "ribbon_side must be rear or front");
notch_at_rear = ribbon_side == "rear";
ribbon_slot_y0 = notch_at_rear ? keypad_y0 + keypad_d - 0.5    // 77.0..81.0
                              : keypad_y0 - 3.5;               // 5.0..9.0 (front)

led_x = [22, 144];            // DESIGN: left and right of the keypad
led_y = 43;
led_boss = 10;                // DESIGN
led_boss_h = 4.2;             // boss underside z = base_h - 4.2
led_hole_d = 5.1;             // nominal 5 mm LED body + 0.1 (UNVERIFIED)
led_recess_d = 6.0;           // flange recess (UNVERIFIED)
led_recess_h = 1.0;

magnet_x = 5; magnet_y = 20; magnet_z = 2;    // MEASURED 20 x 5 x 2 mm, 5 mm is the pole face width
magnet_cx = 158; magnet_cy = 30;              // DESIGN: right rear, above the reed
magnet_boss_x = 10; magnet_boss_y = 24; magnet_boss_h = 4.2;
magnet_pocket_x = magnet_x + 0.6;   // 5.6, 0.3 mm per side, epoxy
magnet_pocket_y = magnet_y + 0.6;   // 20.6
magnet_pocket_z = magnet_z + 0.2;   // 2.2, 0.2 mm roof clearance under the magnet
magnet_face_z = base_h - magnet_boss_h;       // 53.8
assert(magnet_boss_h > magnet_pocket_z + 1.0, "magnet boss roof too thin");

// ===================== 4. Reed holder ====================================
reed_length = 16;             // ASSUMED glass body length
reed_d = 3.0;                 // ASSUMED glass diameter
reed_gap = 1.2;               // UNVERIFIED target: magnet face to glass surface at rest
reed_slot_w = reed_d + 0.6;   // 3.6 channel width
reed_cx = magnet_cx; reed_cy = magnet_cy;
reed_glass_top_z = magnet_face_z - reed_gap;          // 52.6
reed_glass_bottom_z = reed_glass_top_z - reed_d;      // 49.6
holder_x0 = 154.9;            // DESIGN: channel centre at x = 158.0, flush with the right wall
holder_y0 = 20.0;
holder_w = box_x - wall_t - holder_x0;                // 9.9, flush with right inner wall
holder_d = 20.0;
holder_floor_t = 0.6;
holder_bottom_z = reed_glass_bottom_z - holder_floor_t;  // 49.0
holder_h = 4.0;
holder_top_z = holder_bottom_z + holder_h;            // 51.0
assert(reed_length < holder_d, "reed glass longer than the channel");
assert(holder_x0 + holder_w == box_x - wall_t, "reed holder not flush with the right wall");
assert(abs((reed_cx - holder_x0) - (156.2 - 154.9) - reed_slot_w / 2) < 1e-6,
       "reed channel not at x 156.2..159.8");
assert(reed_cx - reed_slot_w / 2 > holder_x0 + 0.5, "reed channel breaks the holder wall");
assert(reed_cx + reed_slot_w / 2 < holder_x0 + holder_w - 0.5, "reed channel breaks the holder wall");
assert(holder_bottom_z - evidence_top_z >= 1.0, "reed holder hits the evidence");
assert(holder_top_z - reed_glass_top_z >= 0.3, "reed glass not below holder wall tops");
assert(magnet_face_z - holder_top_z >= 0.5, "magnet boss touches the reed holder");

// ===================== 5. Corner screw bosses ============================
// (boss envelope constants and base_h are derived in section 2)
assert(boss_tip_z > ev_plat_top + 5.0, "corbel reaches the evidence plate");
assert(boss_z_full < base_h, "boss too tall");
assert(boss_inset + boss_w_at_evidence <= evidence_x0 - 0.3,
       "boss corbel closer than 0.3 mm to the evidence corner");
screw_xy = [boss_inset + boss_w / 2, box_x - boss_inset - boss_w / 2];  // x: 4.6, 161.4
screw_yy = [boss_inset + boss_w / 2, box_y - boss_inset - boss_w / 2];  // y: 4.6, 81.4
screw_pilot_d = 2.5;          // DESIGN TARGET: M3 self-tapping pilot in ABS, UNVERIFIED
screw_pilot_depth = 5.0;      // M3 x 6 pan head: 4.8 mm thread engagement below the boss top
lid_screw_d = 3.4;            // ISO M3 clearance
assert(base_h - screw_pilot_depth >= boss_z_full + 0.5, "pilot hole leaves the full-width boss");
assert(screw_pilot_d >= 2.0 && screw_pilot_d <= 2.6, "pilot outside ABS self-tap range");

// ===================== 6. Platform ledges ================================
ledge_w = 3.0;                // DESIGN: 3 mm wide shelf inside the wall face
ledge_t = 1.2;
ledge_z0 = sw_plat_z - ledge_t;               // 16.0
assert(ledge_z0 > floor_t + 2.0, "ledge too low for wiring");

// ===================== 7. Switch platform ================================
sw_plat_x = 162.0; sw_plat_y = 80.0;          // 0.8 mm side clearance, 1.8 mm front/rear
sw_plat_x0 = (box_x - sw_plat_x) / 2;         // 2.0
sw_plat_y0 = (box_y - sw_plat_y) / 2;         // 3.0
cup_clear = 0.3;              // per side around the 21 x 6 mm body
cup_wall = 1.2;
cup_h = 3.0;                  // cup wall height above the plate top
cup_x = switch_body_x + 2 * cup_clear + 2 * cup_wall;   // 24.0
cup_y = switch_body_y + 2 * cup_clear + 2 * cup_wall;   // 9.0
cup_x0 = [14.0, box_x - 14.0 - cup_x];        // 14, 128
cup_y0 = [13.5, box_y - 13.5 - cup_y];        // 13.5, 63.5
cups = [[cup_x0[0], cup_y0[0]], [cup_x0[1], cup_y0[0]],
        [cup_x0[0], cup_y0[1]], [cup_x0[1], cup_y0[1]]];
// terminal windows through the plate, both ends of every cup (switch orientation
// does not matter); 4.4 x 4.0 at local x 1.3 and 18.3, y 2.5.
// The terminal row/pitch is ASSUMED (9.5 mm) and UNVERIFIED; the windows are
// oversized and the switch sits on the cup floor, pins hanging into the bay.
term_win = [[1.3, 2.5, 4.4, 4.0], [18.3, 2.5, 4.4, 4.0]];
sw_windows = [[42, 14, 82, 58], [16, 25, 22, 36], [128, 25, 22, 36]];
ev_plat_x = 160.0; ev_plat_y = 80.0;
ev_plat_x0 = (box_x - ev_plat_x) / 2;         // 3.0
ev_plat_y0 = (box_y - ev_plat_y) / 2;         // 3.0
// ribbon notches cut in BOTH plates on front and rear edges, so flipping
// ribbon_side only changes the lid
ribbon_notches = [[ribbon_x0, ev_plat_y0, ribbon_slot_w, 7.0],
                  [ribbon_x0, box_y - ev_plat_y0 - 7.0, ribbon_slot_w, 7.0]];
// ===================== 8. Evidence platform ==============================
pad_x = [18.0, 132.0];        // 16 mm wide lever pads
pad_w = 16.0;
pad_y = [10.0, 61.0];         // 15 mm deep, overlaps the front/rear ring strips by 3 mm
pad_d = 15.0;
// contact patches carried by the pads (must stay solid above every lever)
contact_x = [23.0, 137.0];
contact_w = 6.0;
contact_y = [16.5, 66.5];
contact_d = 3.0;
for (o = cups) {
  // every lever contact patch lies inside one pad
  lever_cx = o[0] + cup_x / 2;
  lever_cy = o[1] + cup_y / 2;
  covered = ((lever_cx - contact_w / 2 >= pad_x[0] && lever_cx + contact_w / 2 <= pad_x[0] + pad_w) ||
             (lever_cx - contact_w / 2 >= pad_x[1] && lever_cx + contact_w / 2 <= pad_x[1] + pad_w)) &&
            ((lever_cy - contact_d / 2 >= pad_y[0] && lever_cy + contact_d / 2 <= pad_y[0] + pad_d) ||
             (lever_cy - contact_d / 2 >= pad_y[1] && lever_cy + contact_d / 2 <= pad_y[1] + pad_d));
  assert(covered, str("lever contact not covered by a pad at cup ", o));
}
// LDR tongue and slot in the front strip, ahead of the evidence (evidence_y0 = 8)
tongue_x0 = 52.0; tongue_w = 14.0;            // LDR module plan 31 x 14 mm fits under the tongue
ldr_slot_x0 = 54.0; ldr_slot_w = 10.0;
ldr_slot_y0 = ev_plat_y0; ldr_slot_d = 4.0;   // y 3..7
assert(ldr_slot_x0 >= tongue_x0 && ldr_slot_x0 + ldr_slot_w <= tongue_x0 + tongue_w,
       "LDR slot outside the tongue");
assert(ldr_slot_y0 + ldr_slot_d <= evidence_y0 - 1.0, "LDR slot under the evidence");
// reed wire notches: evidence plate x 158..163, switch plate x 161..164, y 24..38
reed_notch_y0 = 24.0; reed_notch_y1 = 38.0;
reed_drop_x = 162.0;          // DESIGN: where the two reed leads turn down through the notches
reed_ev_notch = [158.0, reed_notch_y0, ev_plat_x0 + ev_plat_x - 158.0, reed_notch_y1 - reed_notch_y0];
reed_sw_notch = [161.0, reed_notch_y0, sw_plat_x0 + sw_plat_x - 161.0, reed_notch_y1 - reed_notch_y0];
assert(reed_drop_x > 161.3 && reed_drop_x < 162.7,
       "reed drop line outside the overlap of both notches with clearance");
// ===================== 9. USB-C service slot =============================
usb_slot_w = 12.0; usb_slot_h = 7.0;          // DESIGN: generous around an UNVERIFIED plug
usb_slot_cx = 23.2;                           // DESIGN: ESP32 left-rear, board centre x
usb_slot_z0 = 2.5;                            // z 2.5..9.5
assert(usb_slot_cx - usb_slot_w / 2 > wall_t + 2.0, "USB slot too close to the corner");
assert(usb_slot_z0 > floor_t && usb_slot_z0 + usb_slot_h < sw_plat_z - 1.0,
       "USB slot out of the rear wall");

// ===================== 10. 2D helper =====================================
module rrect(x, y, r) {
  assert(r >= 0 && r < min(x, y) / 2 + 1e-6);
  offset(r = r) square([x - 2 * r, y - 2 * r], center = true);
}

// ===================== 11. Base ==========================================
module shell() {
  difference() {
    translate([box_x / 2, box_y / 2, 0])
      linear_extrude(height = base_h) rrect(box_x, box_y, corner_r);
    translate([box_x / 2, box_y / 2, floor_t])
      linear_extrude(height = base_h - floor_t + 1)
        rrect(inner_x, inner_y, inner_r);
  }
}

module platform_ledges() {
  difference() {
    translate([0, 0, ledge_z0])
      linear_extrude(height = ledge_t)
        difference() {
          square([box_x, box_y]);
          translate([wall_t + ledge_w, wall_t + ledge_w])
            square([inner_x - 2 * ledge_w, inner_y - 2 * ledge_w]);
        }
    // ribbon passage gaps, front and rear
    translate([ribbon_x0, -0.5, ledge_z0 - 0.1])
      cube([ribbon_slot_w, wall_t + ledge_w + 1.0, ledge_t + 0.2]);
    translate([ribbon_x0, box_y - wall_t - ledge_w - 0.5, ledge_z0 - 0.1])
      cube([ribbon_slot_w, wall_t + ledge_w + 1.0, ledge_t + 0.2]);
    // reed wire passage gap on the right side
    translate([box_x - wall_t - ledge_w - 0.5, reed_notch_y0, ledge_z0 - 0.1])
      cube([ledge_w + 1.0, reed_notch_y1 - reed_notch_y0, ledge_t + 0.2]);
  }
}

// Corner screw boss, built in corner-local coordinates so no negative scale
// or mirror is needed. u runs inward from the nearest side wall, v from the
// nearest front/rear wall, both measured from the outer box corner.
module corner_box(sx, sy, u0, v0, du, dv, z0, dz) {
  x0 = sx == 0 ? u0 : box_x - u0 - du;
  y0 = sy == 0 ? v0 : box_y - v0 - dv;
  translate([x0, y0, z0]) cube([du, dv, dz]);
}

module corner_boss(sx, sy) {
  screw_x = sx == 0 ? screw_xy[0] : screw_xy[1];
  screw_y = sy == 0 ? screw_yy[0] : screw_yy[1];
  difference() {
    union() {
      // tapered corbel: starts as a hairline at the wall corner (z = boss_tip_z)
      // and widens at 33.7 deg from vertical to the full 7 x 7 block (z = boss_z_full)
      hull() {
        corner_box(sx, sy, boss_inset, boss_inset, 0.02, 0.02, boss_tip_z, 0.02);
        corner_box(sx, sy, boss_inset, boss_inset, boss_w, boss_w, boss_z_full, 0.02);
      }
      corner_box(sx, sy, boss_inset, boss_inset, boss_w, boss_w, boss_z_full,
                 base_h - boss_z_full);
    }
    // M3 self-tapping pilot, 5.0 mm deep from the boss top face (z = base_h)
    translate([screw_x, screw_y, base_h - screw_pilot_depth])
      cylinder(d = screw_pilot_d, h = screw_pilot_depth + 1.0);
  }
}

module base() {
  difference() {
    union() {
      shell();
      platform_ledges();
      for (sx = [0, 1]) for (sy = [0, 1]) corner_boss(sx, sy);
    }
    // rear USB-C service slot (through the rear wall)
    translate([usb_slot_cx - usb_slot_w / 2, box_y - wall_t - 0.1, usb_slot_z0])
      cube([usb_slot_w, wall_t + 0.2, usb_slot_h]);
  }
}

// ===================== 12. Switch platform ===============================
module switch_platform() {
  difference() {
    union() {
      translate([sw_plat_x0, sw_plat_y0, sw_plat_z])
        cube([sw_plat_x, sw_plat_y, sw_plat_t]);
      for (o = cups) {
        translate([o[0], o[1], sw_plat_top])
          cube([cup_x, cup_wall, cup_h]);
        translate([o[0], o[1] + cup_y - cup_wall, sw_plat_top])
          cube([cup_x, cup_wall, cup_h]);
        translate([o[0], o[1] + cup_wall, sw_plat_top])
          cube([cup_wall, cup_y - 2 * cup_wall, cup_h]);
        translate([o[0] + cup_x - cup_wall, o[1] + cup_wall, sw_plat_top])
          cube([cup_wall, cup_y - 2 * cup_wall, cup_h]);
      }
      for (g = guide_pos)
        translate([g[0], g[1], sw_plat_top]) cylinder(d = guide_d, h = guide_h);
    }
    // lightening windows: the plate is a frame around four solid corner pads
    for (w = sw_windows)
      translate([w[0], w[1], sw_plat_z - 0.1])
        cube([w[2], w[3], sw_plat_t + 0.2]);
    // terminal windows under every cup, both ends, orientation-agnostic
    for (o = cups) for (tw = term_win)
      translate([o[0] + tw[0], o[1] + tw[1], sw_plat_z - 0.1])
        cube([tw[2], tw[3], sw_plat_t + 0.2]);
    // ribbon notches on both edges (front edge y 3..10, rear edge y 76..83)
    for (n = ribbon_notches)
      translate([n[0], n[1] - 0.5, sw_plat_z - 0.1])
        cube([n[2], n[3] + 1.0, sw_plat_t + 0.2]);
    // reed wire notch on the right edge (x 161..164, y 24..38)
    translate([reed_sw_notch[0], reed_sw_notch[1] - 0.5, sw_plat_z - 0.1])
      cube([reed_sw_notch[2] + 0.5, reed_sw_notch[3] + 1.0, sw_plat_t + 0.2]);
  }
}

module switch_platform_print() {
  translate([0, 0, -sw_plat_z]) switch_platform();
}
// ===================== 13. Evidence platform =============================
// Ring 10 mm wide + LDR tongue + 4 lever pads (sits directly over the levers)
// + 4 guide tubes below. The lever pads are solid; there are no lightening
// holes above the switch contact patches.
module evidence_plate_2d() {
  union() {
    difference() {
      translate([ev_plat_x0, ev_plat_y0]) square([ev_plat_x, ev_plat_y]);
      translate([ev_plat_x0 + 10, ev_plat_y0 + 10])
        square([ev_plat_x - 20, ev_plat_y - 20]);        // inner opening 140 x 60
    }
    translate([tongue_x0, ev_plat_y0]) square([tongue_w, ev_plat_y]);
    for (px = pad_x) for (py = pad_y)
      translate([px, py]) square([pad_w, pad_d]);
  }
}

module evidence_platform() {
  difference() {
    union() {
      translate([0, 0, ev_plat_z])
        linear_extrude(height = ev_plat_t) evidence_plate_2d();
      for (g = guide_pos)
        translate([g[0], g[1], tube_mouth_z])
          cylinder(d = tube_od, h = tube_len + 0.05);
    }
    // blind guide bores, 3.0 mm deep from each tube mouth (ceiling = mouth + 3.0)
    for (g = guide_pos)
      translate([g[0], g[1], tube_mouth_z - 0.05])
        cylinder(d = tube_bore_d, h = tube_bore + 0.05);
    // LDR slot in the front strip, open to the front edge (x 54..64, y 3..7)
    translate([ldr_slot_x0, ldr_slot_y0 - 0.5, ev_plat_z - 0.1])
      cube([ldr_slot_w, ldr_slot_d + 0.5, ev_plat_t + 0.2]);
    // ribbon notches, front and rear edges
    for (n = ribbon_notches)
      translate([n[0], n[1] - 0.5, ev_plat_z - 0.1])
        cube([n[2], n[3] + 1.0, ev_plat_t + 0.2]);
    // reed wire notch on the right edge (x 158..163, y 24..38)
    translate([reed_ev_notch[0], reed_ev_notch[1] - 0.5, ev_plat_z - 0.1])
      cube([reed_ev_notch[2] + 0.5, reed_ev_notch[3] + 1.0, ev_plat_t + 0.2]);
  }
}

// Print upside-down: plate underside (with tubes) faces up, no support.
module evidence_platform_print() {
  translate([0, box_y, ev_plat_top]) rotate([180, 0, 0]) evidence_platform();
}

// ===================== 14. Reed holder ===================================
module reed_holder() {
  translate([holder_x0, holder_y0, holder_bottom_z])
    difference() {
      cube([holder_w, holder_d, holder_h]);
      // channel open at the top and both ends; 0.6 mm floor stays
      translate([reed_cx - holder_x0 - reed_slot_w / 2, -0.1,
                 reed_glass_bottom_z - holder_bottom_z])
        cube([reed_slot_w, holder_d + 0.2, holder_h]);
    }
}

module reed_holder_print() {
  translate([-holder_x0, -holder_y0, -holder_bottom_z]) reed_holder();
}

// ===================== 15. Lid ===========================================
lip_clear = 0.3;              // DESIGN TARGET, coupon recommended
lip_h = 3.6;
lip_t = 1.2;
lip_z0 = base_h - lip_h;      // 54.4
lip_corner_cut = boss_inset + boss_w + 0.3;   // 8.4, 0.3 mm around the corner boss
assert(lip_corner_cut <= 12.0, "lid lip corner cut-out too large");
assert(lip_z0 > holder_top_z + 1.0, "lid lip reaches the reed holder");

module lid_shell() {
  translate([box_x / 2, box_y / 2, base_h])
    linear_extrude(height = lid_t) rrect(box_x, box_y, corner_r);
}

module lid_lip() {
  translate([box_x / 2, box_y / 2, lip_z0])
    linear_extrude(height = lip_h + 0.05)
      difference() {
        difference() {
          rrect(inner_x - 2 * lip_clear, inner_y - 2 * lip_clear,
                inner_r - lip_clear);
          rrect(inner_x - 2 * lip_clear - 2 * lip_t,
                inner_y - 2 * lip_clear - 2 * lip_t,
                max(0.05, inner_r - lip_clear - lip_t));
        }
        // corner cut-outs around the 7 x 7 screw bosses
        for (cx = [-box_x / 2, box_x / 2 - lip_corner_cut])
          for (cy = [-box_y / 2, box_y / 2 - lip_corner_cut])
            translate([cx, cy]) square([lip_corner_cut, lip_corner_cut]);
      }
}

module lid_bosses() {
  // magnet boss under the lid, pocket open downward, magnet glued flush
  // with the boss underside (z = magnet_face_z)
  translate([magnet_cx, magnet_cy, base_h - magnet_boss_h])
    difference() {
      linear_extrude(height = magnet_boss_h + 0.05)
        rrect(magnet_boss_x, magnet_boss_y, 1.0);
      translate([-magnet_pocket_x / 2, -magnet_pocket_y / 2, -0.01])
        cube([magnet_pocket_x, magnet_pocket_y, magnet_pocket_z + 0.01]);
    }
  // LED bosses under the lid, 10 x 10 x 4.2, underside z = base_h - 4.2
  for (x = led_x)
    translate([x - led_boss / 2, led_y - led_boss / 2, base_h - led_boss_h])
      cube([led_boss, led_boss, led_boss_h + 0.05]);
}

module lid() {
  difference() {
    union() {
      lid_shell();
      lid_lip();
      lid_bosses();
    }
    // keypad ribbon slot through the lid only: 30 x 4, rear y 77..81 or front y 5..9
    translate([ribbon_x0, ribbon_slot_y0, base_h - 0.1])
      cube([ribbon_slot_w, ribbon_slot_d, lid_t + 0.2]);
    // LED body holes and flange recesses (LED inserted from inside)
    for (x = led_x) {
      translate([x, led_y, base_h - led_boss_h - 0.1])
        cylinder(d = led_hole_d, h = lid_t + led_boss_h + 0.2);
      translate([x, led_y, base_h + lid_t - led_recess_h])
        cylinder(d = led_recess_d, h = led_recess_h + 0.1);
    }
    // M3 clearance holes through the lid
    for (x = screw_xy) for (y = screw_yy)
      translate([x, y, base_h - 0.1])
        cylinder(d = lid_screw_d, h = lid_t + 0.2);
  }
}

// Print top face down: lip, magnet boss and LED bosses grow upward, no support.
module lid_print() {
  translate([0, box_y, base_h + lid_t]) rotate([180, 0, 0]) lid();
}
// ===================== 16. Visual placeholders (never printed) ===========
module switch_placeholders() {
  for (o = cups) {
    bx = o[0] + (cup_x - switch_body_x) / 2;
    by = o[1] + (cup_y - switch_body_y) / 2;
    translate([bx, by, sw_plat_top])
      cube([switch_body_x, switch_body_y, switch_body_z]);
    translate([bx + switch_body_x / 2 - contact_w / 2,
               by + switch_body_y / 2 - contact_d / 2,
               sw_plat_top + switch_body_z])
      cube([contact_w, contact_d, lever_h]);
  }
}

module evidence_block() {
  translate([evidence_x0, evidence_y0, ev_plat_top])
    cube([evidence_x, evidence_y, evidence_z]);
}

module keypad_sticker() {
  translate([keypad_x0, keypad_y0, base_h + lid_t])
    cube([keypad_w, keypad_d, keypad_t]);
}

// Suggested bay floor plan (visual only, UNVERIFIED envelopes, no printed bays):
// ESP32-S3 left-rear, microSD front-centre, DS3231 right-front, MPU6050 right-mid.
// Ribbon landing zones x 68..98 at y 3..12 and y 74..83 stay clear; the strip
// x 160.5..164.8 stays clear for the reed leads.
module bay_modules() {
  color("Black")
    translate([usb_slot_cx - 25.4 / 2, box_y - wall_t - 1.5 - 62.74, floor_t])
      cube([25.4, 62.74, 1.6]);                             // ESP32-S3 reference
  color("DarkSlateGray") translate([40, 44, floor_t]) cube([42, 24, 1.6]);   // microSD
  color("Navy") translate([100, 14, floor_t]) cube([38, 22, 1.6]);           // DS3231
  color("Purple") translate([104, 46, floor_t]) cube([22, 17, 1.6]);         // MPU6050
}

// LDR module 31 x 14 mm glued under the tongue (visual only; component height,
// sensor position and orientation are UNVERIFIED).
module ldr_module_placeholder() {
  translate([tongue_x0, 4.0, ev_plat_z - 1.6]) cube([tongue_w, 31.0, 1.6]);
}

// ===================== 17. Collision checks (zero volume expected) =======
// Plane contacts at seating faces are intended and give a zero-volume
// intersection; any positive volume is an interference. Lever contact is
// checked by the companion script evidence_box_checks.py as well.
module collision_lid_base() { intersection() { lid(); base(); } }
module collision_swplat_base() { intersection() { switch_platform(); base(); } }
module collision_evplat_base() { intersection() { evidence_platform(); base(); } }
module collision_evplat_swplat() { intersection() { evidence_platform(); switch_platform(); } }
module collision_evplat_swplat_pressed() {
  intersection() { translate([0, 0, -guide_travel]) evidence_platform(); switch_platform(); }
}
module collision_evplat_switches() { intersection() { evidence_platform(); switch_placeholders(); } }
module collision_evidence_evplat() { intersection() { evidence_block(); evidence_platform(); } }
module collision_evidence_base() { intersection() { evidence_block(); base(); } }
module collision_evidence_base_pressed() {
  intersection() { translate([0, 0, -guide_travel]) evidence_block(); base(); }
}
module collision_evidence_lid() { intersection() { evidence_block(); lid(); } }
module collision_switches_base() { intersection() { switch_placeholders(); base(); } }
module collision_switches_lid() { intersection() { switch_placeholders(); lid(); } }
module collision_evplat_lid() { intersection() { evidence_platform(); lid(); } }
module collision_reed_lid() { intersection() { reed_holder(); lid(); } }
module collision_reed_evidence() { intersection() { reed_holder(); evidence_block(); } }
module collision_reed_base() { intersection() { reed_holder(); base(); } }
module collision_ldrmod_swplat_pressed() {
  intersection() { translate([0, 0, -guide_travel]) ldr_module_placeholder(); switch_platform(); }
}

// ===================== 18. Views =========================================
module assembly() {
  color("SteelBlue") base();
  color("WhiteSmoke") reed_holder();
  color("Orange") switch_platform();
  color("DimGray") switch_placeholders();
  color("MediumSeaGreen") evidence_platform();
  color("Gainsboro") evidence_block();
  color("SteelBlue") lid();
  color("LightSteelBlue") keypad_sticker();
}

// Base without the lid or the evidence, so the platform stack stays visible.
module open_view() {
  color("SteelBlue") base();
  color("WhiteSmoke") reed_holder();
  color("Tan") ldr_module_placeholder();
  color("Orange") switch_platform();
  color("DimGray") switch_placeholders();
  color("MediumSeaGreen") evidence_platform();
}

module floor_plan() {
  color("SteelBlue") base();
  color("WhiteSmoke") reed_holder();
  bay_modules();
}

module exploded() {
  color("SteelBlue") base();
  color("WhiteSmoke") reed_holder();
  color("DarkSlateGray") bay_modules();
  translate([0, 0, 26]) {
    color("Orange") switch_platform();
    color("DimGray") switch_placeholders();
  }
  translate([0, 0, 54]) {
    color("MediumSeaGreen") evidence_platform();
    color("Tan") ldr_module_placeholder();
  }
  translate([0, 0, 78]) color("Gainsboro") evidence_block();
  translate([0, 0, 108]) {
    color("SteelBlue") lid();
    color("LightSteelBlue") keypad_sticker();
  }
}

// ===================== 19. Dispatch ======================================
if (part == "base") base();
else if (part == "lid") lid();
else if (part == "lid_print") lid_print();
else if (part == "switch_platform") switch_platform();
else if (part == "switch_platform_print") switch_platform_print();
else if (part == "evidence_platform") evidence_platform();
else if (part == "evidence_platform_print") evidence_platform_print();
else if (part == "reed_holder") reed_holder();
else if (part == "reed_holder_print") reed_holder_print();
else if (part == "evidence_block") evidence_block();
else if (part == "switch_placeholders") switch_placeholders();
else if (part == "keypad_sticker") keypad_sticker();
else if (part == "bay_modules") bay_modules();
else if (part == "ldr_module_placeholder") ldr_module_placeholder();
else if (part == "collision_lid_base") collision_lid_base();
else if (part == "collision_swplat_base") collision_swplat_base();
else if (part == "collision_evplat_base") collision_evplat_base();
else if (part == "collision_evplat_swplat") collision_evplat_swplat();
else if (part == "collision_evplat_swplat_pressed") collision_evplat_swplat_pressed();
else if (part == "collision_evplat_switches") collision_evplat_switches();
else if (part == "collision_evidence_evplat") collision_evidence_evplat();
else if (part == "collision_evidence_base") collision_evidence_base();
else if (part == "collision_evidence_base_pressed") collision_evidence_base_pressed();
else if (part == "collision_evidence_lid") collision_evidence_lid();
else if (part == "collision_switches_base") collision_switches_base();
else if (part == "collision_switches_lid") collision_switches_lid();
else if (part == "collision_evplat_lid") collision_evplat_lid();
else if (part == "collision_reed_lid") collision_reed_lid();
else if (part == "collision_reed_evidence") collision_reed_evidence();
else if (part == "collision_reed_base") collision_reed_base();
else if (part == "collision_ldrmod_swplat_pressed") collision_ldrmod_swplat_pressed();
else if (part == "assembly") assembly();
else if (part == "open_view") open_view();
else if (part == "floor_plan") floor_plan();
else if (part == "exploded") exploded();
else assert(false, str("unknown part ", part));
