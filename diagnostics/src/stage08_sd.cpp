// STAGE 08: microSD write/read-back. Identify module VCC BEFORE this test.
#include "stage_common.h"
#include <SPI.h>
#include <SD.h>

bool ready = false;

void setup() {
  stageBoot("STAGE08_SD  CS=10 MOSI=11 SCK=12 MISO=13 GND=GND",
            "5V only for regulated/level-shifted modules; a bare breakout uses 3V3. FAT32 card.");
  SPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  if (!SD.begin(PIN_SD_CS)) {
    Serial.println("SD_STATUS=BEGIN_FAILED; check VCC choice, wiring, card and FAT32 format");
    return;
  }
  Serial.printf("SD_CARD_SIZE_MB=%llu\n",
                static_cast<unsigned long long>(SD.cardSize() / (1024 * 1024)));
  File out = SD.open("/diag.txt", FILE_APPEND);
  if (!out) {
    Serial.println("SD_STATUS=OPEN_FOR_APPEND_FAILED");
    return;
  }
  String record = "stage08_ms=" + String(millis());
  size_t written = out.println(record);
  out.flush();
  out.close();
  if (written != record.length() + 1) {
    Serial.println("SD_STATUS=SHORT_WRITE");
    return;
  }
  File in = SD.open("/diag.txt", FILE_READ);
  if (!in) {
    Serial.println("SD_STATUS=READ_BACK_OPEN_FAILED");
    return;
  }
  String lastLine;
  while (in.available()) {
    String line = in.readStringUntil('\n');
    line.trim();
    if (line.length()) lastLine = line;
  }
  in.close();
  Serial.printf("SD_READ_BACK_LAST=%s\n", lastLine.c_str());
  if (lastLine == record) {
    Serial.println("SD_STATUS=WRITE_READ_OK");
    ready = true;
  } else {
    Serial.println("SD_STATUS=READ_BACK_MISMATCH");
  }
}

void loop() {
  heartbeat(ready ? "STAGE08_SD_OK" : "STAGE08_SD_FAILED");
  delay(100);
}
