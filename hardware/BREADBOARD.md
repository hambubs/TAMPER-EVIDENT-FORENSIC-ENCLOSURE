# Breadboard construction — 26MSDFR022

`FOLLOW_THIS_WIRING.md` is the authoritative jumper list and `breadboard_netlist.csv` is the
machine-checked netlist (64 rows, validated by `breadboard_checks.py` against the firmware's own
pin constants). This file covers **placement, identification and inspection** — the things a
netlist cannot express.

> This revision has **no ADXL345, no EOLR resistor network, no internal power bank and no
> parallel evidence-switch pair**. The old diagrams and their generators have been moved to
> `superseded_wiring/` so they cannot be mistaken for build instructions. They show the removed
> circuit; do not wire from them.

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
reed lies in an **open-top** channel with its leads leaving straight through the channel ends;
bending a lead at the glass seal is the usual way these parts are broken.

### Four evidence switches (GPIO42/41/40/39)
Wire each switch with C to its own GPIO and NO to GND; leave NC open. Each input has an internal
pull-up. Four independent inputs are required because partial support is ambiguous and must not be
mistaken for evidence removal. `1111` is the only accepted full mask; `0001–0111` is a partial fault.

### GL5528 LDR module (GPIO6)
`VCC` 3.3 V, `GND`, `AO` to GPIO6, `DO` open. The module already contains its divider, indicator
LED and comparator, so **no external divider** is added. The blue trimmer adjusts only the `DO`
comparator and does not calibrate `AO`. Calibration is by measurement with the module in its final
tray: `LDR DARK` with the lid closed, `LDR LIGHT` with the lid open in the intended room, then
`LDR APPLY`. A span under 200 mV is rejected. Light is a supporting indicator only — a box opened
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

## 6. Transfer to the enclosure

The printed cradles are **open frames with a 1.0 mm support ledge**, not solid trays, because the
header pin tails hang about 1.4 mm below these PCBs. Measure the real tails against the 2.4 mm
clearance before trusting the fit. The reed and LDR brackets are separate solvent-welded parts, so
their positions can be corrected without reprinting the base.
