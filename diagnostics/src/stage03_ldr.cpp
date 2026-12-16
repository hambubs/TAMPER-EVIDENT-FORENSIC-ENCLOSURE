// STAGE 03 cumulative: MPU + RTC + LDR.
// Purpose developed incrementally: RTC time across power, MPU motion class, and
// LDR light-breach support. Light is a supporting indicator only; it does not
// by itself prove the enclosure was opened.
#include "stage_components.h"

constexpr uint32_t MOTION_SAMPLE_MS = 50;      // 20 Hz
constexpr int HANDLING_DELTA_MG = 120;        // provisional, bench-calibrate later
constexpr int IMPACT_DELTA_MG = 500;          // provisional diagnostic threshold
constexpr int LDR_MIN_SPAN_MV = 200;          // same minimum usable span as final firmware

bool mpuOk = false;
bool rtcOk = false;
uint8_t identity = 0;
long prevX = 0, prevY = 0, prevZ = 0;
int deltaMg = 0;
const char* motionClass = "UNKNOWN";
const char* previousClass = "UNKNOWN";

int ldrFloorMv = 10000;
int ldrPeakMv = -1;
const char* lightState = "UNKNOWN";

uint32_t lastSample = 0;
uint32_t lastAccelPrint = 0;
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
  Serial.printf("CUSTODY_RTC_TIME=20%02u-%02u-%02u %02u:%02u:%02u VALID=%d MOTION=%s LIGHT=%s\n",
                fromBcd(data[6]), fromBcd(data[5] & 0x1F),
                fromBcd(data[4] & 0x3F), fromBcd(data[2] & 0x3F),
                fromBcd(data[1] & 0x7F), fromBcd(data[0] & 0x7F),
                rtcValid(data), motionClass, lightState);
}

void setup() {
  stageBoot("STAGE03_CUMULATIVE  RTC + MPU motion + LDR light",
            "Add LDR: VCC=3V3 GND AO=GPIO6; DO open. RTC remains on GPIO1/GPIO46.");
  scanI2cBuses();
  mpuOk = mpuInit();
  if (mpuOk) {
    identity = mpuIdentity(identity);
    Serial.printf("MPU_ADDR=0x69 WHO_AM_I=0x%02X\n", identity);
    Serial.println(identity == 0x68
                 ? "MPU_STATUS=ID_MPU6050_COMPATIBLE"
                 : "MPU_STATUS=ID_UNVERIFIED_0x74_REGISTER_COMPATIBLE");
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
                       : "RTC_STATUS=NO_ACK_AT_0x68; stop and check the existing RTC wiring");
  Serial.println(rtcValid(probe) ? "CUSTODY_TIMELINE=RTC_VALID"
                                 : "CUSTODY_TIMELINE=RTC_INVALID");
  pinMode(PIN_LDR, INPUT);
}

void loop() {
  uint32_t now = millis();
  if (!mpuOk || !rtcOk) {
    if (now - lastBeat >= 2000) {
      lastBeat = now;
      Serial.printf("ALIVE=STAGE03_FAULT MPU=%d RTC=%d MS=%lu\n", mpuOk, rtcOk, now);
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
    if (now - lastAccelPrint >= 500) {
      lastAccelPrint = now;
      Serial.printf("MPU_ACCEL_MG=%ld,%ld,%ld\n", x, y, z);
    }
    classifyMotion();
  }

  if (now - lastLdr >= 250) {
    lastLdr = now;
    int mv = analogReadMilliVolts(PIN_LDR);
    ldrFloorMv = min(ldrFloorMv, mv);
    ldrPeakMv = max(ldrPeakMv, mv);
    int span = ldrPeakMv - ldrFloorMv;
    if (span >= LDR_MIN_SPAN_MV && mv >= ldrFloorMv + LDR_MIN_SPAN_MV) {
      lightState = "BRIGHT_POSSIBLE";
    } else {
      lightState = "DARK";
    }
    Serial.printf("LDR_MV=%d FLOOR=%d PEAK=%d SPAN=%d LIGHT=%s\n",
                  mv, ldrFloorMv, ldrPeakMv, span, lightState);
    if (span >= LDR_MIN_SPAN_MV) {
      Serial.println("LDR_STATUS=RESPONSIVE; supporting light indicator only, not proof of opening");
    }
  }

  if (now - lastRtc >= 2000) {
    lastRtc = now;
    printRtc();
  }
}