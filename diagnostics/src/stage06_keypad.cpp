// STAGE 06: 4x3 keypad. Rows 14-17, columns 2/18/21, fourth column open.
#include "stage_common.h"

constexpr uint8_t ROWS[4] = {14, 15, 16, 17};
constexpr uint8_t COLS[3] = {2, 18, 21};
constexpr char KEYS[4][3] = {
  {'1', '2', '3'}, {'4', '5', '6'}, {'7', '8', '9'}, {'*', '0', '#'}
};
char activeKey = 0;
char candidateKey = 0;
uint32_t candidateSince = 0;
uint32_t lastScan = 0;

char scanKeypad() {
  char found = 0;
  for (uint8_t r = 0; r < 4; ++r) {
    digitalWrite(ROWS[r], LOW);
    delayMicroseconds(200);
    for (uint8_t c = 0; c < 3; ++c) {
      if (digitalRead(COLS[c]) == LOW) found = KEYS[r][c];
    }
    digitalWrite(ROWS[r], HIGH);
  }
  return found;
}

void setup() {
  stageBoot("STAGE06_KEYPAD  ROWS=14,15,16,17 COLS=2,18,21 C4=OPEN",
            "Press and release each of the 12 keys. Only one row is driven LOW at a time.");
  for (uint8_t c : COLS) pinMode(c, INPUT_PULLUP);
  for (uint8_t r : ROWS) {
    pinMode(r, OUTPUT);
    digitalWrite(r, HIGH);
  }
}

void loop() {
  heartbeat("STAGE06_KEYPAD");
  uint32_t now = millis();
  if (now - lastScan < 25) return;
  lastScan = now;
  char reading = scanKeypad();
  if (reading != candidateKey) {
    candidateKey = reading;
    candidateSince = now;
  }
  if (candidateKey != activeKey && now - candidateSince >= 50) {
    activeKey = candidateKey;
    if (activeKey) Serial.printf("KEY_DOWN=%c\n", activeKey);
    else Serial.println("KEY_UP");
  }
}
