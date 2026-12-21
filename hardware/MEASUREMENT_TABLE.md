# Measurement table — current compact evidence box

Fill this in with one caliper reading per row. Do not estimate or copy catalogue values. A blank
means **UNVERIFIED**; do not turn it into a PASS. Print the interface coupon first and do not
print the full enclosure until the keypad and service-access rows are complete.

Session: date __________  filament __________  nozzle ______ mm  layer ______ mm
Bed ______ °C  hot-end ______ °C  coupon mass ______ g

## A. Keypad and ribbon — required before the lid is final

| # | Item | Current model/reference | Measured (mm) | Pass / note |
|---:|---|---:|---:|---|
| 1 | Keypad body width | 76 user input | | record; distinguish body from button field |
| 2 | Keypad body depth | 69 user input | | record; distinguish body from button field |
| 3 | Button-field width | — | | record |
| 4 | Button-field height | — | | record |
| 5 | Keypad body thickness | 1.6 assumed | | record |
| 6 | Ribbon width | 21 assumed | | record |
| 7 | Ribbon thickness | — | | record |
| 8 | Ribbon exit edge | front modelled; user reports wrong side | | **BLOCKED: state front/rear/left/right** |
| 9 | Ribbon exit centre offset along edge | — | | record |
| 10 | Keypad controller PCB present? | unknown | | yes/no; if yes record L x W x H |
| 11 | Keypad connector type and pin order | unknown | | photograph/continuity record; do not guess |

The current lid aperture is 76 x 69 mm with **0.00 mm nominal side clearance**. That is a CAD
fact, not a fit pass: `enclosure_fit_matrix.py` reports it UNVERIFIED until rows 1–7 are measured
and the printed aperture is checked. The bezel nominally overlaps the keypad edge by 2.00 mm, but
the retained edge and adhesive/press fit are unverified.

## B. Electronics and service access

| # | Item | Current model/reference | Measured (mm) | Pass / note |
|---:|---|---:|---:|---|
| 12 | Fitted ESP32-S3 board L x W | 25.40 x 62.74 reference, fitted clone unverified | x | record actual outline |
| 13 | Fitted ESP32 USB-C edge | rear modelled | | record edge |
| 14 | USB-C receptacle centre height above PCB underside | 6.83 model total centre | | record |
| 15 | USB-C receptacle outer width x height | unverified | x x | record |
| 16 | Actual USB plug shell width x height | 8.25 width assumed | x x | record both axes |
| 17 | USB plug overmold / strain-relief diameter | — | x | record |
| 18 | microSD module L x W x H | 42 x 24 assumed | x x x | record actual module |
| 19 | microSD card-slot face | unknown | | front/rear/left/right; open that side in cradle |
| 20 | microSD card protrusion | unknown | | record |
| 21 | DS3231 module L x W x H | 38 x 22 assumed | x x x | record actual module |
| 22 | Coin-cell/top-component height | — | | record; lid clearance required |
| 23 | MPU clone board L x W | 22 x 17 assumed | x x | record actual board |
| 24 | IMU chip face and axis directions | unknown | | photograph; mark box +X/+Y orientation |
| 25 | Header pin-tail length | 1.4 typical assumption | | record at least one representative header |

The ESP32 reference outline is centred on the rear USB opening (0.00 mm nominal X offset), and the
reference board rear edge is 1.45 mm inboard of the rear wall. The **fitted CH343 clone** is not
certified by that relation; rows 12–17 decide the actual inlet and cradle.

## C. Sensors, LEDs and switches

| # | Item | Current model/reference | Measured (mm) | Pass / note |
|---:|---|---:|---:|---|
| 26 | LDR module PCB L x W | 31 x 14 measured | x x | confirm the same fitted module |
| 27 | LDR highest component above PCB | 5.0 assumed | | record; 1.20 mm nominal lid clearance |
| 28 | LDR photoresistor face direction | unknown | | sensor face must look into chamber |
| 29 | Reed glass length x diameter | 16 x 3.0 assumed | x x | record actual glass body |
| 30 | Reed lead exit direction / bend allowance | open channel ends modelled | | record |
| 31 | Magnet L x W x H | 20 x 5 x 2 measured | x x x | confirm fitted magnet |
| 32 | Reed closes at face gap | 1.20 modelled | | largest gap that still closes |
| 33 | Reed opens at face gap | 1.20 modelled | | smallest gap that still opens |
| 34 | Green LED body diameter | nominal 5.0 assumed | | record |
| 35 | Green LED flange diameter x thickness | 6.0 x 1.2 model recess | x x | record |
| 36 | Red LED body diameter | nominal 5.0 assumed | | record |
| 37 | Red LED flange diameter x thickness | 6.0 x 1.2 model recess | x x | record |
| 38 | Switch body L x W x H | 21 x 6 x 10 measured | x x x | confirm all four are the same type |
| 39 | Switch lever height | 2.0 assumed | | released and actuated |
| 40 | Switch terminal row/pitch | 9.5 pitch assumed | | record |
| 41 | Evidence object L x W x H | 155 x 75 x 16 assumed | x x x | record actual evidence envelope |

Do not rely on catalogue pull-in curves for row 32/33: use the actual reed and magnet and record
the largest closing gap and smallest opening gap. The 1.20 mm model is an untested midpoint.

## D. Printed coupon acceptance — complete before full-enclosure printing

| # | Test | Current model/reference | Result |
|---:|---|---:|---|
| 42 | Coupon lid lip clearance | 0.30 target | ______ mm |
| 43 | Coupon clip hook engagement | 0.80 model | ______ mm |
| 44 | Coupon clip closing force | unverified | qualitative: closes / needs force / fails |
| 45 | Coupon clip opening force | unverified | qualitative |
| 46 | Clip root after repeated cycles | cycle count not specified; not a strength proof | crack / delamination / none |
| 47 | Catch-rib section visible after print | 0.80 model minimum | intact / chipped / delaminated |
| 48 | Coupon USB gauge enters slot | 11 x 5 slot model | pass / bind / fail |
| 49 | Coupon LED gauge/body fit | 5.1 hole model | pass / bind / fail |
| 50 | Coupon switch plate fit | measured 21 x 6 body | pass / bind / fail |

Rows 42–50 are observations from printed ABS, not values inferred from the slicer. A coupon cannot
certify long-term ABS creep, light sealing or the final assembly.

## E. Shrinkage and mass

| # | Item | Nominal | Measured | Scale / result |
|---:|---|---:|---:|---|
| 51 | ABS shrinkage coupon X | 100.00 | | 100.00 / measured |
| 52 | ABS shrinkage coupon Y | 60.00 | | 60.00 / measured |
| 53 | ABS shrinkage coupon Z | 10.00 | | 10.00 / measured |
| 54 | Coupon base mass | 12.490 g sliced | | print coupon only |
| 55 | Coupon lid mass | 5.510 g sliced | | print coupon only |
| 56 | Enclosure total mass | 93.780 g sliced, brim included | | weigh the seven enclosure parts |

The enclosure mass target remains 100 g or less **on paper** until row 56 is weighed. Coupon mass
is excluded from the enclosure total. Record the number, not "OK", wherever a number applies.
