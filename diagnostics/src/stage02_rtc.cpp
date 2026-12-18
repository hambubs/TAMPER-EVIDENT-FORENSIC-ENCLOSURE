// STAGE 02 cumulative custody behaviour: MPU + RTC.
// Purpose being developed incrementally: keep time across power with the RTC and
// distinguish stable/in-hand/shock movement with the MPU. This is a diagnostic,
// not a custody verdict: the final firmware logs motion and latches only lid,
// evidence-chain and calibrated-light events.
#include "stage_components.h"

constexpr uint32_t MOTION_SAMPLE_MS = 50;      // 20 Hz, same as final firmware
constexpr int HANDLING_DELTA_MG = 120;        // provisional, bench-calibrate later
constexpr int IMPACT_DELTA_MG = 500;          // provisional diagnostic threshold

bool mpuOk = false;
bool rtcOk = false;
uint8_t identity = 0;
long prevX = 0, prevY = 0, prevZ = 0;
bool havePrevious = false;
int deltaMg = 0;
int previousSecond = -1;
bool rtcTicking = false;
const char* motionClass = "UNKNOWN";
const char* previousClass = "UNKNOWN";
uint32_t lastSample = 0;
uint32_t lastAccelPrint = 0;
uint32_t lastRtc = 0;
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

void setup() {
  stageBoot("STAGE02_CUMULATIVE  custody: RTC time + MPU motion",
            "MPU stays wired. Add RTC on separate I2C debug pins: SDA=GPIO1 SCL=GPIO46; SQW/32K/BAT open.");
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
      havePrevious = true;
      Serial.printf("MPU_FIRST_MG=%ld,%ld,%ld\n", x, y, z);
    }
  } else {
    Serial.println("MPU_STATUS=INIT_FAILED; stop and check the existing MPU wiring");
  }
  uint8_t probe[7];
  rtcOk = rtcRead(probe);
  Serial.println(rtcOk ? "RTC_STATUS=ACK_AT_0x68"
                       : "RTC_STATUS=NO_ACK_AT_0x68; check power, SDA or SCL");
  Serial.println(rtcValid(probe) ? "CUSTODY_TIMELINE=RTC_VALID"
                                 : "CUSTODY_TIMELINE=RTC_INVALID");
}

void loop() {
  uint32_t now = millis();
  if (!mpuOk || !rtcOk) {
    if (now - lastBeat >= 2000) {
      lastBeat = now;
      Serial.printf("ALIVE=STAGE02_FAULT MPU=%d RTC=%d MS=%lu\n", mpuOk, rtcOk, now);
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
    havePrevious = true;
    classifyMotion();
  }

  if (now - lastRtc >= 2000) {
    lastRtc = now;
    uint8_t data[7];
    if (!rtcRead(data)) {
      rtcOk = false;
      Serial.println("RTC_STATUS=READ_FAILED; custody timeline unavailable");
      return;
    }
    uint8_t second = fromBcd(data[0] & 0x7F);
    if (previousSecond >= 0 && second != previousSecond) {
      if (!rtcTicking) Serial.println("RTC_STATUS=TICKING");
      rtcTicking = true;
    }
    previousSecond = second;
    Serial.printf("CUSTODY_RTC_TIME=20%02u-%02u-%02u %02u:%02u:%02u VALID=%d MOTION=%s DELTA_MG=%d\n",
                  fromBcd(data[6]), fromBcd(data[5] & 0x1F),
                  fromBcd(data[4] & 0x3F), fromBcd(data[2] & 0x3F),
                  fromBcd(data[1] & 0x7F), second,
                  rtcValid(data), motionClass, deltaMg);
    if (!rtcTicking) Serial.println("RTC_STATUS=WAITING_FOR_SECOND_TO_ADVANCE");
  }
}