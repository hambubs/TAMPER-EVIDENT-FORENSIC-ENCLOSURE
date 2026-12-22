#include <Arduino.h>
#include <Wire.h>
#include <SPI.h>
#include <SD.h>
#include <Preferences.h>
// #include <Keypad.h>  // removed — using diagnostic-proven row-drive/col-read scan
#include <RTClib.h>
#include <WiFi.h>
#include <time.h>
#include <esp_timer.h>
#include <esp_system.h>
#include <esp_random.h>
#include <mbedtls/sha256.h>
#include <mbedtls/md.h>
#include "secrets.h"

// On ESP32-S3 with ARDUINO_USB_CDC_ON_BOOT=1, `Serial` binds to the native
// USB CDC port, not UART0. The CH343 bridge (COM6) is on UART0 = Serial0.
// Remap so all console/status output goes to COM6, matching the diagnostics.
#define Serial Serial0

// ------------------------- pin map: see README.md / REPORT.docx --------------
// The MPU6050 interrupt is deliberately unused: the accelerometer is polled at
// 20 Hz, which is sufficient for a custody logger and removes one wire/failure.
constexpr uint8_t PIN_GREEN_LED = 4;
constexpr uint8_t PIN_REED = 5;       // lid reed: LOW = magnet present/closed
constexpr uint8_t PIN_LDR = 6;        // GL5528 module AO (analog only)
// Four independent evidence-corner inputs. C/NO: each LOW = that corner pressed.
// Individual sensing is required because a light/small object may press only a
// subset; a series chain would mistake that partial support for evidence removal.
constexpr uint8_t EVIDENCE_PINS[4] = {42, 41, 40, 39};
constexpr uint8_t EVIDENCE_FULL_MASK = 0x0F;
constexpr uint8_t PIN_SDA = 8;
constexpr uint8_t PIN_SCL = 9;
constexpr uint8_t PIN_SD_CS = 10;
constexpr uint8_t PIN_SD_MOSI = 11;
constexpr uint8_t PIN_SD_SCK = 12;
constexpr uint8_t PIN_SD_MISO = 13;
constexpr uint8_t PIN_RED_LED = 47;
constexpr uint8_t PIN_BUZZER = 48;
constexpr uint8_t PIN_KP_COL4 = 7;      // 4th column for 4x4 keypad
constexpr bool ENABLE_BUZZER = false; // enable only after confirming GPIO48 is free

constexpr uint32_t AUTH_WINDOW_MS = 60000;
constexpr uint8_t MAX_AUTH_FAILURES = 3;
constexpr uint32_t LOCKOUT_SECONDS = 60;
constexpr char LOG_PATH[] = "/custody.csv";

// MPU6050 register map: InvenSense RM-MPU-6000A-00 (MPU-6000/MPU-6050).
// At +/-2 g the accelerometer sensitivity is 16384 LSB/g. WHO_AM_I is 0x68
// regardless of AD0; the 7-bit I2C address is 0x68 with AD0 low and 0x69 with
// AD0 high. AD0 is wired to 3.3 V so the DS3231 can keep 0x68.
constexpr uint8_t MPU_ADDR = 0x69;
constexpr uint8_t MPU_REG_SMPLRT_DIV = 0x19;
constexpr uint8_t MPU_REG_CONFIG = 0x1A;
constexpr uint8_t MPU_REG_ACCEL_CONFIG = 0x1C;
constexpr uint8_t MPU_REG_ACCEL_XOUT_H = 0x3B;
constexpr uint8_t MPU_REG_GYRO_CONFIG = 0x1B;
constexpr uint8_t MPU_REG_GYRO_XOUT_H = 0x43;
constexpr uint8_t MPU_REG_PWR_MGMT_1 = 0x6B;
constexpr uint8_t MPU_REG_WHO_AM_I = 0x75;
constexpr uint8_t MPU_WHO_AM_I_VALUE = 0x68;
// Measured on the fitted module 14 Dec 2026: ACK at 0x69 but WHO_AM_I=0x74.
// This is NOT an MPU6050 identity. It is allowed only as a register-compatible
// clone candidate and is logged as unverified; every other unexpected ID faults.
constexpr uint8_t MPU_MEASURED_CLONE_ID = 0x74;
constexpr float MPU_LSB_PER_G = 16384.0f;
constexpr uint8_t MPU_GYRO_FS_250 = 0x00;
constexpr uint32_t MPU_POLL_MS = 50;
constexpr uint32_t MPU_LIVE_PRINT_MS = 100;  // same 10 Hz dashboard cadence as diagnostics
// PROVISIONAL motion detector. The older ADXL345 threshold was not measured on
// this enclosure either; set these from a handled/knocked/dropped bench series.
constexpr int MPU_DELTA_ON_MG = 120;
constexpr int MPU_DELTA_OFF_MG = 60;
constexpr uint8_t MPU_CONFIRM_SAMPLES = 3;

// LDR calibration. The module's AO polarity and span are not known until the
// actual GL5528 board is measured, so enforcement stays disabled until both
// dark and bright references are stored. 200 mV equals ~248 LSB at 3.3 V/12 bit.
constexpr int LDR_MIN_SPAN_MV = 200;
constexpr int LDR_ON_PERCENT = 75;
constexpr int LDR_OFF_PERCENT = 55;
constexpr uint32_t LDR_POLL_MS = 100;
// Bound MOTION record rate: 10 s spacing caps SD writes during transport.
constexpr uint32_t MOTION_LOG_MIN_MS = 10000;

// Mechanical input debounce. The reed and lever switches are sampled every
// 20 ms; three consecutive equal samples require 40-60 ms of stable state.
constexpr uint32_t LID_POLL_MS = 20;
constexpr uint8_t LID_CONFIRM_SAMPLES = 3;
constexpr uint32_t EVIDENCE_POLL_MS = 20;
constexpr uint32_t EVIDENCE_CONFIRM_MS = 50;

// ------------------------- application state ---------------------------------
enum State : uint8_t {
  PROVISIONING,
  SEALED,
  SENDER_AUTH,
  RECEIVER_AUTH,
  AUTHORIZED_SEALED,
  AUTHORIZED_OPEN,
  CLOSED_PENDING_CONFIRM,
  RECOVERY_HOLD
};

// Numeric values 1/2 deliberately match the old log's CLOSED/OPEN columns.
enum LidState : uint8_t { LID_CLOSED = 1, LID_OPEN = 2 };

Preferences prefs;
RTC_DS3231 rtc;

State state = PROVISIONING;
String holdReason = "NONE";
char currentCustodian = 'A';
char senderRole = '?';
char receiverRole = '?';
String pinBuffer;
uint32_t stateDeadline = 0;

uint8_t hmacKey[32];
uint8_t credentialSalt[3][16];
uint8_t credentialHash[3][32];
const char* roles[3] = {"A", "B", "ADMIN"};
const char* demoPins[3] = {DEMO_PIN_A, DEMO_PIN_B, DEMO_PIN_ADMIN};
const char roleLetters[3] = {'A', 'B', 'M'};

uint32_t nextSeq = 1;
uint32_t bootCount = 0;
String previousHash;
bool sdHealthy = false;
bool keypadReady = false;
bool logHealthy = true;
bool rtcHealthy = true;
bool rtcLostPower = false;
uint8_t authFailures = 0;
uint32_t lockoutUntilUtc = 0;

LidState lidState = LID_OPEN;
LidState lidCandidate = LID_OPEN;
uint8_t lidCandidateCount = 0;
bool evidencePresent = false;
uint8_t evidenceMask = 0;
uint8_t evidenceCandidate = 0;
uint32_t evidenceChangedAt = 0;
uint32_t lastMotionLogMs = 0;
int lightMv = 0;
bool lightBreach = false;
bool ldrCalibrated = false;
int ldrDarkMv = -1;
int ldrBrightMv = -1;
int ldrOnMv = -1;
int ldrOffMv = -1;
int8_t ldrLightDirection = 0;
bool mpuHealthy = false;
long accelMg[3] = {0, 0, 0};
long prevAccelMg[3] = {0, 0, 0};
int16_t gyroRaw[3] = {0, 0, 0};
bool gyroHealthy = false;
int mpuDeltaMg = 0;
bool motionActive = false;
uint8_t motionCandidateCount = 0;
int bootResetReason = 0;

uint32_t lastLidPoll = 0;
uint32_t lastEvidencePoll = 0;
uint32_t lastLdrPoll = 0;
uint32_t lastAccelPoll = 0;
uint32_t lastMpuLivePrint = 0;
// Telemetry pacing + serial-command hold (see emitTelemetry / pollSerial).
uint32_t lastTelemetryMs = 0;
uint32_t lastSerialRxMs = 0;
bool telemetryHold = false;

void onMotion();
void onLightChanged(bool breach);

// Keypad: diagnostic-proven scan — drive rows LOW, read cols with pull-up
constexpr uint8_t KP_ROWS[4] = {14, 15, 16, 17};
constexpr uint8_t KP_COLS[4] = {2, 18, 21, 7};  // 4 columns for 4x4 keypad
constexpr char KP_KEYS[4][4] = {
  {'1', '2', '3', 'A'},
  {'4', '5', '6', 'B'},
  {'7', '8', '9', 'C'},
  {'*', '0', '#', 'D'}
};
char kpActiveKey = 0;
char kpCandidateKey = 0;
uint32_t kpCandidateSince = 0;
uint32_t kpLastScan = 0;
constexpr uint32_t KP_SCAN_MS = 25;
constexpr uint32_t KP_DEBOUNCE_MS = 50;

char scanKeypad() {
  char found = 0;
  for (uint8_t r = 0; r < 4; ++r) {
    digitalWrite(KP_ROWS[r], LOW);
    delayMicroseconds(200);
    for (uint8_t c = 0; c < 4; ++c) {
      if (digitalRead(KP_COLS[c]) == LOW) found = KP_KEYS[r][c];
    }
    digitalWrite(KP_ROWS[r], HIGH);
  }
  return found;
}

const char* roleString(char role) {
  if (role == 'A') return "A";
  if (role == 'B') return "B";
  if (role == 'M') return "ADMIN";
  return "UNKNOWN";
}

const char* stateString(State s) {
  switch (s) {
    case PROVISIONING: return "PROVISIONING";
    case SEALED: return "SEALED";
    case SENDER_AUTH: return "SENDER_AUTH";
    case RECEIVER_AUTH: return "RECEIVER_AUTH";
    case AUTHORIZED_SEALED: return "AUTHORIZED_SEALED";
    case AUTHORIZED_OPEN: return "AUTHORIZED_OPEN";
    case CLOSED_PENDING_CONFIRM: return "CLOSED_PENDING_CONFIRM";
    default: return "RECOVERY_HOLD";
  }
}

String u64String(uint64_t value) {
  char buffer[24];
  snprintf(buffer, sizeof(buffer), "%llu", (unsigned long long)value);
  return String(buffer);
}

String hexString(const uint8_t* data, size_t length) {
  String out;
  out.reserve(length * 2);
  char pair[3];
  for (size_t i = 0; i < length; ++i) {
    snprintf(pair, sizeof(pair), "%02x", data[i]);
    out += pair;
  }
  return out;
}

void sha256Bytes(const uint8_t* data, size_t length, uint8_t output[32]) {
  mbedtls_sha256_context ctx;
  mbedtls_sha256_init(&ctx);
  mbedtls_sha256_starts(&ctx, 0);
  mbedtls_sha256_update(&ctx, data, length);
  mbedtls_sha256_finish(&ctx, output);
  mbedtls_sha256_free(&ctx);
}

String sha256Text(const String& input) {
  uint8_t digest[32];
  sha256Bytes((const uint8_t*)input.c_str(), input.length(), digest);
  return hexString(digest, 32);
}

String hmacText(const String& entryHashHex) {
  uint8_t mac[32];
  int rc = mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256),
                           hmacKey, sizeof(hmacKey),
                           (const uint8_t*)entryHashHex.c_str(), entryHashHex.length(), mac);
  if (rc != 0) return String("0000000000000000000000000000000000000000000000000000000000000000");
  return hexString(mac, 32);
}

void randomBytes(uint8_t* output, size_t length) {
  size_t offset = 0;
  while (offset < length) {
    uint32_t value = esp_random();
    size_t take = min((size_t)4, length - offset);
    memcpy(output + offset, &value, take);
    offset += take;
  }
}

void computeCredentialHash(uint8_t index, const String& pin, uint8_t output[32]) {
  mbedtls_sha256_context ctx;
  mbedtls_sha256_init(&ctx);
  mbedtls_sha256_starts(&ctx, 0);
  mbedtls_sha256_update(&ctx, credentialSalt[index], sizeof(credentialSalt[index]));
  mbedtls_sha256_update(&ctx, (const uint8_t*)roles[index], strlen(roles[index]));
  mbedtls_sha256_update(&ctx, (const uint8_t*)"|", 1);
  mbedtls_sha256_update(&ctx, (const uint8_t*)pin.c_str(), pin.length());
  mbedtls_sha256_finish(&ctx, output);
  mbedtls_sha256_free(&ctx);
}

void provisionSecurity() {
  if (prefs.getBytesLength("hmac") != 32) {
    randomBytes(hmacKey, sizeof(hmacKey));
    prefs.putBytes("hmac", hmacKey, sizeof(hmacKey));
  } else {
    prefs.getBytes("hmac", hmacKey, sizeof(hmacKey));
  }

  const char* saltKeys[3] = {"saltA", "saltB", "saltM"};
  const char* hashKeys[3] = {"hashA", "hashB", "hashM"};
  for (uint8_t i = 0; i < 3; ++i) {
    if (prefs.getBytesLength(saltKeys[i]) != 16 || prefs.getBytesLength(hashKeys[i]) != 32) {
      randomBytes(credentialSalt[i], 16);
      computeCredentialHash(i, demoPins[i], credentialHash[i]);
      prefs.putBytes(saltKeys[i], credentialSalt[i], 16);
      prefs.putBytes(hashKeys[i], credentialHash[i], 32);
    } else {
      prefs.getBytes(saltKeys[i], credentialSalt[i], 16);
      prefs.getBytes(hashKeys[i], credentialHash[i], 32);
    }
  }
}

char authenticatePin(const String& pin) {
  if (pin.length() != 6) return '?';
  for (char c : pin) if (!isDigit(c)) return '?';
  uint8_t candidate[32];
  for (uint8_t i = 0; i < 3; ++i) {
    computeCredentialHash(i, pin, candidate);
    uint8_t difference = 0;
    for (uint8_t j = 0; j < 32; ++j) difference |= candidate[j] ^ credentialHash[i][j];
    if (difference == 0) return roleLetters[i];
  }
  return '?';
}

uint32_t utcNow() {
  DateTime now = rtc.now();
  return now.unixtime();
}

bool stableClosedAndPresent() {
  return logHealthy && lidState == LID_CLOSED && evidencePresent;
}

void enterLogFault(const String& reason) {
  logHealthy = false;
  holdReason = reason;
  prefs.putBool("fault", true);
  prefs.putString("hold", reason);   // survive reboot: a bare bool lost the cause
  state = RECOVERY_HOLD;
  Serial.println("LOG_FAULT: " + reason);
}

bool logEvent(const char* event, const char* actor, const char* custodyFrom, const char* custodyTo) {
  if (!logHealthy) return false;

  String prefix = String(nextSeq) + "," + String(bootCount) + "," +
                  u64String((uint64_t)(esp_timer_get_time() / 1000ULL)) + "," +
                  String(utcNow()) + "," + event + "," + actor + "," +
                  custodyFrom + "," + custodyTo + "," + String((int)lidState) + "," +
                  String(evidencePresent ? 1 : 0) + "," + String(lightMv) + "," +
                  String(accelMg[0]) + "," + String(accelMg[1]) + "," + String(accelMg[2]) + "," +
                  String(strcmp(event, "BOOT") == 0 ? bootResetReason : 0) + "," + previousHash;
  String entryHash = sha256Text("DFIS2|" + prefix);
  String tag = hmacText(entryHash);
  String line = prefix + "," + entryHash + "," + tag;

  File file = SD.open(LOG_PATH, FILE_APPEND);
  if (!file) {
    enterLogFault("SD_OPEN_FAILED");
    return false;
  }
  size_t written = file.print(line);
  written += file.print("\n");
  file.flush();
  file.close();
  if (written != line.length() + 1) {
    enterLogFault("SD_SHORT_WRITE");
    return false;
  }

  previousHash = entryHash;
  uint32_t committedSeq = nextSeq;
  ++nextSeq;
  // One NVS value is the atomic checkpoint: last committed sequence and its hash.
  prefs.putString("anchor", String(committedSeq) + "," + previousHash);
  // SD may be ahead after a power cut before this checkpoint; the complete chain
  // is verified and the checkpoint is rolled forward on the next boot.
  Serial.println("ANCHOR," + String(committedSeq) + "," + previousHash + "," + String(utcNow()));
  return true;
}

bool logSimple(const char* event) {
  return logEvent(event, roleString(currentCustodian), roleString(currentCustodian), roleString(currentCustodian));
}

uint8_t splitCsv18(const String& line, String output[18]) {
  int start = 0;
  for (uint8_t i = 0; i < 17; ++i) {
    int comma = line.indexOf(',', start);
    if (comma < 0) return 0;
    output[i] = line.substring(start, comma);
    start = comma + 1;
  }
  output[17] = line.substring(start);
  return 18;
}

bool verifyChainAndRollForward() {
  if (!logHealthy) return false;
  uint32_t savedLastSeq = nextSeq - 1;
  File file = SD.open(LOG_PATH, FILE_READ);
  if (!file) {
    if (savedLastSeq != 0) enterLogFault("SD_LOG_MISSING");
    return savedLastSeq == 0;
  }

  String expectedPrev = sha256Text("DFIS-26MSDFR022-GENESIS-v2");
  uint32_t expectedSeq = 1;
  uint32_t lastSeq = 0;
  String lastHash = expectedPrev;
  bool valid = true;

  while (file.available()) {
    String line = file.readStringUntil('\n');
    if (line.endsWith("\r")) line.remove(line.length() - 1);
    if (line.length() == 0) continue;
    String fields[18];
    if (splitCsv18(line, fields) != 18) { valid = false; break; }
    if ((uint32_t)fields[0].toInt() != expectedSeq || fields[15] != expectedPrev) {
      valid = false;
      break;
    }
    String prefix;
    for (uint8_t i = 0; i < 16; ++i) {
      if (i) prefix += ",";
      prefix += fields[i];
    }
    String expectedHash = sha256Text("DFIS2|" + prefix);
    if (fields[16] != expectedHash || fields[17] != hmacText(expectedHash)) {
      valid = false;
      break;
    }
    lastSeq = expectedSeq;
    lastHash = expectedHash;
    expectedPrev = expectedHash;
    ++expectedSeq;
  }

  if (file.size() > 0) {
    file.seek(file.size() - 1);
    if (file.read() != '\n') valid = false; // preserve and hold on a partial tail
  }
  file.close();

  if (!valid) {
    enterLogFault("LOG_CHAIN_INVALID");
    return false;
  }
  if (lastSeq < savedLastSeq) {
    enterLogFault("SD_BEHIND_ANCHOR");
    return false;
  }
  if (lastSeq == savedLastSeq && lastHash != previousHash) {
    enterLogFault("ANCHOR_FORK");
    return false;
  }
  if (lastSeq > 0 && (lastSeq + 1 != nextSeq || lastHash != previousHash)) {
    nextSeq = lastSeq + 1;
    previousHash = lastHash;
    prefs.putString("anchor", String(lastSeq) + "," + lastHash);
    logSimple("ANCHOR_ROLL_FORWARD");
  }
  return true;
}

void enterHold(const char* reason) {
  if (state == RECOVERY_HOLD) return;
  holdReason = reason;
  prefs.putBool("tamper", true);
  prefs.putString("hold", reason);   // persist the exact cause, not just a flag
  logSimple(reason);
  state = RECOVERY_HOLD;
}

bool i2cWrite(uint8_t address, uint8_t reg, uint8_t value) {
  Wire.beginTransmission(address);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission(true) == 0;
}

bool i2cRead(uint8_t address, uint8_t reg, uint8_t* buffer, uint8_t length) {
  Wire.beginTransmission(address);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)address, (int)length) != length) return false;
  for (uint8_t i = 0; i < length; ++i) buffer[i] = Wire.read();
  return true;
}

bool setupMpu() {
  uint8_t who = 0;
  if (!i2cRead(MPU_ADDR, MPU_REG_WHO_AM_I, &who, 1)) {
    // 0x69 requires AD0 tied to 3.3 V. Do not silently fall back to 0x68:
    // that is the DS3231 address and would create an unverifiable bus conflict.
    mpuHealthy = false;
    enterLogFault("MPU6050_NOT_AT_0x69_CHECK_AD0");
    return false;
  }
  if (who != MPU_WHO_AM_I_VALUE) {
    if (who != MPU_MEASURED_CLONE_ID) {
      mpuHealthy = false;
      enterLogFault("MPU_UNEXPECTED_WHO_AM_I");
      return false;
    }
    // Continue with the MPU6050 register map, but never record this clone as a
    // verified MPU6050. pollMpu() will still fault if acceleration reads fail.
    Serial.printf("MPU_ID_UNVERIFIED=0x%02X\n", who);
    logSimple("MPU_ID_UNVERIFIED_0x74");
  }
  i2cWrite(MPU_ADDR, MPU_REG_PWR_MGMT_1, 0x80); // device reset
  delay(100);
  i2cWrite(MPU_ADDR, MPU_REG_PWR_MGMT_1, 0x01); // PLL with X gyro reference
  delay(10);
  i2cWrite(MPU_ADDR, MPU_REG_CONFIG, 0x03);        // DLPF 42 Hz
  i2cWrite(MPU_ADDR, MPU_REG_SMPLRT_DIV, 0x09);    // 1 kHz / (1+9) = 100 Hz
  i2cWrite(MPU_ADDR, MPU_REG_ACCEL_CONFIG, 0x00);  // +/-2 g, 16384 LSB/g
  // Same register-map assumption as the diagnostics: FS_SEL=0 -> +/-250 dps.
  // Raw ticks are streamed; the 131 LSB/(deg/s) scale stays host-side/UNVERIFIED.
  i2cWrite(MPU_ADDR, MPU_REG_GYRO_CONFIG, MPU_GYRO_FS_250);
  Serial.println("MPU_GYRO_CONFIG=FS_250DPS_ASSUMED_131LSB_PER_DPS_ID_UNVERIFIED");
  delay(10);
  mpuHealthy = true;
  return true;
}

bool readMpuAccel(long out[3]) {
  uint8_t raw[6];
  if (!i2cRead(MPU_ADDR, MPU_REG_ACCEL_XOUT_H, raw, 6)) return false;
  int16_t ax = (int16_t)((raw[0] << 8) | raw[1]);
  int16_t ay = (int16_t)((raw[2] << 8) | raw[3]);
  int16_t az = (int16_t)((raw[4] << 8) | raw[5]);
  out[0] = lround(ax * 1000.0f / MPU_LSB_PER_G);
  out[1] = lround(ay * 1000.0f / MPU_LSB_PER_G);
  out[2] = lround(az * 1000.0f / MPU_LSB_PER_G);
  return true;
}

bool readMpuGyroRaw(int16_t out[3]) {
  uint8_t raw[6];
  if (!i2cRead(MPU_ADDR, MPU_REG_GYRO_XOUT_H, raw, 6)) return false;
  out[0] = (int16_t)((raw[0] << 8) | raw[1]);
  out[1] = (int16_t)((raw[2] << 8) | raw[3]);
  out[2] = (int16_t)((raw[4] << 8) | raw[5]);
  return true;
}

void pollMpu(uint32_t nowMs) {
  long sample[3];
  if (!readMpuAccel(sample)) {
    if (mpuHealthy) {
      mpuHealthy = false;
      enterLogFault("MPU6050_READ_FAILED");
    }
    return;
  }
  accelMg[0] = sample[0];
  accelMg[1] = sample[1];
  accelMg[2] = sample[2];
  gyroHealthy = readMpuGyroRaw(gyroRaw);

  if (nowMs - lastMpuLivePrint >= MPU_LIVE_PRINT_MS && !telemetryHold) {
    lastMpuLivePrint = nowMs;
    Serial.printf("MPU_ACCEL_MG=%ld,%ld,%ld UP_MS=%lu\n",
                  sample[0], sample[1], sample[2], (unsigned long)nowMs);
    if (gyroHealthy) {
      Serial.printf("MPU_GYRO_RAW=%d,%d,%d UP_MS=%lu\n",
                    gyroRaw[0], gyroRaw[1], gyroRaw[2], (unsigned long)nowMs);
    } else {
      Serial.printf("MPU_GYRO_STATUS=READ_FAILED UP_MS=%lu\n",
                    (unsigned long)nowMs);
    }
  }

  long dx = sample[0] - prevAccelMg[0];
  long dy = sample[1] - prevAccelMg[1];
  long dz = sample[2] - prevAccelMg[2];
  int64_t delta2 = (int64_t)dx * dx + (int64_t)dy * dy + (int64_t)dz * dz;
  mpuDeltaMg = (int)sqrtf((float)delta2);

  if (!motionActive) {
    if (delta2 >= (int64_t)MPU_DELTA_ON_MG * MPU_DELTA_ON_MG) {
      if (++motionCandidateCount >= MPU_CONFIRM_SAMPLES) {
        motionActive = true;
        motionCandidateCount = 0;
        onMotion();
      }
    } else {
      motionCandidateCount = 0;
    }
  } else {
    if (delta2 <= (int64_t)MPU_DELTA_OFF_MG * MPU_DELTA_OFF_MG) {
      if (++motionCandidateCount >= MPU_CONFIRM_SAMPLES) {
        motionActive = false;
        motionCandidateCount = 0;
      }
    } else {
      motionCandidateCount = 0;
    }
  }

  prevAccelMg[0] = sample[0];
  prevAccelMg[1] = sample[1];
  prevAccelMg[2] = sample[2];
}

int sampleLdrMedian() {
  int values[21];
  for (uint8_t i = 0; i < 21; ++i) {
    values[i] = analogReadMilliVolts(PIN_LDR);
    delay(5);
  }
  for (uint8_t i = 1; i < 21; ++i) {
    int key = values[i];
    int j = i - 1;
    while (j >= 0 && values[j] > key) {
      values[j + 1] = values[j];
      --j;
    }
    values[j + 1] = key;
  }
  return values[10];
}

bool applyLdrCalibration(bool persist) {
  if (ldrDarkMv < 0 || ldrBrightMv < 0) {
    ldrCalibrated = false;
    return false;
  }
  int lo = min(ldrDarkMv, ldrBrightMv);
  int hi = max(ldrDarkMv, ldrBrightMv);
  if (hi - lo < LDR_MIN_SPAN_MV) {
    ldrCalibrated = false;
    return false;
  }
  ldrLightDirection = (ldrBrightMv > ldrDarkMv) ? 1 : -1;
  ldrOnMv = lo + (hi - lo) * LDR_ON_PERCENT / 100;
  ldrOffMv = lo + (hi - lo) * LDR_OFF_PERCENT / 100;
  ldrCalibrated = true;
  if (persist) {
    prefs.putInt("ldrDark", ldrDarkMv);
    prefs.putInt("ldrBright", ldrBrightMv);
  }
  return true;
}

void loadLdrCalibration() {
  ldrDarkMv = prefs.getInt("ldrDark", -1);
  ldrBrightMv = prefs.getInt("ldrBright", -1);
  applyLdrCalibration(false);
}

void pollLight() {
  lightMv = analogReadMilliVolts(PIN_LDR);
  if (!ldrCalibrated) return;
  bool aboveOn = (ldrLightDirection > 0) ? (lightMv >= ldrOnMv) : (lightMv <= ldrOnMv);
  bool belowOff = (ldrLightDirection > 0) ? (lightMv <= ldrOffMv) : (lightMv >= ldrOffMv);
  bool next = lightBreach ? !belowOff : aboveOn;
  if (next != lightBreach) onLightChanged(next);
}

void syncNtpIfConfigured() {
  if (strlen(NTP_SSID) == 0) return;
  WiFi.mode(WIFI_STA);
  WiFi.begin(NTP_SSID, NTP_PASSWORD);
  uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 12000) delay(100);
  if (WiFi.status() == WL_CONNECTED) {
    configTime(0, 0, "pool.ntp.org", "time.google.com");
    time_t now = 0;
    start = millis();
    while (now < 1600000000 && millis() - start < 10000) {
      time(&now);
      delay(100);
    }
    if (now >= 1600000000) {
      rtc.adjust(DateTime((uint32_t)now));
      logSimple("TIME_SYNC_NTP");
    } else {
      logSimple("NTP_TIMEOUT");
    }
  } else {
    logSimple("WIFI_CONNECT_FAILED");
  }
  WiFi.mode(WIFI_OFF);
}

void onLidChanged(LidState next) {
  lidState = next;
  if (state == PROVISIONING || state == RECOVERY_HOLD) {
    logSimple("LID_STATE");
    return;
  }

  switch (state) {
    case SEALED:
      if (next != LID_CLOSED) enterHold("UNAUTHORIZED_ENCLOSURE");
      break;
    case SENDER_AUTH:
    case RECEIVER_AUTH:
      if (next != LID_CLOSED) enterHold("OPEN_DURING_AUTH");
      break;
    case AUTHORIZED_SEALED:
      if (next == LID_OPEN) {
        logEvent("LID_OPEN_AUTHORIZED", roleString(receiverRole), roleString(currentCustodian), roleString(receiverRole));
        state = AUTHORIZED_OPEN;
        stateDeadline = millis() + AUTH_WINDOW_MS;
      }
      break;
    case AUTHORIZED_OPEN:
      if (next == LID_CLOSED) {
        logEvent("LID_CLOSED_PENDING", roleString(receiverRole), roleString(currentCustodian), roleString(receiverRole));
        state = CLOSED_PENDING_CONFIRM;
        stateDeadline = millis() + AUTH_WINDOW_MS;
      }
      break;
    case CLOSED_PENDING_CONFIRM:
      if (next == LID_OPEN) enterHold("REOPEN_AFTER_CLOSE");
      break;
    default:
      break;
  }
}

uint8_t readEvidenceMask() {
  uint8_t mask = 0;
  for (uint8_t i = 0; i < 4; ++i) {
    if (digitalRead(EVIDENCE_PINS[i]) == LOW) mask |= (1U << i);
  }
  return mask;
}

void onEvidenceChanged(bool present) {
  evidencePresent = present;
  if (state == PROVISIONING || state == RECOVERY_HOLD) {
    logSimple(present ? "EVIDENCE_SEATED" : "EVIDENCE_REMOVED");
    return;
  }
  if (state == AUTHORIZED_OPEN || state == CLOSED_PENDING_CONFIRM) {
    logEvent(present ? "EVIDENCE_SEATED_AUTHORIZED" : "EVIDENCE_REMOVED_AUTHORIZED",
             roleString(receiverRole), roleString(currentCustodian), roleString(receiverRole));
  } else if (!present) {
    enterHold("EVIDENCE_REMOVED");
  } else {
    logSimple("EVIDENCE_SEATED");
  }
}

void onEvidenceMaskChanged(uint8_t mask) {
  evidenceMask = mask;
  bool full = mask == EVIDENCE_FULL_MASK;
  bool partial = mask != 0 && !full;
  if (partial) {
    // 1–3 corners is mechanically ambiguous: never silently call it evidence
    // present. Record the mask and fail closed unless an authorized opening is
    // already in progress.
    Serial.printf("EVIDENCE_PARTIAL_MASK=0x%02X\n", mask);
    if (state == PROVISIONING || state == RECOVERY_HOLD) {
      logSimple("EVIDENCE_PARTIAL_MASK");
    } else if (state == AUTHORIZED_OPEN || state == CLOSED_PENDING_CONFIRM) {
      logEvent("EVIDENCE_PARTIAL_AUTHORIZED", roleString(receiverRole),
               roleString(currentCustodian), roleString(receiverRole));
    } else {
      enterHold("EVIDENCE_PARTIAL");
    }
    evidencePresent = false;
    return;
  }
  onEvidenceChanged(full);
}

void onLightChanged(bool breach) {
  lightBreach = breach;
  if (!breach || state == RECOVERY_HOLD) return;
  if (state == PROVISIONING) { logSimple("LIGHT_BREACH"); return; }
  if (state == AUTHORIZED_OPEN || state == CLOSED_PENDING_CONFIRM) {
    logEvent("LIGHT_AUTHORIZED", roleString(receiverRole), roleString(currentCustodian), roleString(receiverRole));
  } else {
    enterHold("LIGHT_BREACH");
  }
}

void onMotion() {
  // Motion is an environmental annotation, NEVER a tamper verdict. At the 20 Hz
  // poll rate a 120 mg sample-to-sample delta is only a 0.12 * 9.81 * 0.05 =
  // 0.059 m/s velocity change, which ordinary walking/carrying exceeds, so the
  // previous enterHold("MOTION") latched false tamper on normal handling and
  // would have written misleading evidence. Lid, evidence and calibrated light
  // remain the hold triggers; acceleration is logged for later interpretation.
  // Events are also rate limited so a long journey cannot wear the SD card.
  uint32_t nowMs = millis();
  if (nowMs - lastMotionLogMs < MOTION_LOG_MIN_MS) return;
  lastMotionLogMs = nowMs;
  if (state == AUTHORIZED_OPEN || state == CLOSED_PENDING_CONFIRM) {
    logEvent("MOTION_AUTHORIZED", roleString(receiverRole), roleString(currentCustodian), roleString(receiverRole));
  } else {
    logSimple("MOTION");
  }
}

LidState readLid() {
  // A closed reed shorts the pin to GND; the external/internal pull-up makes an
  // open reed read HIGH. This is a single unsupervised contact by design.
  return digitalRead(PIN_REED) == LOW ? LID_CLOSED : LID_OPEN;
}

void pollSensors() {
  uint32_t nowMs = millis();

  if (nowMs - lastLidPoll >= LID_POLL_MS) {
    lastLidPoll = nowMs;
    LidState candidate = readLid();
    if (candidate == lidCandidate) {
      if (lidCandidateCount < 255) ++lidCandidateCount;
    } else {
      lidCandidate = candidate;
      lidCandidateCount = 1;
    }
    if (lidCandidateCount >= LID_CONFIRM_SAMPLES && lidCandidate != lidState) {
      onLidChanged(lidCandidate);
    }
  }

  if (nowMs - lastEvidencePoll >= EVIDENCE_POLL_MS) {
    lastEvidencePoll = nowMs;
    uint8_t candidate = readEvidenceMask();
    if (candidate != evidenceCandidate) {
      evidenceCandidate = candidate;
      evidenceChangedAt = nowMs;
    } else if (candidate != evidenceMask && nowMs - evidenceChangedAt >= EVIDENCE_CONFIRM_MS) {
      onEvidenceMaskChanged(candidate);
    }
  }

  if (nowMs - lastLdrPoll >= LDR_POLL_MS) {
    lastLdrPoll = nowMs;
    pollLight();
  }

  if (nowMs - lastAccelPoll >= MPU_POLL_MS) {
    lastAccelPoll = nowMs;
    pollMpu(nowMs);
  }
}

bool timeIsValid() {
  return rtcHealthy && utcNow() >= 1600000000;
}

bool lockoutActive() {
  if (lockoutUntilUtc == 0) return false;
  if (lockoutUntilUtc == 1) {
    // A lockout created without valid RTC time remains pending until time is set.
    if (timeIsValid()) {
      lockoutUntilUtc = utcNow() + LOCKOUT_SECONDS;
      prefs.putUInt("lock", lockoutUntilUtc);
    }
    return true;
  }
  if (!timeIsValid()) return true; // fail closed; never treat 1970 as lockout expiry
  if (utcNow() >= lockoutUntilUtc) {
    lockoutUntilUtc = 0;
    prefs.putUInt("lock", 0);
    return false;
  }
  return true;
}

void resetAuthFailures() {
  authFailures = 0;
  prefs.putUChar("fails", 0);
}

void authFailure(State destination = SEALED) {
  ++authFailures;
  prefs.putUChar("fails", authFailures);
  logEvent("AUTH_FAIL", "UNKNOWN", roleString(currentCustodian), roleString(currentCustodian));
  pinBuffer = "";
  if (authFailures >= MAX_AUTH_FAILURES) {
    lockoutUntilUtc = timeIsValid() ? utcNow() + LOCKOUT_SECONDS : 1;
    prefs.putUInt("lock", lockoutUntilUtc);
    logSimple("LOCKOUT_START");
    resetAuthFailures();
  }
  state = destination;
}

void startHandover() {
  if (!stableClosedAndPresent()) { enterHold("HANDOVER_BLOCKED_UNSTABLE"); return; }
  if (lockoutActive()) { logSimple("LOCKOUT_ACTIVE"); return; }
  senderRole = receiverRole = '?';
  pinBuffer = "";
  state = SENDER_AUTH;
  stateDeadline = millis() + AUTH_WINDOW_MS;
  logSimple("HANDOVER_BEGIN");
}

void confirmCustody() {
  if (!stableClosedAndPresent()) { enterHold("CONFIRM_UNSTABLE"); return; }
  if (!logEvent("CUSTODY_COMMIT", roleString(receiverRole), roleString(currentCustodian), roleString(receiverRole))) return;
  currentCustodian = receiverRole;
  prefs.putChar("cust", currentCustodian);
  logSimple("SEALED");
  state = SEALED;
  pinBuffer = "";
}

void submitPin() {
  char role = authenticatePin(pinBuffer);
  pinBuffer = "";

  if (state == PROVISIONING) {
    if (lockoutActive()) { logSimple("LOCKOUT_ACTIVE"); return; }
    if (role == 'M' && stableClosedAndPresent()) {
      currentCustodian = 'A';
      prefs.putChar("cust", currentCustodian);
      prefs.putBool("armed", true);
      logEvent("ARMED", "ADMIN", "NONE", "A");
      state = SEALED;
      resetAuthFailures();
    } else if (role != 'M') {
      authFailure(PROVISIONING);
    } else {
      logSimple("PROVISIONING_REJECTED");
    }
    return;
  }

  if (state == RECOVERY_HOLD) {
    if (lockoutActive()) { logSimple("LOCKOUT_ACTIVE"); return; }
    if (role == 'M' && stableClosedAndPresent()) {
      prefs.putBool("tamper", false);
      prefs.putBool("fault", false);
      logEvent("ADMIN_ACK", "ADMIN", roleString(currentCustodian), roleString(currentCustodian));
      holdReason = "NONE";
      prefs.putString("hold", "");
      state = SEALED;
      resetAuthFailures();
    } else if (role != 'M') {
      authFailure(RECOVERY_HOLD);
    } else {
      logSimple("ADMIN_ACK_REJECTED");
    }
    return;
  }

  if (lockoutActive()) { logSimple("LOCKOUT_ACTIVE"); state = SEALED; return; }

  if (state == SENDER_AUTH) {
    if (role == currentCustodian && (role == 'A' || role == 'B')) {
      senderRole = role;
      resetAuthFailures();
      logEvent("SENDER_VERIFIED", roleString(senderRole), roleString(currentCustodian), roleString(currentCustodian));
      state = RECEIVER_AUTH;
      stateDeadline = millis() + AUTH_WINDOW_MS;
    } else {
      authFailure();
    }
  } else if (state == RECEIVER_AUTH) {
    if ((role == 'A' || role == 'B') && role != senderRole) {
      receiverRole = role;
      resetAuthFailures();
      if (logEvent("TRANSFER_AUTHORIZED", roleString(receiverRole), roleString(currentCustodian), roleString(receiverRole))) {
        state = AUTHORIZED_SEALED;
        stateDeadline = millis() + AUTH_WINDOW_MS;
      }
    } else {
      authFailure();
    }
  }
}

// One shared path for physical keypad presses and bench KEY <char> injections,
// so the web portal can exercise the exact same custody state machine.
void handleKey(char key) {
  if (key >= '0' && key <= '9') {
    if ((state == PROVISIONING || state == SENDER_AUTH || state == RECEIVER_AUTH || state == RECOVERY_HOLD) && pinBuffer.length() < 6) {
      pinBuffer += key;
    }
    return;
  }
  if (key == '#') {
    if (state == CLOSED_PENDING_CONFIRM) confirmCustody();
    else submitPin();
    return;
  }
  if (key == '*') {
    if (state == SEALED) startHandover();
    else if (state == SENDER_AUTH || state == RECEIVER_AUTH || state == AUTHORIZED_SEALED) {
      logSimple("TRANSFER_CANCEL");
      state = SEALED;
      pinBuffer = "";
    } else {
      pinBuffer = "";
    }
  }
}

void pollKeypad() {
  uint32_t nowMs = millis();
  if (nowMs - kpLastScan < KP_SCAN_MS) return;
  kpLastScan = nowMs;

  char reading = scanKeypad();
  if (reading != kpCandidateKey) {
    kpCandidateKey = reading;
    kpCandidateSince = nowMs;
  }
  if (kpCandidateKey != kpActiveKey && nowMs - kpCandidateSince >= KP_DEBOUNCE_MS) {
    kpActiveKey = kpCandidateKey;
    if (kpActiveKey) {
      keypadReady = true;
      Serial.printf("KEY_DOWN=%c\n", kpActiveKey);
      handleKey(kpActiveKey);
    } else {
      Serial.println("KEY_UP");
    }
  }
}

void pollTimeouts() {
  if (stateDeadline == 0 || (long)(millis() - stateDeadline) < 0) return;
  stateDeadline = 0;
  if (state == SENDER_AUTH || state == RECEIVER_AUTH || state == AUTHORIZED_SEALED) {
    logSimple("AUTH_OR_TRANSFER_TIMEOUT");
    state = SEALED;
    pinBuffer = "";
  } else if (state == AUTHORIZED_OPEN || state == CLOSED_PENDING_CONFIRM) {
    enterHold("TRANSFER_INCOMPLETE");
  }
}

void updateIndicators() {
  bool hold = state == RECOVERY_HOLD;
  digitalWrite(PIN_RED_LED, hold ? HIGH : LOW);
  digitalWrite(PIN_GREEN_LED, (state == SEALED || state == AUTHORIZED_SEALED || state == AUTHORIZED_OPEN || state == CLOSED_PENDING_CONFIRM) ? HIGH : LOW);
  if (ENABLE_BUZZER) digitalWrite(PIN_BUZZER, hold ? HIGH : LOW);
}

// ------------------------- dashboard telemetry -------------------------------
// The host dashboard (dashboard.py) fuses these lines into the browser UI.
// Emitted every TELEMETRY_MS; formats match dashboard.parse_line().
constexpr uint32_t TELEMETRY_MS = 500;
// While the host sends a serial command, routine telemetry/MPU prints are held
// for TELEMETRY_HOLD_MS so the command reply arrives as a clean block.
constexpr uint32_t TELEMETRY_HOLD_MS = 1500;

bool greenLedActive() {
  return state == SEALED || state == AUTHORIZED_SEALED ||
         state == AUTHORIZED_OPEN || state == CLOSED_PENDING_CONFIRM;
}

bool redLedActive() { return state == RECOVERY_HOLD; }

void emitTelemetry(uint32_t nowMs) {
  if (telemetryHold) {
    if (nowMs - lastSerialRxMs >= TELEMETRY_HOLD_MS) telemetryHold = false;
    return;
  }
  if (nowMs - lastTelemetryMs < TELEMETRY_MS) return;
  lastTelemetryMs = nowMs;

  const char* reedStr = (lidState == LID_CLOSED) ? "CLOSED" : "OPEN";
  const char* motionCls = (mpuDeltaMg >= 500) ? "IMPACT_POSSIBLE"
                          : (mpuDeltaMg >= 120) ? "HANDLED" : "STABLE";
  int span = (ldrDarkMv < 0 || ldrBrightMv < 0) ? 0 : abs(ldrBrightMv - ldrDarkMv);
  const char* lightStr = !ldrCalibrated ? "UNCAL" : (lightBreach ? "BREACH" : "OK");
  const char* rtcStr = !rtcHealthy ? "NO_ACK" : (rtcLostPower ? "LOST_POWER" : "TICKING");

  uint32_t windowRemainS = 0;
  if (stateDeadline != 0 &&
      (state == SENDER_AUTH || state == RECEIVER_AUTH || state == AUTHORIZED_SEALED ||
       state == AUTHORIZED_OPEN || state == CLOSED_PENDING_CONFIRM)) {
    windowRemainS = (stateDeadline > nowMs) ? (stateDeadline - nowMs + 999) / 1000 : 0;
  }
  uint32_t lockoutRemainS = 0;
  if (lockoutUntilUtc == 1) {
    lockoutRemainS = 1;  // pending valid time; still fail-closed
  } else if (lockoutUntilUtc > 1 && timeIsValid()) {
    uint32_t nowU = utcNow();
    lockoutRemainS = (lockoutUntilUtc > nowU) ? (lockoutUntilUtc - nowU) : 0;
  }
  Serial.printf("STAGE=%s HOLD=%s CUSTODIAN=%c SEQ=%lu FAILS=%u LOCKOUT_S=%lu "
                "WINDOW_S=%lu LID=%d EVIDENCE=%d\n",
                stateString(state), holdReason.c_str(), currentCustodian,
                (unsigned long)nextSeq, (unsigned)authFailures,
                (unsigned long)lockoutRemainS, (unsigned long)windowRemainS,
                (int)lidState, evidencePresent ? 1 : 0);
  Serial.printf("REED=%s LID=%d\n", reedStr, (int)lidState);
  Serial.printf("CHAIN=%s SD=%s\n", logHealthy ? "OK" : "FAULT",
                sdHealthy ? "OK" : "FAULT");
  Serial.printf("MOTION_CLASS=%s DELTA_MG=%d\n", motionCls, mpuDeltaMg);
  Serial.printf("LDR_MV=%d SPAN=%d LIGHT=%s\n", lightMv, span, lightStr);
  Serial.printf("SWITCH_MASK=%d%d%d%d SW1=%d SW2=%d SW3=%d SW4=%d\n",
                (evidenceMask >> 3) & 1, (evidenceMask >> 2) & 1,
                (evidenceMask >> 1) & 1, evidenceMask & 1,
                (evidenceMask >> 3) & 1, (evidenceMask >> 2) & 1,
                (evidenceMask >> 1) & 1, evidenceMask & 1);
  Serial.printf("LEDS GREEN=%d RED=%d\n", greenLedActive() ? 1 : 0,
                redLedActive() ? 1 : 0);
  Serial.printf("RTC_STATUS=%s VALID=%d\n", rtcStr, timeIsValid() ? 1 : 0);
  if (rtcHealthy && timeIsValid()) {
    DateTime now = rtc.now();
    Serial.printf("CUSTODY_RTC_TIME=%04u-%02u-%02u %02u:%02u:%02u VALID=1 MOTION=%s "
                  "LIGHT=%s REED=%s CHAIN=%s MASK=%d%d%d%d DELTA_MG=%d\n",
                  (unsigned)now.year(), (unsigned)now.month(), (unsigned)now.day(),
                  (unsigned)now.hour(), (unsigned)now.minute(), (unsigned)now.second(),
                  motionCls, lightStr, reedStr, logHealthy ? "OK" : "FAULT",
                  (evidenceMask >> 3) & 1, (evidenceMask >> 2) & 1,
                  (evidenceMask >> 1) & 1, evidenceMask & 1, mpuDeltaMg);
  }
}

void printI2cScan() {
  Serial.println("I2C_SCAN_BEGIN");
  uint8_t found = 0;
  for (uint8_t address = 1; address < 127; address++) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      Serial.printf("I2C_DEVICE=0x%02X\n", address);
      found++;
    }
  }
  Serial.printf("I2C_SCAN_END COUNT=%u\n", found);
}

void printPinDiagnostics() {
  int ldrMv = analogReadMilliVolts(PIN_LDR);
  int reedRaw = digitalRead(PIN_REED);
  uint8_t mask = readEvidenceMask();
  Serial.printf(
      "PINS REED_RAW=%d LID=%d LDR_MV=%d LDR_CAL=%d LDR_DIR=%d "
      "EVIDENCE_MASK=0x%02X SW1=%d SW2=%d SW3=%d SW4=%d "
      "MPU_OK=%d MPU_MG=%ld,%ld,%ld MPU_DELTA_MG=%d RTC_OK=%d LOG=%s\n",
      reedRaw, (int)readLid(), ldrMv, ldrCalibrated ? 1 : 0, ldrLightDirection,
      mask, (mask >> 3) & 1, (mask >> 2) & 1, (mask >> 1) & 1, mask & 1,
      mpuHealthy ? 1 : 0, accelMg[0], accelMg[1], accelMg[2], mpuDeltaMg,
      rtcHealthy ? 1 : 0, logHealthy ? "OK" : "FAULT");
}

void pollSerial() {
  if (!Serial.available()) return;
  String command = Serial.readStringUntil('\n');
  command.trim();
  if (command.length() > 0) {
    lastSerialRxMs = millis();
    telemetryHold = true;
  }
  if (command.startsWith("TIME ")) {
    uint32_t epoch = (uint32_t)command.substring(5).toInt();
    if (epoch > 1600000000) {
      rtc.adjust(DateTime(epoch));
      logSimple("TIME_SET_SERIAL");
    }
  } else if (command == "STATUS") {
    Serial.printf("STATE=%s HOLD=%s CUSTODIAN=%c SEQ=%lu LID=%d EVIDENCE=%d MASK=0x%02X LIGHT=%d LDR_CAL=%d LOG=%s\n",
                  stateString(state), holdReason.c_str(), currentCustodian, (unsigned long)nextSeq,
                  (int)lidState, evidencePresent, evidenceMask, lightMv, ldrCalibrated ? 1 : 0,
                  logHealthy ? "OK" : "FAULT");
  } else if (command == "PINS") {
    printPinDiagnostics();
  } else if (command == "MPU") {
    Serial.printf("MPU_OK=%d MG=%ld,%ld,%ld DELTA_MG=%d THRESH_ON=%d THRESH_OFF=%d\n",
                  mpuHealthy ? 1 : 0, accelMg[0], accelMg[1], accelMg[2], mpuDeltaMg,
                  MPU_DELTA_ON_MG, MPU_DELTA_OFF_MG);
  } else if (command == "LDR DARK") {
    ldrDarkMv = sampleLdrMedian();
    applyLdrCalibration(true);
    Serial.printf("LDR_DARK_MV=%d SPAN=%d CAL=%d ON=%d OFF=%d DIR=%d\n",
                  ldrDarkMv, ldrBrightMv < 0 ? -1 : abs(ldrBrightMv - ldrDarkMv),
                  ldrCalibrated ? 1 : 0, ldrOnMv, ldrOffMv, ldrLightDirection);
  } else if (command == "LDR LIGHT") {
    ldrBrightMv = sampleLdrMedian();
    applyLdrCalibration(true);
    Serial.printf("LDR_LIGHT_MV=%d SPAN=%d CAL=%d ON=%d OFF=%d DIR=%d\n",
                  ldrBrightMv, ldrDarkMv < 0 ? -1 : abs(ldrBrightMv - ldrDarkMv),
                  ldrCalibrated ? 1 : 0, ldrOnMv, ldrOffMv, ldrLightDirection);
  } else if (command == "LDR APPLY") {
    bool ok = applyLdrCalibration(true);
    Serial.printf("LDR_APPLY=%s DARK=%d LIGHT=%d SPAN=%d ON=%d OFF=%d DIR=%d\n",
                  ok ? "PASS" : "REJECTED", ldrDarkMv, ldrBrightMv,
                  (ldrDarkMv < 0 || ldrBrightMv < 0) ? -1 : abs(ldrBrightMv - ldrDarkMv),
                  ldrOnMv, ldrOffMv, ldrLightDirection);
  } else if (command == "LDR STATUS") {
    Serial.printf("LDR_MV=%lu DARK=%d LIGHT=%d SPAN=%d CAL=%d ON=%d OFF=%d DIR=%d\n",
                  (unsigned long)analogReadMilliVolts(PIN_LDR), ldrDarkMv, ldrBrightMv,
                  (ldrDarkMv < 0 || ldrBrightMv < 0) ? -1 : abs(ldrBrightMv - ldrDarkMv),
                  ldrCalibrated ? 1 : 0, ldrOnMv, ldrOffMv, ldrLightDirection);
  } else if (command == "I2CSCAN") {
    printI2cScan();
  } else if (command == "HEALTH") {
    uint8_t mask = readEvidenceMask();
    Serial.printf("HEALTH REED=%d LDR_MV=%lu LDR_CAL=%d RTC=%d MPU=%d SD=%d KEYPAD=%d EVIDENCE_MASK=0x%02X LOG=%s\n",
                  (int)readLid(), (unsigned long)analogReadMilliVolts(PIN_LDR),
                  ldrCalibrated ? 1 : 0, rtcHealthy ? 1 : 0, mpuHealthy ? 1 : 0,
                  sdHealthy ? 1 : 0, keypadReady ? 1 : 0, mask,
                  logHealthy ? "OK" : "FAULT");
  } else if (command.startsWith("KEY ")) {
    // Bench/demo convenience: inject one keypress through the SAME handler as a
    // physical press. The host console must be locally connected anyway; the
    // physical keypad stays the primary operator interface.
    String k = command.substring(4);
    k.trim();
    if (k.length() == 1) {
      char c = k.charAt(0);
      if ((c >= '0' && c <= '9') || c == '*' || c == '#' || (c >= 'A' && c <= 'D')) {
        Serial.printf("KEY_INJECT=%c\n", c);
        handleKey(c);
      } else {
        Serial.println("KEY_REJECTED=unsupported");
      }
    } else {
      Serial.println("KEY_REJECTED=length");
    }
  } else if (command == "ANCHORJSON") {
    Serial.println("{\"seq\":" + String(nextSeq - 1) + ",\"entry_hash\":\"" + previousHash + "\"}");
  } else if (command == "EXPORT") {
    File file = SD.open(LOG_PATH, FILE_READ);
    if (!file) { Serial.println("EXPORT_FAILED"); return; }
    while (file.available()) Serial.write(file.read());
    file.close();
  } else if (command == "KPTEST") {
    Serial.println("KPTEST: driving each row LOW, reading cols...");
    for (uint8_t r = 0; r < 4; ++r) {
      digitalWrite(KP_ROWS[r], LOW);
      delayMicroseconds(200);
      Serial.print("  Row ");
      Serial.print(r);
      Serial.print(" (GPIO");
      Serial.print(KP_ROWS[r]);
      Serial.print("): ");
      for (uint8_t c = 0; c < 4; ++c) {
        int val = digitalRead(KP_COLS[c]);
        Serial.print(" C");
        Serial.print(c);
        Serial.print("(GPIO");
        Serial.print(KP_COLS[c]);
        Serial.print(")=");
        Serial.print(val);
        Serial.print(" ");
      }
      Serial.println();
      digitalWrite(KP_ROWS[r], HIGH);
    }
  } else if (command == "KPTEST2") {
    Serial.println("KPTEST2: transpose — drive cols LOW, read rows...");
    for (uint8_t c = 0; c < 4; ++c) {
      pinMode(KP_COLS[c], OUTPUT);
      digitalWrite(KP_COLS[c], LOW);
      delayMicroseconds(200);
      Serial.print("  Col ");
      Serial.print(c);
      Serial.print(" (GPIO");
      Serial.print(KP_COLS[c]);
      Serial.print("): ");
      for (uint8_t r = 0; r < 4; ++r) {
        int val = digitalRead(KP_ROWS[r]);
        Serial.print(" R");
        Serial.print(r);
        Serial.print("(GPIO");
        Serial.print(KP_ROWS[r]);
        Serial.print(")=");
        Serial.print(val);
        Serial.print(" ");
      }
      Serial.println();
      pinMode(KP_COLS[c], INPUT_PULLUP);
    }
  } else if (command == "KPTEST3") {
    Serial.println("KPTEST3: monitoring all 8 keypad GPIOs as INPUT_PULLUP...");
    Serial.println("Press keys on the keypad. Any pin going LOW will be reported.");
    Serial.println("Send any character to stop.");
    // Temporarily set all 8 pins as INPUT_PULLUP
    uint8_t allPins[8] = {14, 15, 16, 17, 2, 18, 21, 7};
    for (uint8_t p : allPins) pinMode(p, INPUT_PULLUP);
    uint32_t lastPrint = 0;
    while (!Serial.available()) {
      uint32_t now = millis();
      for (uint8_t p : allPins) {
        if (digitalRead(p) == LOW) {
          Serial.print("GPIO ");
          Serial.print(p);
          Serial.println(" = LOW (key pressed!)");
          delay(200); // debounce
        }
      }
      if (now - lastPrint >= 2000) {
        Serial.print("."); // heartbeat
        lastPrint = now;
      }
      delay(10);
    }
    // Restore keypad pin modes
    for (uint8_t c : KP_COLS) pinMode(c, INPUT_PULLUP);
    for (uint8_t r : KP_ROWS) { pinMode(r, OUTPUT); digitalWrite(r, HIGH); }
    Serial.readString(); // consume the stop character
    Serial.println("\nKPTEST3 stopped. Keypad modes restored.");
  } else if (command == "KPTEST4") {
    Serial.println("KPTEST4: diagnostic style - drive rows LOW, read cols (like stage06)...");
    Serial.println("Press keys. Send any char to stop.");
    // Drive rows as OUTPUT HIGH (idle), cols as INPUT_PULLUP
    for (uint8_t r : KP_ROWS) { pinMode(r, OUTPUT); digitalWrite(r, HIGH); }
    for (uint8_t c : KP_COLS) pinMode(c, INPUT_PULLUP);
    uint32_t lastPrint = 0;
    while (!Serial.available()) {
      for (uint8_t r = 0; r < 4; ++r) {
        digitalWrite(KP_ROWS[r], LOW);
        delayMicroseconds(200);
        for (uint8_t c = 0; c < 4; ++c) {
          if (digitalRead(KP_COLS[c]) == LOW) {
            Serial.print("KEY: Row ");
            Serial.print(r);
            Serial.print("(GPIO");
            Serial.print(KP_ROWS[r]);
            Serial.print(") + Col ");
            Serial.print(c);
            Serial.print("(GPIO");
            Serial.print(KP_COLS[c]);
            Serial.println(") pressed!");
            delay(200); // debounce
          }
        }
        digitalWrite(KP_ROWS[r], HIGH);
      }
      if (millis() - lastPrint >= 2000) {
        Serial.print(".");
        lastPrint = millis();
      }
      delay(10);
    }
    Serial.readString();
    Serial.println("\nKPTEST4 stopped.");
  } else if (command == "KPTEST5") {
    Serial.println("KPTEST5: transpose - drive cols LOW, read rows...");
    Serial.println("Press keys. Send any char to stop.");
    for (uint8_t c : KP_COLS) pinMode(c, OUTPUT);
    for (uint8_t r : KP_ROWS) pinMode(r, INPUT_PULLUP);
    uint32_t lastPrint = 0;
    while (!Serial.available()) {
      for (uint8_t c = 0; c < 4; ++c) {
        digitalWrite(KP_COLS[c], LOW);
        delayMicroseconds(200);
        for (uint8_t r = 0; r < 4; ++r) {
          if (digitalRead(KP_ROWS[r]) == LOW) {
            Serial.print("KEY: Col ");
            Serial.print(c);
            Serial.print("(GPIO");
            Serial.print(KP_COLS[c]);
            Serial.print(") + Row ");
            Serial.print(r);
            Serial.print("(GPIO");
            Serial.print(KP_ROWS[r]);
            Serial.println(") pressed!");
            delay(200);
          }
        }
        digitalWrite(KP_COLS[c], HIGH);
      }
      if (millis() - lastPrint >= 2000) {
        Serial.print(".");
        lastPrint = millis();
      }
      delay(10);
    }
    Serial.readString();
    Serial.println("\nKPTEST5 stopped.");
  }
}

void setup() {
  Serial.begin(115200);
  Serial.println("BOOT_HELLO 26MSDFR022");
  Serial.printf("CHIP_REV=%u RESET=%d\n", (unsigned)ESP.getChipRevision(), (int)esp_reset_reason());
  Serial.flush();
  delay(500);
  pinMode(PIN_RED_LED, OUTPUT);
  pinMode(PIN_GREEN_LED, OUTPUT);
  if (ENABLE_BUZZER) pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_REED, INPUT_PULLUP);
  for (uint8_t pin : EVIDENCE_PINS) pinMode(pin, INPUT_PULLUP);
  // Keypad: diagnostic scan — cols INPUT_PULLUP, rows OUTPUT HIGH
  for (uint8_t c : KP_COLS) pinMode(c, INPUT_PULLUP);
  for (uint8_t r : KP_ROWS) { pinMode(r, OUTPUT); digitalWrite(r, HIGH); }
  analogReadResolution(12);

  prefs.begin("custody", false);
  provisionSecurity();
  currentCustodian = prefs.getChar("cust", 'A');
  authFailures = prefs.getUChar("fails", 0);
  lockoutUntilUtc = prefs.getUInt("lock", 0);
  bootCount = prefs.getUInt("boot", 0) + 1;
  prefs.putUInt("boot", bootCount);
  bootResetReason = (int)esp_reset_reason();

  Wire.begin(PIN_SDA, PIN_SCL);
  rtcHealthy = rtc.begin();
  rtcLostPower = rtcHealthy && rtc.lostPower();
  previousHash = sha256Text("DFIS-26MSDFR022-GENESIS-v2");
  String savedAnchor = prefs.getString("anchor", "");
  int comma = savedAnchor.indexOf(',');
  if (comma > 0) {
    uint32_t savedSeq = (uint32_t)savedAnchor.substring(0, comma).toInt();
    String savedHash = savedAnchor.substring(comma + 1);
    if (savedSeq > 0 && savedHash.length() == 64) {
      nextSeq = savedSeq + 1;
      previousHash = savedHash;
    }
  }

  SPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  sdHealthy = SD.begin(PIN_SD_CS);
  if (!sdHealthy) enterLogFault("SD_BEGIN_FAILED");
  if (!rtcHealthy) enterLogFault("RTC_NOT_FOUND");
  if (rtcHealthy && rtc.lostPower()) logSimple("RTC_LOST_POWER");

  evidenceMask = readEvidenceMask();
  evidenceCandidate = evidenceMask;
  evidencePresent = evidenceMask == EVIDENCE_FULL_MASK;
  lidState = readLid();
  lidCandidate = lidState;
  lightMv = analogReadMilliVolts(PIN_LDR);
  loadLdrCalibration();

  verifyChainAndRollForward();
  syncNtpIfConfigured();
  // BOOT is written BEFORE setupMpu(): enterLogFault() clears logHealthy, so a
  // missing MPU6050 previously suppressed the boot record entirely, destroying
  // exactly the evidence needed to diagnose the fault.
  logSimple("BOOT");
  setupMpu();
  if (mpuHealthy && readMpuAccel(prevAccelMg)) {
    accelMg[0] = prevAccelMg[0];
    accelMg[1] = prevAccelMg[1];
    accelMg[2] = prevAccelMg[2];
  }
  if (!ldrCalibrated) logSimple("LDR_UNCALIBRATED");
  if (evidenceMask != 0 && evidenceMask != EVIDENCE_FULL_MASK) {
    logSimple("EVIDENCE_PARTIAL_MASK");
  }

  bool tamper = prefs.getBool("tamper", false);
  bool fault = prefs.getBool("fault", false);
  bool armed = prefs.getBool("armed", false);
  if (!logHealthy || tamper || fault) {
    // Keep a specific fault raised during this boot (e.g. SD_BEGIN_FAILED);
    // otherwise restore the persisted cause instead of a generic label.
    if (holdReason == "NONE" || holdReason.length() == 0) {
      String savedHold = prefs.getString("hold", "");
      holdReason = savedHold.length() ? savedHold
                   : (!logHealthy ? "LOG_FAULT" : (tamper ? "TAMPER_LATCHED" : "PRIOR_LOG_FAULT"));
    }
    state = RECOVERY_HOLD;
  } else {
    state = armed ? SEALED : PROVISIONING;
  }
  if (state == SEALED && !stableClosedAndPresent()) enterHold("BOOT_UNSEALED");
  updateIndicators();
}

void loop() {
  pollSensors();
  pollKeypad();
  pollTimeouts();
  pollSerial();
  updateIndicators();
  emitTelemetry(millis());
  delay(2);
}
