// STAGE 05 cumulative: RTC + MPU + LDR + reed remain active and the evidence
// switch chain is added: GPIO7-SW1-SW2-SW3-SW4-GND.
#include "stage_components.h"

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
const char* lightState = "DARK";

bool reedStable = true;
bool chainStable = true;
bool chainCandidate = true;
bool chainSeenOpen = false;
bool chainSeenClosed = false;
unsigned chainTransitions = 0;
uint32_t candidateSince = 0;
uint32_t lastCandidateSince = 0;

uint32_t lastSample = 0;
uint32_t lastRtc = 0;
uint32_t lastLdr = 0;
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
  Serial.printf("CUSTODY_RTC_TIME=20%02u-%02u-%02u %02u:%02u:%02u VALID=%d MOTION=%s LIGHT=%s REED=%s CHAIN=%s\n",
                fromBcd(data[6]), fromBcd(data[5] & 0x1F),
                fromBcd(data[4] & 0x3F), fromBcd(data[2] & 0x3F),
                fromBcd(data[1] & 0x7F), fromBcd(data[0] & 0x7F),
                rtcValid(data), motionClass, lightState,
                reedStable ? "OPEN" : "CLOSED",
                chainStable ? "OPEN" : "CLOSED");
}

void setup() {
  stageBoot("STAGE05_CUMULATIVE  RTC + MPU + LDR + reed + switch chain",
            "Add GPIO7-SW1-SW2-SW3-SW4-GND. Release EACH corner separately.");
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
  chainCandidate = chainStable;
  Serial.printf("REED_INITIAL=%s CHAIN_INITIAL=%s\n",
                reedStable ? "OPEN" : "CLOSED",
                chainStable ? "OPEN" : "CLOSED");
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

  bool reedReading = digitalRead(PIN_REED);
  if (reedReading != reedStable) reedStable = reedReading;

  bool chainReading = digitalRead(PIN_EVIDENCE);
  if (chainReading != chainCandidate) {
    chainCandidate = chainReading;
    candidateSince = now;
  }
  if (chainCandidate != chainStable && now - candidateSince >= 50) {
    chainStable = chainCandidate;
    ++chainTransitions;
    if (chainStable) chainSeenOpen = true;
    else chainSeenClosed = true;
    Serial.printf("CHAIN=%s GPIO7=%d TRANSITION=%u\n",
                  chainStable ? "OPEN" : "CLOSED", chainStable, chainTransitions);
    if (chainSeenOpen && chainSeenClosed) {
      Serial.println("CHAIN_STATUS=BOTH_STATES_VERIFIED; test every corner individually");
    }
  }

  if (now - lastRtc >= RTC_INTERVAL_MS) {
    lastRtc = now;
    printRtc();
  }
}