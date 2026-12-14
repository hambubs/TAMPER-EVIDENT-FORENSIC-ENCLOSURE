// STAGE 07: LED test. A measured 330 ohm resistor MUST be in series with each LED.
#include "stage_common.h"

bool green = false;
bool red = false;
bool alternate = false;
uint32_t lastAlternate = 0;

void show(const char* reason) {
  Serial.printf("LEDS GREEN=%d RED=%d REASON=%s\n", green, red, reason);
}

void apply() {
  digitalWrite(PIN_GREEN, green ? HIGH : LOW);
  digitalWrite(PIN_RED, red ? HIGH : LOW);
}

void setup() {
  stageBoot("STAGE07_LEDS  GPIO4-330R-GREEN GPIO47-330R-RED CATHODES=GND",
            "Commands: G=green R=red B=both O=off A=alternate. Both start OFF.");
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_RED, OUTPUT);
  green = false;
  red = false;
  apply();
}

void loop() {
  heartbeat("STAGE07_LEDS");
  if (Serial.available()) {
    char command = Serial.read();
    alternate = false;
    if (command == 'G' || command == 'g') { green = !green; show("GREEN_TOGGLED"); }
    else if (command == 'R' || command == 'r') { red = !red; show("RED_TOGGLED"); }
    else if (command == 'B' || command == 'b') { green = true; red = true; show("BOTH_ON"); }
    else if (command == 'O' || command == 'o') { green = false; red = false; show("BOTH_OFF"); }
    else if (command == 'A' || command == 'a') { alternate = true; show("ALTERNATE_STARTED"); }
    apply();
  }
  uint32_t now = millis();
  if (alternate && now - lastAlternate >= 1000) {
    lastAlternate = now;
    green = !green;
    red = !green;
    apply();
    show("ALTERNATE");
  }
}
