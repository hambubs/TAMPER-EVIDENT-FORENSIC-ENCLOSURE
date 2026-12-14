// STAGE 04: add the lid reed. Closed contact to GND means magnet present.
#include "stage_common.h"

bool stableState = true;
bool candidateState = true;
uint32_t candidateSince = 0;
bool seenOpen = false;
bool seenClosed = false;

void setup() {
  stageBoot("STAGE04_REED  ONE_LEAD=GPIO5 OTHER_LEAD=GND",
            "Move the magnet toward and away from the reed. No resistors are required.");
  pinMode(PIN_REED, INPUT_PULLUP);
  stableState = digitalRead(PIN_REED);
  candidateState = stableState;
  Serial.printf("REED_INITIAL=%s\n", stableState ? "OPEN" : "CLOSED");
}

void loop() {
  heartbeat("STAGE04_REED");
  bool reading = digitalRead(PIN_REED);
  uint32_t now = millis();
  if (reading != candidateState) {
    candidateState = reading;
    candidateSince = now;
  }
  if (candidateState != stableState && now - candidateSince >= 50) {
    stableState = candidateState;
    if (stableState) seenOpen = true;
    else seenClosed = true;
    Serial.printf("REED=%s GPIO5=%d\n", stableState ? "OPEN" : "CLOSED", stableState);
    if (seenOpen && seenClosed) {
      Serial.println("REED_STATUS=BOTH_STATES_VERIFIED");
    }
  }
  delay(5);
}
