// STAGE 05 cumulative: four independent evidence-corner inputs.
// C/NO: LOW means that corner is pressed. Partial masks are never called present.
#include "stage_components.h"

constexpr uint8_t SWITCH_PINS[4] = {42, 41, 40, 39};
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

uint8_t readSwitchMask() {
  uint8_t mask = 0;
  for (uint8_t i = 0; i < 4; ++i) {
    if (digitalRead(SWITCH_PINS[i]) == LOW) mask |= (1U << i);
  }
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
  Serial.printf("CUSTODY_RTC_TIME=20%02u-%02u-%02u %02u:%02u:%02u VALID=%d MOTION=%s LIGHT=%s REED=%s SW1=%d SW2=%d SW3=%d SW4=%d MASK=%s\n",
                fromBcd(data[6]), fromBcd(data[5] & 0x1F),
                fromBcd(data[4] & 0x3F), fromBcd(data[2] & 0x3F),
                fromBcd(data[1] & 0x7F), fromBcd(data[0] & 0x7F),
                rtcValid(data), motionClass, lightState,
                reedStable ? "OPEN" : "CLOSED",
                (switchMask & 0x01) ? 1 : 0, (switchMask & 0x02) ? 1 : 0,
                (switchMask & 0x04) ? 1 : 0, (switchMask & 0x08) ? 1 : 0,
                maskString(switchMask));
}

void setup() {
  stageBoot("STAGE05_FOUR_SWITCHES  SW1=42 SW2=41 SW3=40 SW4=39 C/NO",
            "Independent corner inputs. Test each corner, then all four. NC unconnected.");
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
  for (uint8_t pin : SWITCH_PINS) pinMode(pin, INPUT_PULLUP);
  switchMask = readSwitchMask();
  candidateMask = switchMask;
  Serial.printf("SWITCH_INITIAL_MASK=%s SW1=%d SW2=%d SW3=%d SW4=%d\n",
                maskString(switchMask),
                (switchMask & 0x01) ? 1 : 0, (switchMask & 0x02) ? 1 : 0,
                (switchMask & 0x04) ? 1 : 0, (switchMask & 0x08) ? 1 : 0);
  if (switchMask != 0 && switchMask != 0x0F) {
    Serial.println("SWITCH_TEST=PARTIAL_MASK_NOT_EVIDENCE_PRESENT");
  }
}

void loop() {
  uint32_t now = millis();
  if (!mpuOk || !rtcOk) {
    if (now - lastBeat >= 2000) {
      lastBeat = now;
      Serial.printf("ALIVE=STAGE05_FAULT MPU=%d RTC=%d MS=%lu\n", mpuOk, rtcOk, now);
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

  uint8_t reading = readSwitchMask();
  if (reading != candidateMask) {
    candidateMask = reading;
    candidateSince = now;
  }
  if (candidateMask != switchMask && now - candidateSince >= 50) {
    switchMask = candidateMask;
    Serial.printf("SWITCH_MASK=%s SW1=%d SW2=%d SW3=%d SW4=%d\n",
                  maskString(switchMask),
                  (switchMask & 0x01) ? 1 : 0, (switchMask & 0x02) ? 1 : 0,
                  (switchMask & 0x04) ? 1 : 0, (switchMask & 0x08) ? 1 : 0);
    if (switchMask == 0x0F) Serial.println("SWITCH_TEST=ALL_FOUR_PRESSED");
    else if (switchMask == 0) Serial.println("SWITCH_TEST=NO_CORNER_PRESSED");
    else Serial.println("SWITCH_TEST=PARTIAL_MASK_NOT_EVIDENCE_PRESENT");
  }

  if (now - lastRtc >= RTC_INTERVAL_MS) {
    lastRtc = now;
    printRtc();
  }
}