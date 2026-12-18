#pragma once

#include <Arduino.h>
#include <Wire.h>

// COM6 is the CH343 USB-UART bridge, not the ESP32 native USB CDC port.
#define Serial Serial0

// MPU stays on the primary I2C bus. RTC uses a SECOND hardware I2C bus for
// debug isolation: GPIO1 + GPIO46. Espressif ESP32-S3-DevKitC-1 user guide lists
// GPIO46 on J1 as I/O/T, and it is not used by any planned enclosure signal.
constexpr uint8_t PIN_MPU_SDA = 8;
constexpr uint8_t PIN_MPU_SCL = 9;
constexpr uint8_t PIN_RTC_SDA = 1;
constexpr uint8_t PIN_RTC_SCL = 46;

constexpr uint8_t PIN_GREEN = 4;
constexpr uint8_t PIN_REED = 5;
constexpr uint8_t PIN_LDR = 6;
constexpr uint8_t PIN_EVIDENCE = 7;
constexpr uint8_t PIN_SDA = 8;
constexpr uint8_t PIN_SCL = 9;
constexpr uint8_t PIN_SD_CS = 10;
constexpr uint8_t PIN_SD_MOSI = 11;
constexpr uint8_t PIN_SD_SCK = 12;
constexpr uint8_t PIN_SD_MISO = 13;
constexpr uint8_t PIN_RED = 47;

// MPU is polled every 50 ms (20 Hz); stream to the host/dashboard at 10 Hz.
// The previous 500 ms print capped live orientation at 2 Hz.
constexpr uint32_t ACCEL_PRINT_MS = 100;

constexpr uint8_t SAFE_INPUT_PINS[] = {
  4, 47, 1, 2, 5, 6, 7, 8, 9, 10,
  11, 12, 13, 14, 15, 16, 17, 18, 21, 46,
};

void allProjectPinsInput() {
  for (uint8_t pin : SAFE_INPUT_PINS) pinMode(pin, INPUT);
}

void stageBoot(const char* stageName, const char* wiring) {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1200);
  allProjectPinsInput();
  Wire.begin(PIN_MPU_SDA, PIN_MPU_SCL);
  Wire1.begin(PIN_RTC_SDA, PIN_RTC_SCL);
  Serial.printf("\n%s\n%s\n", stageName, wiring);
  Serial.printf("CHIP=%s REV=%d FLASH=%lu PSRAM=%lu\n",
                ESP.getChipModel(), ESP.getChipRevision(),
                static_cast<unsigned long>(ESP.getFlashChipSize()),
                static_cast<unsigned long>(ESP.getPsramSize()));
  Serial.println("SAFE_START=all other project GPIOs are inputs");
}

unsigned scanBus() {
  unsigned found = 0;
  for (uint8_t address = 1; address < 127; ++address) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      Serial.printf("I2C_FOUND=0x%02X\n", address);
      ++found;
    }
  }
  Serial.printf("I2C_SCAN_DONE FOUND=%u\n", found);
  return found;
}

bool i2cWrite(uint8_t address, uint8_t reg, uint8_t value) {
  Wire.beginTransmission(address);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission(true) == 0;
}

bool i2cRead(uint8_t address, uint8_t reg, uint8_t* data, uint8_t length) {
  Wire.beginTransmission(address);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)address, (int)length) != length) return false;
  for (uint8_t i = 0; i < length; ++i) data[i] = Wire.read();
  return true;
}

bool i2cReadOn(TwoWire& bus, uint8_t address, uint8_t reg,
               uint8_t* data, uint8_t length) {
  bus.beginTransmission(address);
  bus.write(reg);
  if (bus.endTransmission(false) != 0) return false;
  if (bus.requestFrom((int)address, (int)length) != length) return false;
  for (uint8_t i = 0; i < length; ++i) data[i] = bus.read();
  return true;
}

void scanBusAddresses(TwoWire& bus, const char* busName, const char* expectedNote) {
  unsigned found = 0;
  for (uint8_t address = 1; address < 127; ++address) {
    bus.beginTransmission(address);
    if (bus.endTransmission() == 0) {
      Serial.printf("%s_FOUND=0x%02X\n", busName, address);
      ++found;
    }
  }
  Serial.printf("%s_SCAN_DONE FOUND=%u (%s)\n", busName, found, expectedNote);
}

void scanI2cBuses() {
  scanBusAddresses(Wire, "MPU_BUS", "0x69 expected while RTC is separate");
  scanBusAddresses(Wire1, "RTC_BUS", "0x68 expected when RTC is connected");
}

void heartbeat(const char* stage) {
  static uint32_t last = 0;
  uint32_t now = millis();
  if (now - last >= 2000) {
    last = now;
    Serial.printf("ALIVE=%s MS=%lu HEAP=%lu\n", stage, now,
                  static_cast<unsigned long>(ESP.getFreeHeap()));
  }
}
