# Safe recovery after ADXL345 smoke and LED failure

Status: recovery procedure, not a hardware pass. The photographed wiring has exposed resistor
leads and crowded Dupont connections; exact breadboard rows cannot be certified from photographs.
Do not power the complete circuit until the checks below are recorded.

## 1. Isolate

- Disconnect USB-C, the external 5 V module and any power bank.
- Remove the smoked ADXL345 and both blown LEDs. Do not reuse them.
- Disconnect the external 5 V module completely.
- Power off before moving any wire. Exposed resistor leads must not touch.

## 2. Unpowered measurements

| Test | Accept only if |
|---|---|
| Left `+` rail to left `−` rail | Not a sustained near-0 ohm short |
| External module `5V` to left `+` rail | No continuity |
| ESP32 `3V3` to `5V` | Not directly shorted |
| Each LED resistor | Approximately 330 ohms, measured rather than read from bands |

The intended LED paths are GPIO4 -> 330 ohm -> green anode -> green cathode -> GND and
GPIO47 -> 330 ohm -> red anode -> red cathode -> GND. A jumper sharing both resistor legs on
one breadboard row bypasses the resistor. Reference: `BREADBOARD.md:120-121,229-233`;
`breadboard_netlist.csv` rows 34-39.

## 3. USB-only rail test

1. Leave the ADXL345, LEDs and external 5 V module disconnected.
2. Lift the 3.3 V power jumpers to the remaining modules; signal wires may stay in place.
3. Connect only ESP32 USB-C.
4. Measure `3V3` to `GND`: accept approximately 3.3 V. Measure `5V` to `GND` for information.
5. Stop if `3V3` is near 5 V, absent, unstable, or anything becomes hot.

## 4. GPIO and I2C recovery firmware

`firmware/recovery/` is independent of the production firmware. It drives GPIO4 and GPIO47 in
5-second phases with **nothing connected to those pins**, and scans SDA=8/SCL=9 every 10 seconds.
Pin assignments are taken from `firmware/src/main.cpp:20,24,25,30`; the 5-second hold is a
meter-reading convenience, not a hardware requirement.

```powershell
pio run --project-dir firmware/recovery
pio run --project-dir firmware/recovery --target upload
pio device monitor --baud 115200
```

With no LEDs attached, measure GPIO4 and then GPIO47 to GND through their HIGH phases. Expect
LOW near 0 V and HIGH near 3.3 V. Stop if a pin stays shorted, does not change, or damages the
3.3 V rail. A successful test does not prove every other ESP32 pin is undamaged.

The I2C scan should report no responders while module power is disconnected. After the rail and
GPIO tests pass, power off, connect one known-good module using its verified supply requirement,
then power on and record the scan output. A reported address proves only an I2C response; it does
not prove the module is fully functional.

## 5. Replacement accelerometer

An MPU6050 is not a drop-in ADXL345 replacement. Its exact breakout and supply requirement must
be identified first, and the production ADXL345 driver, initialization and interrupt logic must
be changed. Do not connect it to the suspect rail before the measurements above pass.

## Evidence to record

- Unpowered rail resistance and 5 V-to-3.3 V continuity result.
- Both measured LED resistor values.
- USB-only `3V3` and `5V` voltages.
- GPIO4/GPIO47 HIGH and LOW measurements.
- I2C scan output and clear front/back photographs of the proposed MPU6050 breakout.
