# Breadboard construction — 26MSDFR022

`FOLLOW_THIS_WIRING.md` is the authoritative jumper list and `breadboard_netlist.csv` is the
machine-checked netlist (67 rows, validated by `breadboard_checks.py` against the firmware's own
pin constants). This file covers **placement, identification and inspection** — the things a
netlist cannot express.

> This revision has **no ADXL345, no EOLR resistor network, no internal power bank and no
> parallel evidence-switch pair**. The breadboard is a bench tool only: in the box the modules
> sit on the printed floor on Dupont leads (see `EVIDENCE_BOX.md` §"Bay layout").

## 1. Boards and rails

- Two breadboards, A and B, joined by **two** jumpers only: 3.3 V to 3.3 V and GND to GND.
- The ESP32-S3 straddles Breadboard A's centre groove because **it has factory headers on both
  sides**. Nothing else may share its terminal rows.
- Breadboard A: ESP32-S3, microSD, I²C modules, keypad and LED resistors.
- Breadboard B: reed lead, four independent evidence-corner switch leads and the LDR module. Keeping the contact
  wiring away from the SPI/keypad rows makes a misplaced jumper visible instead of fatal.
- **Only 3.3 V and GND appear on the rails.** 5 V goes point-to-point from the single external
  module to the ESP32 `5V` pin, the SD VCC (5 V modules only) and the 470 µF capacitor.
- The board's own `5V` pin measured **59 mV** on USB power. It is not a supply output; leave it
  unloaded. The netlist records it as a documented no-connect.

## 2. Placement rules

1. Leave at least one empty terminal row between modules. Component bodies may overhang the
   breadboard; only the labelled header pins need insertion.
2. Follow **silkscreen pin names**, never wire colours or a guessed header order. Clone pin order
   varies and a photograph of a different unit proves nothing about this one.
3. Keep the 470 µF electrolytic near the 5 V entry and the three 100 nF ceramics at the MPU6050,
   DS3231 and SD supply pins. Long leads are positive on the electrolytic.
4. Route each evidence corner independently: C to its GPIO (42, 41, 40, 39) and NO to GND. A
   pressed corner reads LOW. Do not daisy-chain the switches; partial support must remain visible.
5. The evidence phone is not part of this circuit at all. No USB data and no charging lead.

## 3. Module-by-module notes

### DS3231 (`0x68`)
`VCC` 3.3 V, `GND`, `SDA` GPIO8, `SCL` GPIO9. Leave `SQW`, `32K` and `BAT` open. Do not fit a
CR2032 until the ZS-042 trickle-charge resistor/diode has been inspected — many clones charge the
cell whenever VCC is present, which is unsafe for a non-rechargeable cell.

### MPU6050 (`0x69`)
`VCC` 3.3 V, `GND`, `SDA` GPIO8, `SCL` GPIO9, **`AD0` to 3.3 V**. `INT`, `XCL`, `XDA` open.
Both this chip and the DS3231 default to `0x68`; the `AD0` jumper is the only thing that makes the
bus unambiguous, and the firmware refuses to fall back to `0x68`. Expected scan: `0x68` and `0x69`
and nothing else. The accelerometer is polled at 20 Hz, so no interrupt wire is needed.

### microSD
`CS` 10, `MOSI` 11, `SCK` 12, `MISO` 13, `GND`. **VCC depends on the module**: a Catalex
HW-125-class board with regulator and level shifting takes 5 V; a bare breakout must take 3.3 V.
Applying 5 V to a bare board destroys the card interface. FAT32, only device on this bus.

### Lid reed (GPIO5)
One lead to GPIO5, the other to GND. No resistors: the firmware uses the internal pull-up and
reads LOW when the magnet holds the reed closed. Polarity does not matter. In the enclosure the
reed lies in the **open-top** channel of `reed_holder_print` (solvent-welded to the right inner
wall, channel centre x = 158 mm), with the magnet epoxied in the lid boss above it. Its leads
leave straight through the channel ends and turn down at x = 162 mm through the matching notch in
both platforms; bending a lead at the glass seal is the usual way these parts are broken.

### Four evidence switches (GPIO42/41/40/39)
Wire each switch with C to its own GPIO and NO to GND; leave NC open. Each input has an internal
pull-up. Four independent inputs are required because partial support is ambiguous and must not be
mistaken for evidence removal. `1111` is the only accepted full mask; `0001–0111` is a partial fault.

### GL5528 LDR module (GPIO6)
`VCC` 3.3 V, `GND`, `AO` to GPIO6, `DO` open. The module already contains its divider, indicator
LED and comparator, so **no external divider** is added. The blue trimmer adjusts only the `DO`
comparator and does not calibrate `AO`. Calibration is by measurement with the module in its final
position under the evidence-platform tongue: `LDR DARK` with the lid closed, `LDR LIGHT` with the lid open in the intended room, then
`LDR APPLY` with the module mounted under the evidence-platform tongue. A span under 200 mV is
rejected. Light is a supporting indicator only — a box opened
in a dark room is still a lid/reed event, not a light event.

### Keypad
Rows R1–R4 → GPIO14/15/16/17, columns C1–C3 → GPIO2/18/21, C4 open. Identify an unmarked ribbon
with a continuity beeper: hold one probe on a candidate pin and press each key in turn. Twelve
keys are used; do not guess the order from the ribbon's appearance.

### LEDs
GPIO4 → 330 Ω → green anode, GPIO47 → 330 Ω → red anode, cathodes to GND. At 3.3 V with a ~2.0 V
drop that is **3.94 mA** each. GPIO4 measured 3.37 V HIGH during bare-board recovery, so the green
channel is known good before the LED is even fitted.

## 4. No-power checklist

1. 5 V–GND and 3.3 V–GND are not shorted.
2. MPU6050 `AD0` measures 3.3 V to GND, not floating.
3. Reed continuity through its two leads; each evidence switch shows continuity from its C to its
   NO only while that lever is pressed, and no connection to another switch's GPIO.
4. SD module type confirmed before its VCC is connected to anything.
5. All module grounds common with the ESP32.
6. No signal line tied to 5 V except the SD supply on a 5 V-rated module.

## 5. Powered bring-up

1. Bare board first: heartbeat, `SCAN` = `FOUND=0`, GPIO auto test. If this has not passed, stop
   and finish the recovery before adding modules.
2. Add I²C: `SCAN` shows `0x68`, `0x69`. Add SD: append and read back. Add keypad: all 12 keys.
3. Reed and each evidence corner separately, watching `PINS`/`STATUS` for each transition.
4. LDR calibration as above, then a full seal/handover/ACK cycle.
5. Power cut and reboot: the **persisted hold reason** must survive. A generic `LOG_FAULT` label
   where a specific cause was expected means the preferences write did not happen.
6. Carry the sealed box normally. `MOTION` records are expected and are **not** a tamper hold:
   at 20 Hz the 120 mg delta is a 0.059 m/s velocity change, which walking exceeds.

## 6. Transfer to the enclosure (v2)

The box has **no printed module cradles**: the electronics bay is a flat floor (z = 1.2 mm) with
**16.0 mm clear height** to the switch platform underside. Stick the modules down on thin foam tape
or plastic standoffs. The floor plan in `evidence_box.scad` (`floor_plan` view) is only a
suggestion:

| Module | Suggested floor footprint (x, y mm) | Notes |
|---|---|---|
| ESP32-S3 (25.4 × 62.74 mm PCB) | x 10.5..35.9, y 20.56..83.3 | rear-left; USB-C faces the rear wall slot (x 17.2..29.2, z 2.5..9.5) |
| microSD module | x 40..82, y 44..68 | front-centre, clear of the ribbon landing zone |
| DS3231 | x 100..138, y 14..36 | front-right |
| MPU6050 | x 104..126, y 46..63 | right-mid |

Keep-out: the switch pins hang to z = 15.4 mm (**14.2 mm above the floor**) inside the four cup
footprints (cup x 14..38 and 128..152, y 13.5..22.5 and 63.5..72.5). The ESP32 footprint overlaps
the rear-left cup: its top header + Dupont plugs must stay below 14.2 mm (12.5 mm assumed — measure
it). Leave the landing strips x 68..98 at the front and rear edges and x 160.5..164.8 on the right
clear for the ribbon and reed wires.

Lead routing:

- **Keypad ribbon**: exits the keypad sticker on the lid, passes through the lid's 30 × 4 mm slot
  (rear y 77..81 by default, front y 5..9 if `ribbon_side = "front"`), then through the matching
  30 × 7 mm notches in both platforms and the ledge, to the bay. Leave a service loop.
- **Switch harness**: each switch terminal at the cup ends drops through a 4.4 × 4.0 mm terminal
  window into the bay; keep ~150 mm of lead on each wire so the switch platform can be lifted out.
- **Reed leads**: run along the right wall and turn down at x = 162 mm through the
  x 158..163 (evidence plate) / x 161..164 (switch plate) notches, y 24..38.
- **LDR module**: glued under the evidence-platform tongue (x 52..66, y 4..35), looking through the
  10 × 4 mm slot at the front edge (x 54..64, y 3..7). Cable runs down the same side as the ribbon.
- **LEDs**: push in from inside through the lid bosses (Ø5.1 body, Ø6.0 flange recess); leads go
  through the ribbon slot region to the bay.
- **Lid**: closes with four M3 × 6 pan-head screws into 2.5 mm pilot holes in the corner bosses;
  the lip locates in the base with 0.3 mm clearance.
