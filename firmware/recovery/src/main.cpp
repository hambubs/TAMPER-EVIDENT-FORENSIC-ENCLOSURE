/*
 * Safe recovery test for 26MSDFR022.
 *
 * Upload ONLY with the ADXL345, LEDs and external 5 V module disconnected.
 * GPIO4/GPIO47 are driven in sequence with nothing attached; measure each pin
 * to GND with a multimeter. The I2C scan uses the production pins 8/9.
 *
 * Pin authority: firmware/src/main.cpp:20,24,25,30.
 * Timing: 5000 ms is a DESIGN choice so a handheld meter can settle; it is not
 * a hardware timing requirement. Serial 115200 matches platformio.ini.
 */
#include <Arduino.h>
#include <Wire.h>

constexpr uint8_t PIN_GREEN_LED = 4;
constexpr uint8_t PIN_RED_LED = 47;
constexpr uint8_t PIN_SDA = 8;
constexpr uint8_t PIN_SCL = 9;
constexpr uint32_t HOLD_MS = 5000;
constexpr uint32_t SCAN_INTERVAL_MS = 10000;
constexpr uint32_t SERIAL_BAUD = 115200;

uint8_t phase = 0;
uint32_t phaseStarted = 0;
uint32_t lastScan = 0;

void setOutputs(bool greenHigh, bool redHigh) {
  digitalWrite(PIN_GREEN_LED, greenHigh ? HIGH : LOW);
  digitalWrite(PIN_RED_LED, redHigh ? HIGH : LOW);
}

void scanI2c() {
  Serial.println("I2C scan on SDA=8, SCL=9 (no address means no responding module):");
  bool found = false;
  for (uint8_t address = 1; address < 127; ++address) {
    Wire.beginTransmission(address);
    const uint8_t error = Wire.endTransmission();
    if (error == 0) {
      Serial.printf("  responding address: 0x%02X\n", address);
      found = true;
    }
  }
  if (!found) {
    Serial.println("  no I2C responders");
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(PIN_GREEN_LED, OUTPUT);
  pinMode(PIN_RED_LED, OUTPUT);
  setOutputs(false, false);
  Wire.begin(PIN_SDA, PIN_SCL);
  delay(2000);
  Serial.println();
  Serial.println("RECOVERY TEST - LEDs, ADXL345 and external 5 V must be DISCONNECTED");
  Serial.println("Measure GPIO4/GPIO47 to GND; expect LOW~0 V, HIGH~3.3 V");
  phaseStarted = millis();
}

void loop() {
  const uint32_t now = millis();
  if (now - phaseStarted >= HOLD_MS) {
    phaseStarted = now;
    phase = (phase + 1) % 4;
    if (phase == 0) {
      setOutputs(false, false);
      Serial.println("GPIO4 LOW; GPIO47 LOW");
    } else if (phase == 1) {
      setOutputs(true, false);
      Serial.println("GPIO4 HIGH; GPIO47 LOW");
    } else if (phase == 2) {
      setOutputs(false, false);
      Serial.println("GPIO4 LOW; GPIO47 LOW");
    } else {
      setOutputs(false, true);
      Serial.println("GPIO4 LOW; GPIO47 HIGH");
    }
  }
  if (now - lastScan >= SCAN_INTERVAL_MS) {
    lastScan = now;
    scanI2c();
  }
  delay(20);
}
