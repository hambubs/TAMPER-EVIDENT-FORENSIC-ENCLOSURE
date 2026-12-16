# Evidence switch decision — series, parallel or individual inputs

## Why this matters

The four-corner switch arrangement is a binary sensor. If the evidence is too light, too small,
off-centre, or mechanically prevents every lever from actuating, the current **series chain**
cannot represent “evidence present.”

With C/NO contacts wired in series:

```text
GPIO7 → SW1 → SW2 → SW3 → SW4 → GND
```

define `k` as the number of switch levers pressed:

```text
k = 0,1,2,3  → chain OPEN
k = 4        → chain CLOSED
```

So the switch string is electrically an **AND**:

```text
chain_closed = SW1 AND SW2 AND SW3 AND SW4
```

Consequences:

- All four pressed = `CHAIN=CLOSED`
- Evidence removed = open
- Evidence too light/small = also open
- One stuck corner, weak spring or bent lever = also open

This is **fail-safe**, but it is only correct if the physical platform/evidence guarantees all four
levers are actuated. If it does not, a closed-lid custody device will generate a false tamper event.

## Do not fix this by guessing “any pressed”

A tolerant parallel arrangement has different failure behaviour. For C/NO contacts in parallel:

```text
GPIO7 → all C terminals
all NO terminals → GND
GPIO7 internal pull-up enabled
```

then:

```text
k >= 1 → CHAIN=CLOSED
k = 0 → CHAIN=OPEN
```

This is an **OR** condition:

```text
chain_closed = SW1 OR SW2 OR SW3 OR SW4
```

It tolerates a light or off-centre evidence that touches only one or two switches. But a stuck
closed contact, solder bridge, or debris can falsely indicate evidence present. For a custody
device, that is a fail-danger direction unless it is proven mechanically safe.

## Recommended approach

Use one of these two valid designs. Do not use the current series chain unless it is proven to
actuate all four corners with the real evidence.

### Option A — mechanically force all four switches

This keeps the safe series chain:

```text
SW1–SW4 wired in series with C/NO
```

Requirements:

- The evidence platform must press all four levers whenever evidence is present.
- Worst-case light evidence must still actuate all four.
- Each corner must release cleanly when the platform or evidence is removed.
- Include mechanical stops to prevent switch overtravel.
- Use return springs or compliant platform preload if evidence weight is insufficient.

This is the preferred design if “all corners supporting evidence” is a required custody property.

### Option B — read each switch separately

If actual evidence can actuate only some corners, the single series input cannot represent the real
state. Use individual inputs, then treat partial actuation as ambiguous rather than as “present.”

Suggested free pins from the Espressif ESP32-S3-DevKitC-1 v1.1 J3 header: GPIO42, GPIO41, GPIO40 and
GPIO39. These are I/O/T pins and are not used by the current final enclosure signal map.

Wiring:

```text
GPIO42 ── SW1.C
GPIO41 ── SW2.C
GPIO40 ── SW3.C
GPIO39 ── SW4.C

SW1.NO ── GND
SW2.NO ── GND
SW3.NO ── GND
SW4.NO ── GND

All NC terminals unconnected
Internal pull-up on all four inputs
```

Then the firmware can log the actual corner mask, not only all-or-nothing.

Recommended software logic:

| Pressed mask | Meaning | Action |
|---|---|---|
| `0000` | no corner actuated | evidence absent |
| `1111` | all corners actuated | evidence present |
| `0001`–`0111` | partial actuation | ambiguous; enter fault/hold, never mark evidence present |

Partial actuation must not be silently accepted. It means either a mechanical defect, wrong
evidence geometry, or tampering.

## Required bench test before accepting any evidence switch design

Power off. Wire only the chosen topology, without the ESP32.

1. With a meter, verify each switch: pressed = continuity, released = open.
2. Put the real evidence in its final orientation.
3. Measure between the ESP32 input end and GND.
4. Record which corners actuate.
5. Repeat with the lightest and smallest allowed evidence.
6. Repeat after shaking/lifting and reseating the evidence.

The design is acceptable only if one of these is true:

- Series chain remains closed for every allowed evidence sample.
- Individual mask always produces the same, documented mask for every allowed evidence sample.

If the mask changes between allowed evidence samples, the sensor cannot prove evidence presence
without ambiguity.

## Firmware consequence

Current integrated firmware logic on GPIO7 is:

```text
LOW  = chain closed = evidence present
HIGH = chain open   = evidence removed/hold
```

This remains correct only for Option A.

For Option B, the firmware must be changed from one `PIN_EVIDENCE` read to four individual corner
reads, and `EVIDENCE_PARTIAL_MASK` must become a distinct fault state.

## Decision implemented — 17 Dec 2026

**Option B is now the selected design.** The integrated firmware reads GPIO42/41/40/39
independently and logs `EVIDENCE_PARTIAL_MASK` for any 1–3-corner pattern. It does not accept partial
support as evidence present. `PINS` and `STATUS` expose the mask. The old series GPIO7 input is
retired. The netlist validator requires the four independent rows and rejects daisy-chaining.