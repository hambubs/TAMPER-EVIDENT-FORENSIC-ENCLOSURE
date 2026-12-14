// STAGE 03: add the 4-pin GL5528 LDR module, AO only. No external divider.
#include "stage_common.h"

uint32_t lastSample = 0;
int minimumMv = 10000;
int maximumMv = -1;
bool responsive = false;

void setup() {
  stageBoot("STAGE03_LDR  VCC=3V3 GND=GND AO=GPIO6 DO=OPEN",
            "Cover and uncover the sensor. Final enclosure calibration comes later.");
  pinMode(PIN_LDR, INPUT);
}

void loop() {
  heartbeat("STAGE03_LDR");
  uint32_t now = millis();
  if (now - lastSample < 250) return;
  lastSample = now;
  int mv = analogReadMilliVolts(PIN_LDR);
  minimumMv = min(minimumMv, mv);
  maximumMv = max(maximumMv, mv);
  int span = maximumMv - minimumMv;
  // Same minimum useful span as firmware/src/main.cpp LDR_MIN_SPAN_MV.
  if (span >= 200) responsive = true;
  Serial.printf("LDR_MV=%d MIN=%d MAX=%d SPAN=%d\n", mv, minimumMv, maximumMv, span);
  if (responsive) {
    Serial.println("LDR_STATUS=RESPONSIVE; cover/uncover response verified");
  } else {
    Serial.println("LDR_STATUS=WAITING_FOR_COVER_UNCOVER_SPAN_200MV");
  }
}
