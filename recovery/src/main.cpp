// Bare-board ESP32-S3 recovery diagnostic.
// No peripherals are driven at boot. AUTO sequences project GPIOs HIGH/LOW.
#include <Arduino.h>
#include <Wire.h>

// COM6 is the CH343 USB-UART bridge, not the ESP32 native USB CDC port.
#define Serial Serial0

namespace {
constexpr uint8_t GREEN_LED_PIN = 4;   // firmware/src/main.cpp:20
constexpr uint8_t RED_LED_PIN = 47;    // firmware/src/main.cpp:30
constexpr uint8_t SDA_PIN = 8;         // firmware/src/main.cpp:24
constexpr uint8_t SCL_PIN = 9;         // firmware/src/main.cpp:25

// All project GPIOs that are safe to toggle with the board completely bare.
// Excludes USB, reset, flash/PSRAM, RGB and boot-strapping pins.
constexpr uint8_t TEST_PINS[] = {
  4, 47, 1, 2, 5, 6, 7, 8, 9, 10,
  11, 12, 13, 14, 15, 16, 17, 18, 21,
};
constexpr size_t TEST_PIN_COUNT = sizeof(TEST_PINS) / sizeof(TEST_PINS[0]);
constexpr unsigned long STATE_MS = 4000;

unsigned long lastHeartbeat = 0;
unsigned long nextTransition = 0;
bool autoTest = false;
bool activeHigh = false;
size_t activeIndex = 0;

void info() {
  Serial.printf("CHIP=%s REV=%d CORES=%d CPU_MHZ=%lu\n",
                ESP.getChipModel(), ESP.getChipRevision(),
                ESP.getChipCores(),
                static_cast<unsigned long>(ESP.getCpuFreqMHz()));
  Serial.printf("FLASH_BYTES=%lu PSRAM_BYTES=%lu FREE_HEAP=%lu\n",
                static_cast<unsigned long>(ESP.getFlashChipSize()),
                static_cast<unsigned long>(ESP.getPsramSize()),
                static_cast<unsigned long>(ESP.getFreeHeap()));
}

void outputsOff() {
  for (uint8_t pin : TEST_PINS) pinMode(pin, INPUT);
  Serial.println("ALL_TEST_PINS=INPUT");
}

void setActivePin(bool high) {
  const uint8_t pin = TEST_PINS[activeIndex];
  pinMode(pin, OUTPUT);
  digitalWrite(pin, high ? HIGH : LOW);
  activeHigh = high;
  Serial.printf("TEST_INDEX=%u GPIO=%u STATE=%s\n",
                static_cast<unsigned>(activeIndex), pin,
                high ? "HIGH" : "LOW");
}

void startAuto() {
  outputsOff();
  autoTest = true;
  activeIndex = 0;
  setActivePin(true);
  nextTransition = millis() + STATE_MS;
  Serial.println("AUTO_TEST_STARTED; each state lasts 4 seconds");
}

void scanI2C() {
  outputsOff();
  Wire.begin(SDA_PIN, SCL_PIN);
  unsigned found = 0;
  for (uint8_t address = 1; address < 127; ++address) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      Serial.printf("I2C_FOUND=0x%02X\n", address);
      ++found;
    }
  }
  Serial.printf("I2C_SCAN_DONE FOUND=%u (0 expected with bare board)\n", found);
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

void checkMpu() {
  // Run ONLY with the MPU6050 as the sole added module and AD0 tied to 3.3 V.
  autoTest = false;
  outputsOff();
  Wire.begin(SDA_PIN, SCL_PIN);
  uint8_t who = 0;
  if (!i2cRead(0x69, 0x75, &who, 1)) {
    Serial.println("MPU6050=NO_ACK_AT_0x69; check VCC GND SDA SCL and AD0=3V3");
    return;
  }
  Serial.printf("MPU6050_WHO_AM_I=0x%02X EXPECT=0x68\n", who);
  if (who != 0x68) {
    // The fitted module answered 0x74 on 14 Dec 2026. That is NOT a genuine
    // MPU6050 identity. Do not call it one: test register-level compatibility
    // and leave the chip's exact identity UNVERIFIED.
    Serial.println("MPU6050=ID_MISMATCH_EXACT_CHIP_UNVERIFIED; testing register compatibility");
  }
  i2cWrite(0x69, 0x6B, 0x01);  // wake, PLL X gyro
  i2cWrite(0x69, 0x1A, 0x03);  // DLPF 42 Hz
  i2cWrite(0x69, 0x19, 0x09);  // 100 Hz sample rate
  i2cWrite(0x69, 0x1C, 0x00);  // +/-2 g, 16384 LSB/g
  delay(20);
  uint8_t raw[6];
  if (!i2cRead(0x69, 0x3B, raw, 6)) {
    Serial.println("MPU6050=IDENTITY_OK_BUT_ACCEL_READ_FAILED");
    return;
  }
  int16_t ax = (int16_t)((raw[0] << 8) | raw[1]);
  int16_t ay = (int16_t)((raw[2] << 8) | raw[3]);
  int16_t az = (int16_t)((raw[4] << 8) | raw[5]);
  Serial.printf("MPU6050=REGISTER_READ_OK ID=0x%02X ACCEL_MG=%ld,%ld,%ld\n", who,
                lround(ax * 1000.0f / 16384.0f),
                lround(ay * 1000.0f / 16384.0f),
                lround(az * 1000.0f / 16384.0f));
}

void readInputs() {
  // Read-only sensor check; never drives the reed/evidence/LDR circuits.
  autoTest = false;
  outputsOff();
  pinMode(5, INPUT_PULLUP);
  pinMode(7, INPUT_PULLUP);
  pinMode(6, INPUT);
  Serial.printf("INPUTS REED_GPIO5=%d EVIDENCE_GPIO7=%d LDR_GPIO6_MV=%d\n",
                digitalRead(5), digitalRead(7), analogReadMilliVolts(6));
}

void scanKeys() {
  // Run ONLY with the keypad attached to 14-17 and 2/18/21. One row is low at
  // a time; columns use pull-ups. All rows return to INPUT afterwards.
  autoTest = false;
  outputsOff();
  constexpr uint8_t rows[4] = {14, 15, 16, 17};
  constexpr uint8_t cols[3] = {2, 18, 21};
  for (uint8_t c : cols) pinMode(c, INPUT_PULLUP);
  for (uint8_t r : rows) { pinMode(r, OUTPUT); digitalWrite(r, HIGH); }
  unsigned pressed = 0;
  for (uint8_t r = 0; r < 4; ++r) {
    digitalWrite(rows[r], LOW);
    delayMicroseconds(200);
    for (uint8_t c = 0; c < 3; ++c) {
      if (digitalRead(cols[c]) == LOW) {
        Serial.printf("KEY_DOWN ROW=%u COL=%u GPIO_ROW=%u GPIO_COL=%u\n",
                      r + 1, c + 1, rows[r], cols[c]);
        ++pressed;
      }
    }
    digitalWrite(rows[r], HIGH);
  }
  for (uint8_t r : rows) pinMode(r, INPUT);
  Serial.printf("KEY_SCAN_DONE PRESSED=%u\n", pressed);
}

void handle(String command) {
  command.trim();
  command.toUpperCase();
  if (command == "INFO") {
    info();
  } else if (command == "OFF" || command == "STOP") {
    autoTest = false;
    outputsOff();
  } else if (command == "AUTO") {
    startAuto();
  } else if (command == "G4H") {
    autoTest = false;
    outputsOff();
    pinMode(GREEN_LED_PIN, OUTPUT);
    digitalWrite(GREEN_LED_PIN, HIGH);
    Serial.println("GPIO4=HIGH");
  } else if (command == "G4L") {
    autoTest = false;
    outputsOff();
    pinMode(GREEN_LED_PIN, OUTPUT);
    digitalWrite(GREEN_LED_PIN, LOW);
    Serial.println("GPIO4=LOW");
  } else if (command == "G47H") {
    autoTest = false;
    outputsOff();
    pinMode(RED_LED_PIN, OUTPUT);
    digitalWrite(RED_LED_PIN, HIGH);
    Serial.println("GPIO47=HIGH");
  } else if (command == "G47L") {
    autoTest = false;
    outputsOff();
    pinMode(RED_LED_PIN, OUTPUT);
    digitalWrite(RED_LED_PIN, LOW);
    Serial.println("GPIO47=LOW");
  } else if (command == "SCAN") {
    autoTest = false;
    scanI2C();
  } else if (command == "MPU") {
    checkMpu();
  } else if (command == "INPUTS") {
    readInputs();
  } else if (command == "KEYS") {
    scanKeys();
  } else if (command.length()) {
    Serial.println("COMMANDS: INFO AUTO OFF SCAN MPU INPUTS KEYS G4H G4L G47H G47L");
  }
}
}  // namespace

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  outputsOff();
  Wire.begin(SDA_PIN, SCL_PIN);
  Serial.println("\nRECOVERY_BOOT");
  info();
  Serial.printf("RESET_REASON=%d\n", static_cast<int>(esp_reset_reason()));
  Serial.println("COMMANDS: INFO AUTO OFF SCAN MPU INPUTS KEYS G4H G4L G47H G47L");
  Serial.println("AUTO order: 4 47 1 2 5 6 7 8 9 10 11 12 13 14 15 16 17 18 21");
  Serial.println("AUTO=BARE BOARD ONLY. MPU=only MPU6050. INPUTS=read-only. KEYS=keypad only.");
}

void loop() {
  if (Serial.available()) handle(Serial.readStringUntil('\n'));

  const unsigned long now = millis();
  if (autoTest && now >= nextTransition) {
    if (activeHigh) {
      setActivePin(false);
      nextTransition = now + STATE_MS;
    } else {
      ++activeIndex;
      if (activeIndex >= TEST_PIN_COUNT) {
        autoTest = false;
        outputsOff();
        Serial.println("AUTO_TEST_COMPLETE");
      } else {
        setActivePin(true);
        nextTransition = now + STATE_MS;
      }
    }
  }

  if (now - lastHeartbeat >= 1000) {
    lastHeartbeat = now;
    Serial.printf("ALIVE_MS=%lu FREE_HEAP=%lu\n", now,
                  static_cast<unsigned long>(ESP.getFreeHeap()));
  }
}
