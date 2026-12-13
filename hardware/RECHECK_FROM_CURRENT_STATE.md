# Recheck and finish wiring from the current state — 26MSDFR022

You reported these modules already wired: DS3231 RTC, USB power module, microSD and keypad. Check those first, then add the missing ADXL345, GL5528 LDR module, LEDs, two reeds, two evidence microswitches, resistors and capacitors.

## SAFETY MODE FOR FLASHING

Before flashing:

1. Unplug the external USB power module from USB.
2. Remove its 5 V jumper from the ESP32 `5V` pin.
3. Connect the ESP32 USB-C **data** cable to the computer.
4. Do not connect the external module's 5 V output anywhere during flashing.
5. For the USB-powered test only, move the microSD VCC jumper temporarily from the external module's 5 V output to the ESP32's own `5V` pin. Both are the same USB 5 V rail while USB-C is connected.

Never have the external module's 5 V and the ESP32 USB-C connected simultaneously.

## A. Power off and verify the four modules already wired

### 1. ESP32

- `3V3` → 3.3 V rail.
- `GND` → common GND rail.
- `GPIO8` → RTC SDA and ADXL345 SDA.
- `GPIO9` → RTC SCL and ADXL345 SCL.
- `GPIO10` → microSD CS.
- `GPIO11` → microSD MOSI.
- `GPIO12` → microSD SCK.
- `GPIO13` → microSD MISO.

### 2. DS3231

- VCC → 3.3 V rail.
- GND → GND rail.
- SDA → GPIO8.
- SCL → GPIO9.
- SQW and 32K → NC.
- Leave the CR2032 removed until its charging circuit is inspected.

### 3. microSD

- VCC → ESP32 `5V` during the temporary USB-powered test; final deployment uses the external USB module's 5 V.
- GND → common GND rail.
- CS/MOSI/SCK/MISO → GPIO10/11/12/13 respectively.

### 4. Keypad — user-confirmed mapping

- Ribbon 1 → GPIO14.
- Ribbon 2 → GPIO15.
- Ribbon 3 → GPIO16.
- Ribbon 4 → GPIO17.
- Ribbon 5 → GPIO2.
- Ribbon 6 → GPIO18.
- Ribbon 7 → GPIO21.
- Ribbon 8 → NC.

## B. Add the ADXL345

- VCC → 3.3 V rail.
- GND → GND rail.
- SDA → GPIO8.
- SCL → GPIO9.
- CS → 3.3 V rail.
- SDO/ALT ADDRESS → GND rail.
- INT1 → GPIO1.
- INT2 → NC.

## C. Add the GL5528 LDR module from the latest photo

- VCC → 3.3 V rail.
- GND → GND rail.
- AO → GPIO6.
- DO → NC.

Do not install the former external 2.2 kΩ/10 kΩ LDR divider; this module already contains its divider. The blue trimmer affects DO only, not AO.

## D. Add the two LEDs

- GPIO4 → 330 Ω → green LED anode; cathode → GND.
- GPIO47 → 330 Ω → red LED anode; cathode → GND.

## E. Add the two reed switches and two magnets

Use one breadboard row as Node E:

- 3.3 V → 10 kΩ → Node E.
- Node E → GPIO5.
- Node E → 22 kΩ → GND.
- Node E → one lead of the outer-lid reed.
- Other outer-lid reed lead → one lead of the service-cover reed.
- Other service-cover reed lead → 10 kΩ → GND.

Reeds are non-polarized. Mount one magnet so the closed outer lid closes the outer reed. Mount the second magnet so the closed service cover closes the service reed. The other two magnets are spares/retention unless additional reed switches are fitted.

## F. Add the two evidence-platform microswitches

Wire them in parallel (OR):

- GPIO7 → switch A COM and switch B COM.
- Switch A NO and switch B NO → GND.
- Both NC terminals → NC.

Place them across/opposite one another beneath the printed evidence platform. The unloaded platform must leave both released. Any supported evidence placement must depress at least one roller.

## G. Add the capacitors

- 470 µF electrolytic: positive → 5 V node; banded negative → GND.
- 100 nF ceramic: directly across microSD VCC/GND.
- Optional 100 nF ceramics: directly across ADXL345 VCC/GND and DS3231 VCC/GND.

## H. Flash and test

1. Keep the external USB module unplugged and its 5 V jumper removed.
2. Connect the ESP32 USB-C data cable to the computer.
3. Confirm a serial/COM device appears.
4. Flash the firmware.
5. Open the serial monitor at 115200 baud.
6. Send `I2CSCAN`.
   - Expect ADXL345 at `0x53`.
   - Expect DS3231 at `0x68`.
   - Other addresses must be identified before proceeding.
7. Send `PINS`.
   - `EOLR_MV` should be near 1344 mV with both reeds closed, near 2269 mV with either reed open, and near 0 mV if the loop is shorted.
   - `EVIDENCE=RELEASED` with both microswitches released; `EVIDENCE=PRESSED` when either is pressed.
   - `LDR_MV` must change when the LDR is covered/uncovered.
   - `RTC_OK=1` and `LOG=OK` are required.
8. Send `STATUS`.
9. Check green/red LED behaviour with the serial output.
10. Change the three demonstration PINs in `firmware/include/secrets.h` before the assessed demonstration.

## I. Restore final external-power arrangement

After the USB test, power down:

1. Disconnect ESP32 USB-C.
2. External USB module 5 V → ESP32 `5V`.
3. External USB module 5 V → microSD VCC.
4. External USB module GND → common GND rail.
5. ESP32 `3V3` → 3.3 V rail.
6. ESP32 GND → common GND rail.

Do not reconnect ESP32 USB-C while the external module supplies 5 V.
