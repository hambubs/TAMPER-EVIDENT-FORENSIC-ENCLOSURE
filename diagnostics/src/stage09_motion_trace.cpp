// STAGE 09 motion trace: point-by-point raw acceleration for forensic annotation.
// This is NOT navigation. It emits samples only; it does not integrate, estimate
// position, heading, distance or velocity.
#include "stage_components.h"
#include <esp_timer.h>

constexpr uint8_t MPU_TRACE_ADDR = 0x69;
constexpr uint8_t MPU_REG_GYRO_XOUT_H = 0x43;   // candidate address, UNVERIFIED part
constexpr uint32_t TRACE_SAMPLE_MS = 50;        // 20 Hz effective poll, same as firmware
constexpr uint32_t HEARTBEAT_MS = 2000;

bool mpuOk = false;
uint8_t identity = 0;
uint32_t seq = 0;
uint32_t lastSample = 0;
uint32_t lastBeat = 0;

bool readGyroRaw(int16_t out[3]) {
  uint8_t raw[6];
  if (!i2cReadOn(Wire, MPU_TRACE_ADDR, MPU_REG_GYRO_XOUT_H, raw, 6)) return false;
  out[0] = (int16_t)((raw[0] << 8) | raw[1]);
  out[1] = (int16_t)((raw[2] << 8) | raw[3]);
  out[2] = (int16_t)((raw[4] << 8) | raw[5]);
  return true;
}

void setup() {
  stageBoot("STAGE09_MOTION_TRACE  raw acceleration stream only",
            "No path, position, heading, distance or velocity is estimated.");
  scanI2cBuses();
  mpuOk = mpuInit();
  if (!mpuOk) {
    Serial.println("MPU_STATUS=INIT_FAILED; motion trace cannot start");
    return;
  }
  identity = mpuIdentity(identity);
  Serial.printf("MPU_ADDR=0x69 WHO_AM_I=0x%02X\n", identity);
  Serial.println("TRACE_POLICY=RAW_SAMPLES_ONLY; gyro registers are UNVERIFIED");
  Serial.println("CLAIM=RAW_MOTION_TRACE_ONLY; NOT_SUPPORTED=PATH_POSITION_HEADING_DISTANCE_VELOCITY");
}

void loop() {
  uint32_t now = millis();
  if (!mpuOk) {
    if (now - lastBeat >= HEARTBEAT_MS) {
      lastBeat = now;
      Serial.printf("ALIVE=STAGE09_FAULT MS=%lu\n", now);
    }
    return;
  }

  if (now - lastSample < TRACE_SAMPLE_MS) return;
  lastSample = now;

  long x, y, z;
  if (!mpuRead(x, y, z)) {
    mpuOk = false;
    Serial.println("MPU_STATUS=READ_FAILED; motion trace stopped");
    return;
  }
  int16_t gyro[3] = {0, 0, 0};
  bool gyroOk = readGyroRaw(gyro);
  uint64_t upMs = static_cast<uint64_t>(esp_timer_get_time()) / 1000ULL;
  long magnitude = lround(sqrtf((float)(x * x + y * y + z * z)));

  Serial.printf("MOTION_TRACE seq=%05lu up_ms=%llu "
                "ax_mg=%ld ay_mg=%ld az_mg=%ld mag_mg=%ld "
                "gx_raw=%d gy_raw=%d gz_raw=%d "
                "GYRO=%s SCALE=ASSUMED_16384_LSB_PER_G "
                "CLAIM=RAW_MOTION_TRACE_ONLY "
                "NOT_SUPPORTED=PATH_POSITION_HEADING_DISTANCE_VELOCITY\n",
                (unsigned long)seq, (unsigned long long)upMs,
                x, y, z, magnitude,
                gyro[0], gyro[1], gyro[2],
                gyroOk ? "UNVERIFIED" : "UNREAD");
  ++seq;
}