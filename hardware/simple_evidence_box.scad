/*
  26MSDFR022 — compact single-chamber evidence box, 100 g target
  OpenSCAD 2021.01

  User decisions, 12 Dec 2026:
  - Redesign toward 100 g; printed side clips; keypad ribbon at the FRONT edge.
  - Phone evidence envelope and four corner lever switches; no internal power bank.

  Evidence 155 x 75 x 16 mm, modules except ESP32 and reed/magnet are inherited
  envelopes and remain UNVERIFIED. No physical fit, strength, light-tightness,
  switch actuation or printed mass is claimed until coupons/prints are measured.
  The 245 g solid-wall predecessor is simple_evidence_box_solid_245g.scad.

  Power consequence: no internal bank means a single rear USB-C service inlet.
  It is for the ESP32 supply only, never for the evidence phone. Its connector
  position and light sealing are UNVERIFIED until the exact board is fitted.
*/

part = "assembly";
$fn = 48;

// 1. Shell and internal stack (all dimensions in mm)
box_x = 166;                  // DESIGN: phone + platform margins + 1.2 walls
box_y = 86;
base_h = 45;                  // DESIGN: reed/magnet/LDR sit above phone top
wall_t = 1.2;                 // 2 x 0.6 mm extrusion
floor_t = 1.2;                // 2 x 0.6 mm extrusion
lid_t = 1.2;                  // 2 x 0.6 mm extrusion
corner_r = 3.0;
printable_x = 205;            // Orca machine / LIGHTWEIGHT_ENCLOSURE_SPEC.md:6
printable_y = 220;

inner_x = box_x - 2 * wall_t;
inner_y = box_y - 2 * wall_t;
inner_r = corner_r - wall_t;

// 2. Lid lip and printed clips
lip_h = 3.6;
lip_t = 1.2;
lip_clear = 0.30;             // DESIGN TARGET, coupon required
clip_x = 77;                  // two 12 mm clips, front and rear centre
clip_w = 12;
clip_t = 2.4;                 // 4 x 0.6 mm extrusion; thicker root, less peel
rib_bottom_z = 20.0;          // moved down 4 mm: longer beam = lower root strain
rib_top_z = 24.0;
rib_projection = 1.0;         // 1.0 mm deep catch face (was 0.8)
rib_wall_overlap = 0.05;      // existing design union overlap into the wall
// Conservative FDM positive-feature minimum from the approved MemPalace
// dfam-check node (earthtojake/text-to-cad, MIT).  The old rib hull used
// 0.10 mm end slabs; this makes every section at least 0.80 mm.  The source
// says this limit has no measured counterpart, so rib strength still requires
// the printed coupon rather than a calculated PASS.
rib_min_section = 0.8;
rib_top_projection = rib_min_section - rib_wall_overlap; // 0.75 mm
clip_gap = 0.3;               // clearance between clip inner face and rib outer face
clip_outer_y = -(rib_projection + clip_gap + clip_t); // -3.7; inner face -1.3
hook_top_z = rib_bottom_z - 0.05; // 0.05 mm assembly clearance; ledge contacts on lift
hook_body_bottom_z = hook_top_z - 1.2;
hook_ledge_depth = 1.1;       // 0.8 mm under the rib + 0.3 mm to the body face
hook_ledge_t = 0.72;          // 3 x 0.24 mm layers
clip_root_overlap_z = 0.6;    // body extends into lid top plate, no butt seam
clip_flange_overlap_y = 0.5;  // flange extends into lid shell, no butt seam
clip_gusset_h = 8.0;          // root buttress below lid, outside the wall
clip_gusset_d = 1.0;          // buttress depth; 0.3 mm clear of the outer wall

// 3. Keypad (76 x 69 user input; pad thickness ASSUMED)
keypad_w = 76;
keypad_d = 69;
keypad_recess_r = 2.0;
// The aperture is intentionally not widened with an invented FDM clearance:
// body versus button-field definition, pad thickness and printed-hole tolerance
// are still unmeasured. enclosure_fit_matrix.py therefore reports this as
// UNVERIFIED and requires the interface coupon before any lid fit is claimed.
keypad_pad_t = 1.6;           // ASSUMED, measure
backer_t = 0.96;              // 4 x 0.24 mm layers; glued, not free-standing
backer_overlap = 2.0;
bezel_t = 1.68;               // 7 x 0.24 mm layers; face recess = 2.88 - pad_t
ribbon_w = 21;
ribbon_slot_w = ribbon_w + 1.0;
ribbon_slot_d = 1.6;
ribbon_tunnel_h = 6.0;        // tunnel/support block height below the lid
backer_notch_d = 3.1;         // Y depth of the ribbon relief in the backer

// 4. Evidence, switches and platform
evidence_x = 155;             // ASSUMED phone envelope
evidence_y = 75;
evidence_z = 16;
platform_x = 160;
platform_y = 80;
platform_t = 1.2;
platform_z = 18.0;
lever_clear = 0.5;
lever_t = 2.0;                // ASSUMED lever height above the body
// MEASURED switch (user, 13 Dec 2026): 21 long x 6 wide x 10 mm body, 13 mm
// including the terminals, i.e. 3 mm of pin BELOW the body. The body therefore
// sits on the plate and its terminals must pass THROUGH the plate into the
// tower cavity; a blind plate would lift the switch 3 mm and jam the platform.
switch_body_x = 21;
switch_body_y = 6;
switch_body_z = 10;
switch_pin_z = 3.0;           // 13 - 10, terminal length below the body
tower_x = switch_body_x + 0.6 + 2 * 1.2;   // 24.0, 0.3 mm per side
tower_y = switch_body_y + 0.6 + 2 * 1.2;   // 9.0
tower_wall = 1.2;
tower_plate_t = 1.8;          // 3 x 0.6 mm extrusion: M2 self-tap engagement
tower_plate_top_z = platform_z - lever_clear - lever_t - switch_body_z; // 5.5
tower_plate_z = tower_plate_top_z - tower_plate_t;                // 3.7
// Terminal tips reach 5.5 - 3 = 2.5 mm, i.e. 1.3 mm above the 1.2 mm base floor.
switch_pin_tip_z = tower_plate_top_z - switch_pin_z;
// Towers overlap the inner walls by 0.1 mm. At exactly wall_t the tower side
// faces were coplanar with the rounded inner wall faces, which produced 16
// degenerate triangles at the four rounded corners; the overlap removes the
// coincident-face union without moving the switch cavity by more than 0.1 mm.
tower_inset = wall_t - 0.1;
tower_positions = [[tower_inset, tower_inset],
                   [box_x - tower_inset - tower_x, tower_inset],
                   [tower_inset, box_y - tower_inset - tower_y],
                   [box_x - tower_inset - tower_x, box_y - tower_inset - tower_y]];
platform_top_z = platform_z + platform_t;
evidence_top_z = platform_top_z + evidence_z;

// 5. Reed/magnet on the RIGHT side, above the phone
// The reed sits in an OPEN-TOP channel: a 0.2 mm printed roof over a glass tube
// is neither printable nor serviceable. The lid magnet boss comes down to
// 40.8 mm, 0.2 mm above the channel walls, and the channel ends are open for
// the leads. reed_length is the glass body; the leads pass the open ends.
reed_center_x = 154;
reed_center_y = 43;
reed_length = 16;             // ASSUMED glass body length
reed_d = 3.0;                 // ASSUMED glass diameter
reed_slot_x = reed_d + 0.6;   // 3.6
reed_slot_y = 20;             // body + 2 mm lead exit at each end
reed_slot_z = 4.0;            // open-top channel depth
reed_shelf_x0 = 148;
reed_shelf_y0 = 33;
reed_shelf_w = 16.8;          // right face flush with the wall inner face 164.8
reed_shelf_d = 20;            // = reed_slot_y
reed_shelf_z0 = 36.0;         // 0.8 above the 35.2 evidence top
reed_shelf_t = 4.6;           // top 40.6, below the 40.8 magnet boss
reed_slot_z0 = 36.6;          // 0.6 mm channel floor
// MEASURED magnet (user, 13 Dec 2026): 20 x 5 x 2 mm. Its 20 mm length lies
// along Y, parallel to the reed glass, so the pocket fits inboard of the lip.
magnet_x = 5;
magnet_y = 20;
magnet_z = 2;
magnet_boss_x = 10.0;         // 2.2 mm side wall around the 5.6 mm pocket
magnet_boss_y = 24.0;         // 1.7 mm end wall around the 20.6 mm pocket
magnet_boss_h = 4.2;
magnet_pocket_x = magnet_x + 0.6;
magnet_pocket_y = magnet_y + 0.6;
magnet_pocket_z = magnet_z + 0.2;
// Pocket is open toward the reed (downward) and blind at 43.0, leaving 2.0 mm of
// boss plus the 1.2 mm lid above it. The MEASURED 20 x 5 x 2 magnet pushed flush with the boss face has its
// active face at 40.8, i.e. 1.2 mm above the 39.6 reed glass top. Retain it with
// or a solvent-welded ABS cover foil; there is no printed floor, because a floor
// would add exactly the magnet-to-reed distance that decides pull-in.
magnet_face_z = base_h - magnet_boss_h;             // 40.8
reed_glass_top_z = reed_slot_z0 + reed_d;           // 39.6
reed_magnet_gap = magnet_face_z - reed_glass_top_z; // 1.2, UNVERIFIED pull-in

// 6. LDR module tray above the rear of the phone, inboard of the lip.
// The bench part is the 4-pin GL5528 comparator module (AO/DO/GND/VCC), so the
// mount carries a PCB, not a bare 5 mm photoresistor. Both plan dimensions are
// ASSUMED from the common LM393 LDR board and are UNVERIFIED: measure the real
// module and edit ldr_mod_x / ldr_mod_y before printing ldr_tray_print. The tray
// is a separate part, so that measurement does not force a base reprint.
ldr_mod_x = 31.0;             // MEASURED module length, along Y (user 13 Dec)
ldr_mod_y = 14.0;             // MEASURED module width, along X
ldr_mod_pcb_t = 1.6;          // ASSUMED
ldr_mod_top_h = 5.0;          // ASSUMED trimmer height above the PCB
ldr_tray_rib_t = 1.2;
ldr_tray_floor_t = 1.2;
ldr_tray_w = ldr_mod_y + 0.6 + 2 * ldr_tray_rib_t;   // 17.0
ldr_tray_d = 34.0;
ldr_tray_x0 = 119.0;
ldr_tray_y0 = box_y - wall_t - ldr_tray_d;           // 50.8, flange on rear wall
ldr_tray_z0 = 36.0;           // 0.8 above evidence top 35.2
ldr_tray_rib_h = 5.0;
ldr_flange_top = 41.0;        // below the 41.4 lip underside
ldr_module_z = ldr_tray_z0 + ldr_tray_floor_t;       // 37.2 board underside
ldr_module_top = ldr_module_z + ldr_mod_pcb_t + ldr_mod_top_h;  // 43.8 < 45

// 7. LEDs, electronics cradles and service inlet
led_x = [45, 121];
led_z = 12;
led_hole_d = 5.1;             // user input; actual LED body/flange remain UNVERIFIED
led_recess_d = 6.0;           // user input; actual LED flange remains UNVERIFIED
led_recess_h = 1.2;

// PCB cradle geometry. OPEN FRAME, NO FLOOR: BREADBOARD.md:21 records factory
// headers on both sides of the ESP32, and SD/RTC/MPU breakouts also have 2.54 mm
// headers. A 2.54 mm header soldered with its plastic body on the PCB top leaves
// 3.0 - 1.6 = 1.4 mm of pin tail below the board, so a board laid on a printed
// floor would sit on (and short against) its own pins. Each cradle is therefore
// a perimeter wall with a 1.0 mm inward ledge; the board rests only on its outer
// 0.65 mm, which is inside the >=1.27 mm header-row inset, and the tails hang in
// the open centre. ledge_z - floor_t = 2.4 mm clears a 1.4 mm tail with 1.0 mm
// to spare. PIN TAIL LENGTH IS UNVERIFIED: measure before printing.
cradle_rail_t = 1.2;          // 2 x 0.6 mm extrusion
cradle_clear = 0.35;          // per-side board clearance
cradle_ledge_z = 3.6;         // board UNDERSIDE height above z=0
cradle_ledge_t = 0.6;         // ledge 3.0-3.6
cradle_ledge_w = 1.0;         // 0.65 mm underlap after 0.35 board clearance
cradle_lip_top = 4.2;         // 0.6 mm of lateral location above the ledge
cradle_pin_clear = cradle_ledge_z - floor_t;   // 2.4 mm for header tails

// ESP32-S3-DevKitC-1 PCB outline from the Espressif v1.1 DXF dimension callouts:
// 62.74 mm long x 25.40 mm wide. The fitted board is a CH343 USB-C clone, so the
// connector position/height and PCB thickness remain UNVERIFIED until measured.
esp_len = 62.74;
esp_w = 25.40;
esp_cradle_x = box_x / 2 - (esp_w + 2 * cradle_clear + 2 * cradle_rail_t) / 2;
esp_cradle_y = 19.06;         // Formula: (box_y - wall_t + 0.10)
                              //              - (esp_len + 2*cradle_clear
                              //                 + 2*cradle_rail_t)
                              //              = 19.06 mm.
                              // The 0.10 mm wall overlap is the same DESIGN-union
                              // allowance used by the switch towers; it prevents a
                              // zero-volume seam. Printed-fit uncertainty remains
                              // UNVERIFIED and requires the interface coupon.

// GY-521-class MPU6050 envelope. ASSUMED; measure the actual board before print.
mpu_x = 22;
mpu_y = 17;

sd_x = 42;                    // ASSUMED clone envelopes
sd_y = 24;
rtc_x = 38;
rtc_y = 22;

// Single rear USB-C service inlet. Width 11 mm clears an 8.25 mm USB-C plug shell
// with 1.375 mm per side; the 12 mm rail window only removes the printed cradle.
usb_slot_w = 11;
usb_slot_h = 5;
usb_pcb_t = 1.6;
usb_receptacle_h = 3.26;
usb_center_z = cradle_ledge_z + usb_pcb_t + usb_receptacle_h / 2;  // 6.83
usb_slot_z = usb_center_z - usb_slot_h / 2;   // 4.33-9.33
// No cradle rail window is needed: the ESP32 frame has an open rear end, so the
// only rear-wall feature is the inlet itself. Its 11 mm span is bridged during
// printing; a <=0.5 mm bridge sag is harmless against 1.375 mm side clearance.
usb_plug_shell_w = 8.25;      // USB-C plug shell, ASSUMED cable, measure

// 8. 2D helpers
module rrect(x, y, r) {
  assert(r >= 0 && r < min(x, y) / 2 + 1e-6);
  offset(r = r) square([x - 2 * r, y - 2 * r], center = true);
}

// 9. Base structures
module base_shell() {
  difference() {
    translate([box_x / 2, box_y / 2, 0])
      linear_extrude(height = base_h) rrect(box_x, box_y, corner_r);
    translate([box_x / 2, box_y / 2, floor_t])
      linear_extrude(height = base_h - floor_t + 1)
        rrect(inner_x, inner_y, inner_r);
  }
}

module switch_tower(x0, y0) {
  translate([x0, y0, floor_t - 0.1]) difference() {
    cube([tower_x, tower_y, tower_plate_z - floor_t + 0.1]);
    translate([tower_wall, tower_wall, 0.1])
      cube([tower_x - 2 * tower_wall, tower_y - 2 * tower_wall,
            tower_plate_z - floor_t]);
  }
  // Plate overlaps the walls by 0.1 mm; its top remains tower_plate_top_z.
  translate([x0, y0, tower_plate_z - 0.1]) difference() {
    cube([tower_x, tower_y, tower_plate_t + 0.1]);
    // 9.5 mm hole pitch, centred on the MEASURED 21 x 6 mm body. Short oval
    // slots allow +/-0.5 mm adjustment without eating the terminal windows.
    for (sx = [tower_x / 2 - 4.75, tower_x / 2 + 4.75])
      translate([sx, tower_y / 2, -0.1]) hull() {
        translate([-0.5, 0, 0]) cylinder(d = 2.2, h = tower_plate_t + 0.3);
        translate([0.5, 0, 0]) cylinder(d = 2.2, h = tower_plate_t + 0.3);
      }
    // Terminal windows at BOTH ends of the body. The measured 3 mm pins pass
    // into the tower cavity; providing both ends avoids assuming which way the
    // switch is oriented. Verify the real terminal row before inserting screws.
    for (wx = [1.0, 18.6])
      translate([wx, 2.5, -0.1]) cube([4.4, 4.0, tower_plate_t + 0.3]);
  }
  // No screw pillars: the measured terminals need the space below the plate.
  // The 1.8 mm plate is solid ABS for M2 self-tapping screws, and its first
  // layer bridges only the 6.6 mm interior in Y, so no support is required.
}

module switch_towers() {
  for (p = tower_positions) switch_tower(p[0], p[1]);
}

module reed_channel_shelf(x0, y0, cx) {
  // Open-top channel; the two ends are open so the reed leads can leave
  // straight instead of bending at the glass seal.
  translate([x0, y0, reed_shelf_z0])
    difference() {
      cube([reed_shelf_w, reed_shelf_d, reed_shelf_t]);
      translate([cx - x0 - reed_slot_x / 2, -0.1,
                 reed_slot_z0 - reed_shelf_z0])
        cube([reed_slot_x, reed_shelf_d + 0.2, reed_shelf_t + 0.2]);
    }
}

module reed_bracket() {
  reed_channel_shelf(reed_shelf_x0, reed_shelf_y0, reed_center_x);
}

module pcb_cradle(x, y, length, width, open_rear = false) {
  // Perimeter frame, open bottom. The board drops in from above and lands on
  // the 1.0 mm ledge; the 0.6 mm wall above the ledge locates it laterally.
  // open_rear leaves the USB-C end of the ESP32 frame clear of the receptacle.
  rail_t = cradle_rail_t;
  floor_x = length + 2 * cradle_clear + 2 * rail_t;
  floor_y = width + 2 * cradle_clear + 2 * rail_t;
  wall_h = cradle_lip_top - floor_t + 0.1;
  ledge_z = cradle_ledge_z - cradle_ledge_t - floor_t + 0.1;
  translate([x, y, floor_t - 0.1]) {
    // Long side walls, full length, each with its ledge.
    // Ledges overlap their walls by 0.1 mm: a ledge that only touches its wall
    // on a shared face produces degenerate triangles in the exported mesh.
    for (rx = [0, floor_x - rail_t]) {
      translate([rx, 0, 0]) cube([rail_t, floor_y, wall_h]);
      translate([rx == 0 ? rail_t - 0.1 : -cradle_ledge_w, 0, ledge_z])
        cube([cradle_ledge_w + 0.1, floor_y, cradle_ledge_t]);
    }
    // Front end wall + ledge: axial stop against USB insertion force.
    translate([0, 0, 0]) cube([floor_x, rail_t, wall_h]);
    translate([0, rail_t - 0.1, ledge_z]) cube([floor_x, cradle_ledge_w + 0.1, cradle_ledge_t]);
    if (!open_rear) {
      translate([0, floor_y - rail_t, 0]) cube([floor_x, rail_t, wall_h]);
      translate([0, floor_y - rail_t - cradle_ledge_w, ledge_z])
        cube([floor_x, cradle_ledge_w + 0.1, cradle_ledge_t]);
    }
    // open_rear needs no extra corners: the side walls already run full length
    // and locate the board, while the receptacle stays unobstructed.
  }
}

module pcb_cradles() {
  pcb_cradle(esp_cradle_x, esp_cradle_y, esp_w, esp_len, open_rear = true);
  pcb_cradle(5, 20, sd_x, sd_y);
  pcb_cradle(116, 20, rtc_x, rtc_y);
  pcb_cradle(116, 50, mpu_x, mpu_y);
}

module clip_rib(rear = false, x = clip_x) {
  // Flat 1.0 mm catch face at the bottom and a solid ramp above it.  The ramp
  // reduces the projection from 1.0 mm to 0.75 mm while keeping the section at
  // or above rib_min_section (0.80 mm).  The previous 0.10 mm hull end slabs
  // formed a fragile sliver at the apex.
  //
  // The hook ledge still has to flex outward by the top projection to pass the
  // rib while closing.  Both hull sections overlap the wall by 0.05 mm so the
  // union has volume instead of a zero-volume contact.  Calculated geometry is
  // not a strength proof: ABS print orientation, layer bonding and repeated
  // latch cycles remain coupon tests.
  if (!rear) {
    hull() {
      translate([x, -rib_projection, rib_bottom_z])
        cube([clip_w, rib_projection + rib_wall_overlap, rib_min_section]);
      translate([x, -rib_top_projection, rib_top_z - rib_min_section])
        cube([clip_w, rib_top_projection + rib_wall_overlap, rib_min_section]);
    }
  } else {
    hull() {
      translate([x, box_y - rib_wall_overlap, rib_bottom_z])
        cube([clip_w, rib_projection + rib_wall_overlap, rib_min_section]);
      translate([x, box_y - rib_wall_overlap, rib_top_z - rib_min_section])
        cube([clip_w, rib_top_projection + rib_wall_overlap, rib_min_section]);
    }
  }
}

module base() {
  difference() {
    union() {
      base_shell();
      switch_towers();
      pcb_cradles();
      clip_rib(false);
      clip_rib(true);
    }
    // The reed and LDR brackets are SEPARATE parts. Both sit above the phone,
    // whose 155 x 75 mm envelope leaves only a 4.3 mm gap at each wall, so any
    // integral bracket would be a horizontal overhang starting at z=36 and would
    // need support material inside the sealed chamber. Separate brackets print
    // flat on the bed and are acetone solvent-welded to the ABS wall, which is a
    // chemical weld rather than an adhesive layer. The base now has no floating
    // geometry and needs no support.
    // Two front LED holes and outer flange recesses.
    for (x = led_x) {
      translate([x, -0.1, led_z]) rotate([-90, 0, 0])
        cylinder(d = led_hole_d, h = wall_t + 0.2);
      translate([x, -0.1, led_z]) rotate([-90, 0, 0])
        cylinder(d = led_recess_d, h = led_recess_h);
    }
    // Single rear USB-C service inlet. This is the only added power opening.
    translate([box_x / 2 - usb_slot_w / 2, box_y - wall_t - 0.1, usb_slot_z])
      cube([usb_slot_w, wall_t + 0.2, usb_slot_h]);
  }
}

// 9b. Separate sensor brackets (print flat, then solvent-weld to the wall).
module reed_bracket_print() {
  // Channel floor on the bed, channel open upward: no support, no roof over the
  // glass. The right face (x = reed_shelf_x0 + reed_shelf_w) is the weld face.
  translate([-reed_shelf_x0, -reed_shelf_y0, -reed_shelf_z0])
    reed_channel_shelf(reed_shelf_x0, reed_shelf_y0, reed_center_x);
}

module ldr_tray_print() {
  // Tray floor on the bed, side ribs and rear weld flange upward.
  translate([-ldr_tray_x0, -ldr_tray_y0, -ldr_tray_z0]) ldr_tray();
}

module ldr_tray() {
  // Cradle for the 4-pin GL5528 comparator module that is actually on the bench
  // (BREADBOARD.md section 11), NOT for a bare LDR. The module's comparator and
  // trimmer are unused (DO open) but its onboard divider supplies AO, so the
  // whole board is carried on this tray with its sensor face upward.
  // ENVELOPE IS ASSUMED, NOT MEASURED: ldr_mod_x/ldr_mod_y below must be
  // replaced with the real board before this bracket is printed.
  translate([ldr_tray_x0, ldr_tray_y0, ldr_tray_z0]) {
    cube([ldr_tray_w, ldr_tray_d, ldr_tray_floor_t]);
    for (rx = [0, ldr_tray_w - ldr_tray_rib_t])
      translate([rx, 0, 0]) cube([ldr_tray_rib_t, ldr_tray_d, ldr_tray_rib_h]);
    // Rear flange, welded to the rear wall. It stops at 41.0, below the 41.4
    // lid-lip underside, so closing the lid cannot strike it.
    translate([0, ldr_tray_d - ldr_tray_rib_t, 0])
      cube([ldr_tray_w, ldr_tray_rib_t, ldr_flange_top - ldr_tray_z0]);
  }
}

// 10. Lid, backer and bezel
module lid_shell() {
  translate([box_x / 2, box_y / 2, base_h])
    linear_extrude(height = lid_t) rrect(box_x, box_y, corner_r);
}

module lid_lip() {
  lip_outer_x = inner_x - 2 * lip_clear;
  lip_outer_y = inner_y - 2 * lip_clear;
  lip_outer_r = inner_r - lip_clear;
  translate([box_x / 2, box_y / 2, base_h - lip_h])
    difference() {
      // Extend 0.1 mm above z=45 so the lip has positive volume overlap with
      // the lid shell. Ending exactly at z=45 left the exported lid as 3
      // disconnected shells with duplicate coincident faces.
      linear_extrude(height = lip_h + 0.1)
        rrect(lip_outer_x, lip_outer_y, lip_outer_r);
      translate([0, 0, -0.1]) linear_extrude(height = lip_h + 0.2)
        rrect(lip_outer_x - 2 * lip_t, lip_outer_y - 2 * lip_t,
              max(0.01, lip_outer_r - lip_t));
    }
}

module ribbon_tunnel() {
  // C-shaped support under the keypad front edge. The rear top is recessed by
  // the backer thickness so the backer sits on it; only the front ribbon path
  // is open. The front side stubs attach the support to the lid.
  translate([box_x / 2 - 15, 3.5, base_h - ribbon_tunnel_h])
    difference() {
      cube([30, 14, ribbon_tunnel_h]);
      translate([0, 3.0, ribbon_tunnel_h - backer_t - 0.1]) cube([30, 11, backer_t + 0.2]);
      translate([2, 0, -0.1]) cube([26, 6, ribbon_tunnel_h + 0.2]);
    }
}

module magnet_boss_at(cx, cy, top_z) {
  translate([cx, cy, top_z - magnet_boss_h])
    difference() {
      // Extend 0.1 mm above the lid underside so the boss is volume-welded to the
      // lid shell; exact z=45 contact made a separate mesh component.
      linear_extrude(height = magnet_boss_h + 0.1)
        rrect(magnet_boss_x, magnet_boss_y, 1.0);
      translate([-magnet_pocket_x / 2, -magnet_pocket_y / 2, -0.001])
        cube([magnet_pocket_x, magnet_pocket_y, magnet_pocket_z + 0.001]);
    }
}

module magnet_boss() {
  magnet_boss_at(reed_center_x, reed_center_y, base_h);
}

module lid_clip(rear = false, x = clip_x) {
  // Root is fused by volume overlap into the lid top plate and shell, and a
  // full-width buttress (printed as a vertical wall on the flange) spreads the
  // peel load. The longer 2.4 mm beam flexes over the 1.0 mm rib; the 0.72 mm
  // ledge catches 0.8 mm under its flat underside. This is still a catch, not
  // a snap: prying the clip outward releases the lid.
  inner_from_wall = -clip_outer_y - clip_t;  // 1.3 mm from outer wall face
  body_inner_y = rear ? box_y + inner_from_wall : -inner_from_wall;
  body_y = rear ? body_inner_y : body_inner_y - clip_t;
  ledge_y = rear ? body_inner_y - hook_ledge_depth : body_inner_y;
  top_y = rear ? box_y - clip_flange_overlap_y : clip_outer_y;
  top_len = -clip_outer_y + clip_flange_overlap_y;
  gusset_y = rear ? body_inner_y - clip_gusset_d : body_inner_y;
  translate([x, body_y, hook_body_bottom_z])
    cube([clip_w, clip_t, base_h + clip_root_overlap_z - hook_body_bottom_z]);
  translate([x, ledge_y, hook_top_z - hook_ledge_t])
    cube([clip_w, hook_ledge_depth, hook_ledge_t]);
  translate([x, gusset_y, base_h - clip_gusset_h])
    cube([clip_w, clip_gusset_d, clip_gusset_h + clip_root_overlap_z]);
  translate([x, top_y, base_h])
    cube([clip_w, top_len, lid_t]);
}

module lid() {
  difference() {
    union() {
      lid_shell();
      lid_lip();
      ribbon_tunnel();
      magnet_boss();
      lid_clip(false);
      lid_clip(true);
    }
    // Through keypad opening; separate backer and bezel complete the recess.
    translate([box_x / 2, box_y / 2, base_h - 0.1])
      linear_extrude(height = lid_t + 0.2)
        rrect(keypad_w, keypad_d, keypad_recess_r);
    // Front-edge ribbon slot.
    translate([box_x / 2 - ribbon_slot_w / 2,
               box_y / 2 - keypad_d / 2 - ribbon_slot_d / 2, base_h - 0.1])
      cube([ribbon_slot_w, ribbon_slot_d, lid_t + 0.2]);
  }
}

module lid_print() {
  translate([0, box_y, base_h + lid_t]) rotate([180, 0, 0]) lid();
}

module keypad_backer() {
  difference() {
    translate([box_x / 2 - keypad_w / 2 - backer_overlap,
               box_y / 2 - keypad_d / 2 - backer_overlap, base_h - backer_t])
      cube([keypad_w + 2 * backer_overlap, keypad_d + 2 * backer_overlap, backer_t]);
    // Ribbon slot only; the rest of the backer is supported by the solid rear
    // section of the lid tunnel. A 30 x 9 mm cavity would leave the key field
    // unsupported under a finger load.
    translate([box_x / 2 - 11,
               box_y / 2 - keypad_d / 2 - backer_overlap - 0.1,
               base_h - backer_t - 0.1])
      cube([22, backer_notch_d, backer_t + 0.2]);
  }
}

module keypad_bezel() {
  difference() {
    translate([box_x / 2, box_y / 2, base_h + lid_t])
      linear_extrude(height = bezel_t)
        difference() {
          rrect(keypad_w + 2 * backer_overlap, keypad_d + 2 * backer_overlap, 2.5);
          rrect(keypad_w, keypad_d, keypad_recess_r);
        }
    // Ribbon relief through the front edge of the bezel.
    translate([box_x / 2 - ribbon_slot_w / 2,
               box_y / 2 - keypad_d / 2 - backer_overlap - 0.1,
               base_h + lid_t - 0.1])
      cube([ribbon_slot_w, 3.1, bezel_t + 0.2]);
  }
}

// 9. Evidence platform. The levers press four full-thickness corner pads; the
// rest is a 0.6 mm top skin with ribs underneath, printed phone-face-down so
// there is no bridge over the central window. The front notch is widened to
// 24 mm because the keypad ribbon (21 mm) passes through it.
platform_rim = 12;
platform_pad_x = 32;
platform_pad_y = 28;
platform_skin_t = 0.6;
platform_rib_w = 6;
platform_notch_w = 24;
platform_notch_d = 10.2;

module platform() {
  difference() {
    union() {
      // Continuous phone-side skin.
      translate([box_x / 2, box_y / 2, platform_z + platform_t - platform_skin_t])
        linear_extrude(height = platform_skin_t) rrect(platform_x, platform_y, 3);
      // Perimeter rim: full thickness over the levers.
      translate([box_x / 2, box_y / 2, platform_z])
        linear_extrude(height = platform_t)
          difference() {
            rrect(platform_x, platform_y, 3);
            rrect(platform_x - 2 * platform_rim, platform_y - 2 * platform_rim, 1.0);
          }
      // Four full-thickness corner pads over the switch towers. They tolerate
      // any inward lever direction up to 32 x 28 mm from each corner.
      for (px = [box_x / 2 - platform_x / 2,
                 box_x / 2 + platform_x / 2 - platform_pad_x])
        for (py = [box_y / 2 - platform_y / 2,
                   box_y / 2 + platform_y / 2 - platform_pad_y])
          translate([px, py, platform_z])
            cube([platform_pad_x, platform_pad_y, platform_t]);
      // Ribs under the skin, between the pads.
      for (rx = [45, 83, 121])
        translate([rx - platform_rib_w / 2, 15, platform_z])
          cube([platform_rib_w, 56, platform_t - platform_skin_t + 0.1]);
    }
    // Front finger/ribbon notch.
    translate([box_x / 2 - platform_notch_w / 2, 2.9, platform_z - 0.1])
      cube([platform_notch_w, platform_notch_d, platform_t + 0.2]);
  }
}

module platform_print() {
  // Phone-side skin on the bed; rim, corner pads and ribs point upward. In the
  // assembly orientation the 0.6 mm skin would be a 96 x 24 mm unsupported
  // bridge, so this rotated part is the one that must be sliced.
  translate([0, box_y, platform_top_z]) rotate([180, 0, 0]) platform();
}

// 11b. Simple loose electronics/wiring platform. DESIGN ONLY: this is not an
// exact-fit cradle and is not part of the printed base. It is a separate insert
// for bench wiring or a low-density layout. All dimensions are DESIGN choices;
// printed fit, module retention and wire bend radius remain UNVERIFIED.
deck_x = 110;                 // DESIGN: clears the corner switch towers
deck_y = 60;                  // DESIGN: clears the corner switch towers
deck_t = floor_t;             // 1.2 mm plate, two 0.6 mm extrusions
deck_leg_h = 3 * wall_t;      // 3.6 mm; three 1.2 mm layers
deck_post = 5 * wall_t;       // 6.0 mm square post, five 1.2 mm extrusions
deck_cut_x = 40;              // DESIGN: central wiring/header pass-through
deck_cut_y = 30;              // DESIGN: central wiring/header pass-through
deck_x0 = (box_x - deck_x) / 2;
deck_y0 = (box_y - deck_y) / 2;
deck_top_z = floor_t + deck_leg_h + deck_t; // 6.0 mm in the box
deck_wire_headroom = platform_z - deck_top_z; // 12.0 mm above the deck top

assert(deck_x0 > tower_inset + tower_x, "deck must clear the switch towers");
assert(deck_y0 > tower_inset + tower_y, "deck must clear the switch towers");
assert(deck_x0 + deck_x < box_x - tower_inset - tower_x,
       "deck must clear the switch towers");
assert(deck_y0 + deck_y < box_y - tower_inset - tower_y,
       "deck must clear the switch towers");
assert(deck_top_z < platform_z, "deck must stay below the evidence platform");

module electronics_platform() {
  // rrect() is centred, so translate to the box centre, not to deck_x0/y0.
  translate([box_x / 2, box_y / 2, floor_t + deck_leg_h]) {
    difference() {
      linear_extrude(height = deck_t) rrect(deck_x, deck_y, 2);
      translate([-deck_cut_x / 2, -deck_cut_y / 2, -0.1])
        cube([deck_cut_x, deck_cut_y, deck_t + 0.2]);
    }
    for (sx = [-deck_x / 2, deck_x / 2 - deck_post],
         sy = [-deck_y / 2, deck_y / 2 - deck_post])
      translate([sx, sy, -deck_leg_h])
        cube([deck_post, deck_post, deck_leg_h]);
  }
}

module electronics_platform_print() {
  // Plate on the bed, posts upward. Rotate into place after printing.
  translate([0, deck_y, floor_t + deck_leg_h + deck_t])
    rotate([180, 0, 0]) electronics_platform();
}

// 12. Interface coupon: full-height side clip, lip, reed/magnet and switch plate
coupon_x = 50;
coupon_y = 40;
coupon_base_h = 45;
coupon_wall = 1.2;
coupon_floor = 1.2;
coupon_clear = 0.30;
coupon_lip_t = 1.2;
coupon_clip_x = 19;
coupon_reed_x = 38;
coupon_reed_y = 24;           // 20 mm magnet boss ends at y=36, clear of wall

module coupon_base() {
  difference() {
    union() {
      difference() {
        cube([coupon_x, coupon_y, coupon_base_h]);
        translate([coupon_wall, coupon_wall, coupon_floor])
          cube([coupon_x - 2 * coupon_wall, coupon_y - 2 * coupon_wall,
                coupon_base_h - coupon_floor + 1]);
      }
      switch_tower(1.1, 1.1);
      clip_rib(false, coupon_clip_x);
    }
    // The reed channel is tested by reed_bracket_print, not by an integral
    // coupon shelf, because the box bracket is a separate welded part.
    // USB-C gauge at the same height as the box inlet, for the actual cable.
    translate([coupon_x / 2 - usb_slot_w / 2, coupon_y - coupon_wall - 0.1,
               usb_slot_z])
      cube([usb_slot_w, coupon_wall + 0.2, usb_slot_h]);
  }
}

module coupon_lid() {
  difference() {
    union() {
      translate([coupon_x / 2, coupon_y / 2, coupon_base_h])
        linear_extrude(height = lid_t) rrect(coupon_x, coupon_y, 2);
      translate([coupon_x / 2, coupon_y / 2, coupon_base_h - lip_h])
        difference() {
          // Extend 0.1 mm into the lid plate so the coupon lip is one solid,
          // matching the box lid overlap.
          linear_extrude(height = lip_h + 0.1)
            rrect(coupon_x - 2 * coupon_wall - 2 * coupon_clear,
                  coupon_y - 2 * coupon_wall - 2 * coupon_clear, 0.7);
          translate([0, 0, -0.1]) linear_extrude(height = lip_h + 0.2)
            rrect(coupon_x - 2 * coupon_wall - 2 * coupon_clear - 2 * coupon_lip_t,
                  coupon_y - 2 * coupon_wall - 2 * coupon_clear - 2 * coupon_lip_t, 0.05);
        }
      magnet_boss_at(coupon_reed_x, coupon_reed_y, coupon_base_h);
      // Full-length front clip, identical section to the box clip.
      lid_clip(false, coupon_clip_x);
    }
    translate([coupon_x / 2 - ribbon_slot_w / 2, 8, coupon_base_h - 0.1])
      cube([ribbon_slot_w, ribbon_slot_d, lid_t + 0.2]);
  }
}

module coupon_lid_print() {
  translate([0, coupon_y, coupon_base_h + lid_t]) rotate([180, 0, 0]) coupon_lid();
}

module collision_coupon() { intersection() { coupon_base(); coupon_lid(); } }

// 13. Diagnostic evidence envelope and collisions
module evidence_block() {
  translate([(box_x - evidence_x) / 2, (box_y - evidence_y) / 2, platform_top_z])
    cube([evidence_x, evidence_y, evidence_z]);
}

module collision_lid_base() { intersection() { base(); lid(); } }
module collision_platform_base() { intersection() { base(); platform(); } }
module collision_platform_lid() { intersection() { lid(); platform(); } }
module collision_backer_tunnel() { intersection() { keypad_backer(); ribbon_tunnel(); } }
module collision_evidence_base() { intersection() { evidence_block(); base(); } }
module collision_evidence_lid() { intersection() { evidence_block(); lid(); } }
module collision_evidence_platform() { intersection() { evidence_block(); platform(); } }

module collision_reed_lid() { intersection() { reed_bracket(); lid(); } }
module collision_reed_evidence() { intersection() { reed_bracket(); evidence_block(); } }
module collision_ldr_lid() { intersection() { ldr_tray(); lid(); } }
module collision_ldr_evidence() { intersection() { ldr_tray(); evidence_block(); } }

module assembly() {
  base();
  lid();
  keypad_backer();
  keypad_bezel();
  platform();
  reed_bracket();
  ldr_tray();
}

module exploded() {
  base();
  translate([0, 0, 25]) platform();
  translate([0, 0, 45]) keypad_backer();
  translate([0, 0, 65]) lid();
  translate([0, 0, 75]) keypad_bezel();
  reed_bracket();
  ldr_tray();
}

if (part == "base") base();
else if (part == "lid") lid();
else if (part == "lid_print") lid_print();
else if (part == "keypad_backer") keypad_backer();
else if (part == "keypad_bezel") keypad_bezel();
else if (part == "platform") platform();
else if (part == "platform_print") platform_print();
else if (part == "electronics_platform") electronics_platform();
else if (part == "electronics_platform_print") electronics_platform_print();
else if (part == "reed_bracket") reed_bracket();
else if (part == "reed_bracket_print") reed_bracket_print();
else if (part == "ldr_tray") ldr_tray();
else if (part == "ldr_tray_print") ldr_tray_print();
else if (part == "collision_reed_lid") collision_reed_lid();
else if (part == "collision_reed_evidence") collision_reed_evidence();
else if (part == "collision_ldr_lid") collision_ldr_lid();
else if (part == "collision_ldr_evidence") collision_ldr_evidence();
else if (part == "evidence_block") evidence_block();
else if (part == "coupon_base") coupon_base();
else if (part == "coupon_lid") coupon_lid();
else if (part == "coupon_lid_print") coupon_lid_print();
else if (part == "collision_coupon") collision_coupon();
else if (part == "collision_lid_base") collision_lid_base();
else if (part == "collision_platform_base") collision_platform_base();
else if (part == "collision_platform_lid") collision_platform_lid();
else if (part == "collision_backer_tunnel") collision_backer_tunnel();
else if (part == "collision_evidence_base") collision_evidence_base();
else if (part == "collision_evidence_lid") collision_evidence_lid();
else if (part == "collision_evidence_platform") collision_evidence_platform();
else if (part == "exploded") exploded();
else assembly();
