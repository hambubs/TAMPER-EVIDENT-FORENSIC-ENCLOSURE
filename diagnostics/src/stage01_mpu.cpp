// STAGE 01: MPU6050-only diagnostic. AD0 must be tied to 3.3 V (address 0x69).
#include "stage_components.h"

constexpr uint8_t MPU = 0x69;
bool ready = false;
uint8_t identity = 0;
uint32_t lastSample = 0;

void setup() {
  stageBoot("STAGE01_MPU  VCC=3V3 GND=GND SDA=8 SCL=9 AD0=3V3",
            "Only the MPU may be connected. INT/XCL/XDA stay open.");
  scanBus();
  if (!i2cRead(MPU, 0x75, &identity, 1)) {
    Serial.println("MPU_STATUS=NO_ACK_AT_0x69; check VCC GND SDA SCL AD0");
    return;
  }
  Serial.printf("MPU_WHO_AM_I=0x%02X\n", identity);
  if (identity == 0x68) {
    Serial.println("MPU_ID=MPU6050_COMPATIBLE");
  } else {
    // The fitted module returned 0x74 on 14 Dec 2026. Do not relabel it an
    // MPU6050: only register-level compatibility is being tested.
    Serial.println("MPU_ID=UNVERIFIED_NOT_MPU6050_ID; continue only if acceleration responds");
  }
  // Register map from the existing firmware: wake, 42 Hz DLPF, 100 Hz, +/-2 g.
  i2cWrite(MPU, 0x6B, 0x01);
  i2cWrite(MPU, 0x1A, 0x03);
  i2cWrite(MPU, 0x19, 0x09);
  i2cWrite(MPU, 0x1C, 0x00);
  i2cWrite(MPU, MPU_REG_GYRO_CONFIG, MPU_GYRO_FS_250);
  delay(20);
  Serial.println("MPU_GYRO_CONFIG=FS_250DPS_ASSUMED_131LSB_PER_DPS_ID_UNVERIFIED");
  ready = true;
}

void loop() {
  heartbeat("STAGE01_MPU");
  if (!ready) {
    delay(1000);
    return;
  }
  uint32_t now = millis();
  if (now - lastSample < ACCEL_PRINT_MS) return;
  lastSample = now;
  uint8_t raw[6];
  if (!i2cRead(MPU, 0x3B, raw, 6)) {
    Serial.println("MPU_STATUS=ACCEL_READ_FAILED");
    ready = false;
    return;
  }
  int16_t ax = (int16_t)((raw[0] << 8) | raw[1]);
  int16_t ay = (int16_t)((raw[2] << 8) | raw[3]);
  int16_t az = (int16_t)((raw[4] << 8) | raw[5]);
  long x = lround(ax * 1000.0f / 16384.0f);
  long y = lround(ay * 1000.0f / 16384.0f);
  long z = lround(az * 1000.0f / 16384.0f);
  long magnitude = lround(sqrtf((float)(x * x + y * y + z * z)));
  Serial.printf("ACCEL_MG=%ld,%ld,%ld MAGNITUDE_MG=%ld UP_MS=%lu\n",
                x, y, z, magnitude, (unsigned long)now);
  int16_t gyro[3] = {0, 0, 0};
  if (mpuReadGyroRaw(gyro)) {
    Serial.printf("MPU_GYRO_RAW=%d,%d,%d UP_MS=%lu\n",
                  gyro[0], gyro[1], gyro[2], (unsigned long)now);
  } else {
    Serial.printf("MPU_GYRO_STATUS=READ_FAILED UP_MS=%lu\n", (unsigned long)now);
  }
  Serial.println(identity == 0x68
                 ? "MPU_STATUS=ID_OK_REGISTER_READ_OK; tilt and watch values change"
                 : "MPU_STATUS=ID_UNVERIFIED_REGISTER_READ_OK; tilt response required");
}
