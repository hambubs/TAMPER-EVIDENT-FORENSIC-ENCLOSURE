// STAGE 08 cumulative: RTC + MPU + LDR + reed + switches + keypad + LEDs stay
// active and the microSD append/read-back test is added.
// Identify SD VCC BEFORE powering: 5 V only for regulated/level-shifted modules.
#include "stage_components.h"
#include <SPI.h>
#include <SD.h>

constexpr uint8_t ROWS[4] = {14, 15, 16, 17};
constexpr uint8_t COLS[3] = {2, 18, 21};
constexpr char KEYS[4][3] = {
  {'1', '2', '3'}, {'4', '5', '6'}, {'7', '8', '9'}, {'*', '0', '#'}
};
constexpr uint32_t MOTION_SAMPLE_MS = 50;
constexpr int HANDLING_DELTA_MG = 120;
constexpr int IMPACT_DELTA_MG = 500;
constexpr uint32_t RTC_INTERVAL_MS = 2000;
constexpr uint32_t LDR_INTERVAL_MS = 250;
constexpr uint32_t KEY_SCAN_MS = 25;

bool mpuOk = false;
bool rtcOk = false;
bool sdOk = false;
uint8_t identity = 0;
long prevX = 0, prevY = 0, prevZ = 0;
int deltaMg = 0;
const char* motionClass = "UNKNOWN";
const char* previousClass = "UNKNOWN";
LdrState ldr;
const char* lightState = "UNKNOWN";
bool reedStable = true;
bool chainStable = true;
char activeKey = 0;
char candidateKey = 0;
bool green = false;
bool red = false;
uint32_t candidateSince = 0;
uint32_t lastSample = 0;
uint32_t lastAccelPrint = 0;
uint32_t lastRtc = 0;
uint32_t lastLdr = 0;
uint32_t lastKeyScan = 0;
uint32_t lastBeat = 0;

void classifyMotion() {
  if (deltaMg >= IMPACT_DELTA_MG) motionClass = "IMPACT_POSSIBLE";
  else if (deltaMg >= HANDLING_DELTA_MG) motionClass = "HANDLED";
  else motionClass = "STABLE";
  if (strcmp(motionClass, previousClass) != 0) {
    Serial.printf("MOTION_CLASS=%s DELTA_MG=%d MPU=%d RTC=%d\n",
                  motionClass, deltaMg, mpuOk, rtcOk);
    previousClass = motionClass;
  }
}

void printRtc() {
  uint8_t data[7];
  if (!rtcRead(data)) {
    rtcOk = false;
    Serial.println("RTC_STATUS=READ_FAILED; custody timeline unavailable");
    return;
  }
  Serial.printf("CUSTODY_RTC_TIME=20%02u-%02u-%02u %02u:%02u:%02u VALID=%d MOTION=%s LIGHT=%s REED=%s CHAIN=%s KEY=%c LEDS=%d,%d SD=%d\n",
                fromBcd(data[6]), fromBcd(data[5] & 0x1F),
                fromBcd(data[4] & 0x3F), fromBcd(data[2] & 0x3F),
                fromBcd(data[1] & 0x7F), fromBcd(data[0] & 0x7F),
                rtcValid(data), motionClass, lightState,
                reedStable ? "OPEN" : "CLOSED",
                chainStable ? "OPEN" : "CLOSED",
                activeKey ? activeKey : '-', green, red, sdOk);
}

void testSd() {
  SPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  if (!SD.begin(PIN_SD_CS)) {
    Serial.println("SD_STATUS=BEGIN_FAILED; verify VCC choice, wiring, card and FAT32");
    return;
  }
  Serial.printf("SD_CARD_SIZE_MB=%llu\n",
                static_cast<unsigned long long>(SD.cardSize() / (1024 * 1024)));
  File out = SD.open("/diag.txt", FILE_APPEND);
  if (!out) {
    Serial.println("SD_STATUS=OPEN_FOR_APPEND_FAILED");
    return;
  }
  String record = "stage08_ms=" + String(millis());
  size_t written = out.println(record);
  out.flush();
  out.close();
  if (written != record.length() + 1) {
    Serial.println("SD_STATUS=SHORT_WRITE");
    return;
  }
  File in = SD.open("/diag.txt", FILE_READ);
  if (!in) {
    Serial.println("SD_STATUS=READ_BACK_OPEN_FAILED");
    return;
  }
  String lastLine;
  while (in.available()) {
    String line = in.readStringUntil('\n');
    line.trim();
    if (line.length()) lastLine = line;
  }
  in.close();
  Serial.printf("SD_READ_BACK_LAST=%s\n", lastLine.c_str());
  if (lastLine == record) {
    Serial.println("SD_STATUS=WRITE_READ_OK");
    sdOk = true;
  } else {
    Serial.println("SD_STATUS=READ_BACK_MISMATCH");
  }
}

char scanKeypad() {
  char found = 0;
  for (uint8_t r = 0; r < 4; ++r) {
    digitalWrite(ROWS[r], LOW);
    delayMicroseconds(200);
    for (uint8_t c = 0; c < 3; ++c) {
      if (digitalRead(COLS[c]) == LOW) found = KEYS[r][c];
    }
    digitalWrite(ROWS[r], HIGH);
  }
  return found;
}

void applyLeds() {
  digitalWrite(PIN_GREEN, green ? HIGH : LOW);
  digitalWrite(PIN_RED, red ? HIGH : LOW);
}

void handleLedCommand(char command) {
  if (command == 'G' || command == 'g') green = !green;
  else if (command == 'R' || command == 'r') red = !red;
  else if (command == 'B' || command == 'b') { green = true; red = true; }
  else if (command == 'O' || command == 'o') { green = false; red = false; }
  applyLeds();
}

void setup() {
  stageBoot("STAGE08_CUMULATIVE  RTC + MPU + LDR + reed + switches + keypad + LEDs + SD",
            "CS=10 MOSI=11 SCK=12 MISO=13. Correct SD VCC is required. FAT32 card.");
  scanI2cBuses();
  mpuOk = mpuInit();
  if (mpuOk) {
    identity = mpuIdentity(identity);
    Serial.printf("MPU_ADDR=0x69 WHO_AM_I=0x%02X\n", identity);
    long x, y, z;
    if (mpuRead(x, y, z)) {
      prevX = x; prevY = y; prevZ = z;
    }
  } else {
    Serial.println("MPU_STATUS=INIT_FAILED; stop and check the existing MPU wiring");
  }
  uint8_t probe[7];
  rtcOk = rtcRead(probe);
  Serial.println(rtcOk ? "RTC_STATUS=ACK_AT_0x68"
                       : "RTC_STATUS=NO_ACK_AT_0x68; check the RTC debug bus");
  pinMode(PIN_LDR, INPUT);
  pinMode(PIN_REED, INPUT_PULLUP);
  pinMode(PIN_EVIDENCE, INPUT_PULLUP);
  reedStable = digitalRead(PIN_REED);
  chainStable = digitalRead(PIN_EVIDENCE);
  for (uint8_t c : COLS) pinMode(c, INPUT_PULLUP);
  for (uint8_t r : ROWS) {
    pinMode(r, OUTPUT);
    digitalWrite(r, HIGH);
  }
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_RED, OUTPUT);
  green = false;
  red = false;
  applyLeds();
  testSd();
  Serial.println("KEYPAD_READY=rows high, columns pull-up");
}

void loop() {
  uint32_t now = millis();
  if (!mpuOk || !rtcOk) {
    if (now - lastBeat >= 2000) {
      lastBeat = now;
      Serial.printf("ALIVE=STAGE08_FAULT MPU=%d RTC=%d SD=%d MS=%lu\n",
                    mpuOk, rtcOk, sdOk, now);
    }
    return;
  }

  if (Serial.available()) handleLedCommand(Serial.read());

  if (now - lastSample >= MOTION_SAMPLE_MS) {
    lastSample = now;
    long x, y, z;
    if (!mpuRead(x, y, z)) {
      mpuOk = false;
      Serial.println("MPU_STATUS=READ_FAILED; custody motion monitoring degraded");
      return;
    }
    long dx = x - prevX, dy = y - prevY, dz = z - prevZ;
    int64_t square = (int64_t)dx * dx + (int64_t)dy * dy + (int64_t)dz * dz;
    deltaMg = (int)sqrtf((float)square);
    prevX = x; prevY = y; prevZ = z;
    if (now - lastAccelPrint >= ACCEL_PRINT_MS) {
      lastAccelPrint = now;
      Serial.printf("MPU_ACCEL_MG=%ld,%ld,%ld\n", x, y, z);
    }
    classifyMotion();
  }

  if (now - lastLdr >= LDR_INTERVAL_MS) {
    lastLdr = now;
    int mv = analogReadMilliVolts(PIN_LDR);
    lightState = ldrUpdate(ldr, mv);
    Serial.printf("LDR_MV=%d FLOOR=%d PEAK=%d SPAN=%d LIGHT=%s\n",
                  mv, ldr.floorMv, ldr.peakMv,
                  ldr.peakMv - ldr.floorMv, lightState);
  }

  reedStable = digitalRead(PIN_REED);
  chainStable = digitalRead(PIN_EVIDENCE);

  if (now - lastKeyScan >= KEY_SCAN_MS) {
    lastKeyScan = now;
    char reading = scanKeypad();
    if (reading != candidateKey) {
      candidateKey = reading;
      candidateSince = now;
    }
    if (candidateKey != activeKey && now - candidateSince >= 50) {
      activeKey = candidateKey;
      if (activeKey) Serial.printf("KEY_DOWN=%c\n", activeKey);
      else Serial.println("KEY_UP");
    }
  }

  if (now - lastRtc >= RTC_INTERVAL_MS) {
    lastRtc = now;
    printRtc();
  }
}