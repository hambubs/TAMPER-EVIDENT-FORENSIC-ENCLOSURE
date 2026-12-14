// STAGE 05: evidence switches in series: GPIO7-SW1-SW2-SW3-SW4-GND.
#include "stage_common.h"

bool stableState = true;
bool candidateState = true;
uint32_t candidateSince = 0;
bool seenOpen = false;
bool seenClosed = false;
unsigned transitions = 0;

void setup() {
  stageBoot("STAGE05_SWITCHES  GPIO7-SW1-SW2-SW3-SW4-GND",
            "All pressed=CHAIN_CLOSED. Release EACH corner separately; each must open the chain.");
  pinMode(PIN_EVIDENCE, INPUT_PULLUP);
  stableState = digitalRead(PIN_EVIDENCE);
  candidateState = stableState;
  Serial.printf("CHAIN_INITIAL=%s\n", stableState ? "OPEN" : "CLOSED");
}

void loop() {
  heartbeat("STAGE05_SWITCHES");
  bool reading = digitalRead(PIN_EVIDENCE);
  uint32_t now = millis();
  if (reading != candidateState) {
    candidateState = reading;
    candidateSince = now;
  }
  if (candidateState != stableState && now - candidateSince >= 50) {
    stableState = candidateState;
    ++transitions;
    if (stableState) seenOpen = true;
    else seenClosed = true;
    Serial.printf("CHAIN=%s GPIO7=%d TRANSITION=%u\n",
                  stableState ? "OPEN" : "CLOSED", stableState, transitions);
    if (seenOpen && seenClosed) {
      Serial.println("CHAIN_STATUS=BOTH_STATES_VERIFIED; still test every corner individually");
    }
  }
  delay(5);
}
