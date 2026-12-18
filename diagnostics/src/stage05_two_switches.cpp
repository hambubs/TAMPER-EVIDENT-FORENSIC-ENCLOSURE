// STAGE 05 two-switch diagnostic: only SW1 and SW2 are connected individually.
// SW1.C=GPIO42 SW1.NO=GND, SW2.C=GPIO41 SW2.NO=GND; NC terminals unconnected.
// This is a partial-hardware stage, not the final four-corner custody input.
#include "stage_components.h"

constexpr uint8_t SW1_PIN = 42;
constexpr uint8_t SW2_PIN = 41;
constexpr uint32_t MOTION_SAMPLE_MS = 50;
constexpr int HANDLING_DELTA_MG = 120;
constexpr int IMPACT_DELTA_MG = 500;
constexpr uint32_t RTC_INTERVAL_MS = 2000;
constexpr uint32_t LDR_INTERVAL_MS = 250;

bool mpuOk = false;
bool rtcOk = false;
uint8_t identity = 0;
long prevX = 0, prevY = 0, prevZ = 0;
int deltaMg = 0;
const char* motionClass = "UNKNOWN";
const char* previousClass = "UNKNOWN";
LdrState ldr;
const char* lightState = "UNKNOWN";
bool reedStable = true;

uint8_t switchMask = 0;
uint8_t candidateMask = 0;
uint32_t candidateSince = 0;

uint32_t lastSample = 0;
uint32_t lastAccelPrint = 0;
uint32_t lastRtc = 0;
uint32_t lastLdr = 0;
uint32_t lastBeat = 0;

uint8_t readTwoSwitchMask() {
  uint8_t mask = 0;
  if (digitalRead(SW1_PIN) == LOW) mask |= 0x02;  // bit 1 = SW1 pressed
  if (digitalRead(SW2_PIN) == LOW) mask |= 0x01;  // bit 0 = SW2 pressed
  return mask;
}

const char* maskString(uint8_t mask) {
  static char buffer[7];
  snprintf(buffer, sizeof(buffer), "%u%u%u%u",
           (mask & 0x08) ? 1 : 0, (mask & 0x04) ? 1 : 0,
           (mask & 0x02) ? 1 : 0, (mask & 0x01) ? 1 : 0);
  return buffer;
}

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
  Serial.printf("CUSTODY_RTC_TIME=20%02u-%02u-%02u %02u:%02u:%02u VALID=%d MOTION=%s LIGHT=%s REED=%s SW1=%d SW2=%d MASK=%s\n",
                fromBcd(data[6]), fromBcd(data[5] & 0x1F),
                fromBcd(data[4] & 0x3F), fromBcd(data[2] & 0x3F),
                fromBcd(data[1] & 0x7F), fromBcd(data[0] & 0x7F),
                rtcValid(data), motionClass, lightState,
                reedStable ? "OPEN" : "CLOSED",
                (switchMask & 0x02) ? 1 : 0, (switchMask & 0x01) ? 1 : 0,
                maskString(switchMask));
}

void setup() {
  stageBoot("STAGE05_TWO_SWITCHES  SW1=GPIO42 SW2=GPIO41 C/NO pair",
            "Press/release SW1 and SW2 individually. Partial-hardware test only.");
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
  reedStable = digitalRead(PIN_REED);
  pinMode(SW1_PIN, INPUT_PULLUP);
  pinMode(SW2_PIN, INPUT_PULLUP);
  switchMask = readTwoSwitchMask();
  candidateMask = switchMask;
  Serial.printf("SWITCH_INITIAL SW1=%d SW2=%d MASK=%s\n",
                (switchMask & 0x02) ? 1 : 0, (switchMask & 0x01) ? 1 : 0,
                maskString(switchMask));
  Serial.println("SWITCH_TEST=PARTIAL_HARDWARE_ONLY; add SW3/SW4 before custody use");
}

void loop() {
  uint32_t now = millis();
  if (!mpuOk || !rtcOk) {
    if (now - lastBeat >= 2000) {
      lastBeat = now;
      Serial.printf("ALIVE=STAGE05_TWO_FAULT MPU=%d RTC=%d MS=%lu\n", mpuOk, rtcOk, now);
    }
    return;
  }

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

  uint8_t reading = readTwoSwitchMask();
  if (reading != candidateMask) {
    candidateMask = reading;
    candidateSince = now;
  }
  if (candidateMask != switchMask && now - candidateSince >= 50) {
    switchMask = candidateMask;
    Serial.printf("SWITCH_MASK=%s SW1=%d SW2=%d\n",
                  maskString(switchMask),
                  (switchMask & 0x02) ? 1 : 0, (switchMask & 0x01) ? 1 : 0);
    if (switchMask != 0) {
      Serial.println("SWITCH_EVENT=PRESSED_CORNER_VERIFIED");
    }
  }

  if (now - lastRtc >= RTC_INTERVAL_MS) {
    lastRtc = now;
    printRtc();
  }
}