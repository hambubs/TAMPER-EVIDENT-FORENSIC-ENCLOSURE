#pragma once

// Reusable stage-component probes. Each returns structured data so cumulative
// stages can re-check previously accepted parts without copying code.
#include "stage_common.h"

constexpr uint8_t MPU_BUS = 0x69;
constexpr uint8_t RTC_BUS = 0x68;

uint8_t fromBcd(uint8_t value) {
  return (value >> 4) * 10 + (value & 0x0F);
}

bool mpuInit() {
  uint8_t who = 0;
  if (!i2cRead(MPU_BUS, 0x75, &who, 1)) return false;
  if (who != 0x68 && who != 0x74) return false;
  i2cWrite(MPU_BUS, 0x6B, 0x01);
  i2cWrite(MPU_BUS, 0x1A, 0x03);
  i2cWrite(MPU_BUS, 0x19, 0x09);
  i2cWrite(MPU_BUS, 0x1C, 0x00);
  delay(20);
  return true;
}

bool mpuRead(long& x, long& y, long& z) {
  uint8_t raw[6];
  if (!i2cRead(MPU_BUS, 0x3B, raw, 6)) return false;
  int16_t ax = (int16_t)((raw[0] << 8) | raw[1]);
  int16_t ay = (int16_t)((raw[2] << 8) | raw[3]);
  int16_t az = (int16_t)((raw[4] << 8) | raw[5]);
  x = lround(ax * 1000.0f / 16384.0f);
  y = lround(ay * 1000.0f / 16384.0f);
  z = lround(az * 1000.0f / 16384.0f);
  return true;
}

uint8_t mpuIdentity(uint8_t& who) {
  i2cRead(MPU_BUS, 0x75, &who, 1);
  return who;
}

bool rtcRead(uint8_t data[7]) {
  return i2cReadOn(Wire1, RTC_BUS, 0x00, data, 7);
}

bool rtcValid(const uint8_t data[7]) {
  uint8_t second = fromBcd(data[0] & 0x7F);
  uint8_t minute = fromBcd(data[1] & 0x7F);
  uint8_t hour = fromBcd(data[2] & 0x3F);
  uint8_t day = fromBcd(data[4] & 0x3F);
  uint8_t month = fromBcd(data[5] & 0x1F);
  return second <= 59 && minute <= 59 && hour <= 23 &&
         day >= 1 && day <= 31 && month >= 1 && month <= 12;
}

struct LdrState {
  int floorMv = 10000;
  int peakMv = -1;
  bool responsive = false;
};

constexpr int LDR_SPAN_MIN_MV = 200;  // same minimum usable span as final firmware

// MEASURED on the fitted GL5528 module (19 Dec 2026): covering the LDR raises
// AO voltage. Live capture: floor=1145 mV, peak=1693 mV, span=548 mV, and the
// value rose while covered. Polarity is a property of this module's divider,
// not of every LDR board. The final firmware instead learns polarity from
// explicit LDR DARK / LDR LIGHT calibration.
constexpr bool LDR_HIGH_MV_MEANS_DARK = true;

// Supporting light indicator only: not proof of opening. Reports DARK only
// near the measured dark endpoint, BRIGHT_POSSIBLE only near the bright
// endpoint, and TRANSITION in between. UNKNOWN until span >= LDR_SPAN_MIN_MV.
const char* ldrUpdate(LdrState& state, int mv) {
  state.floorMv = min(state.floorMv, mv);
  state.peakMv = max(state.peakMv, mv);
  int span = state.peakMv - state.floorMv;
  if (span >= LDR_SPAN_MIN_MV) state.responsive = true;
  if (!state.responsive) return "UNKNOWN";

  int darkRef = LDR_HIGH_MV_MEANS_DARK ? state.peakMv : state.floorMv;
  int brightRef = LDR_HIGH_MV_MEANS_DARK ? state.floorMv : state.peakMv;
  int darkDistance = abs(mv - darkRef);
  int brightDistance = abs(mv - brightRef);
  if (darkDistance <= LDR_SPAN_MIN_MV && darkDistance < brightDistance) {
    return "DARK";
  }
  if (brightDistance <= LDR_SPAN_MIN_MV && brightDistance <= darkDistance) {
    return "BRIGHT_POSSIBLE";
  }
  return "TRANSITION";
}