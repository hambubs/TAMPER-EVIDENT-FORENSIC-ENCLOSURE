// STAGE 02: add DS3231 RTC while leaving the MPU connected.
#include "stage_common.h"

constexpr uint8_t RTC = 0x68;
bool present = false;
int previousSecond = -1;
bool ticked = false;
uint32_t lastRead = 0;

uint8_t fromBcd(uint8_t value) {
  return (value >> 4) * 10 + (value & 0x0F);
}

void setup() {
  stageBoot("STAGE02_RTC  VCC=3V3 GND=GND SDA=8 SCL=9",
            "Leave MPU connected. No CR2032 until the ZS-042 charge circuit is checked.");
  scanBus();
  uint8_t control = 0;
  present = i2cRead(RTC, 0x00, &control, 1);
  Serial.println(present ? "RTC_STATUS=ACK_AT_0x68" : "RTC_STATUS=NO_ACK_AT_0x68");
}

void loop() {
  heartbeat("STAGE02_RTC");
  if (!present) {
    delay(1000);
    return;
  }
  uint32_t now = millis();
  if (now - lastRead < 1000) return;
  lastRead = now;
  uint8_t data[7];
  if (!i2cRead(RTC, 0x00, data, 7)) {
    Serial.println("RTC_STATUS=READ_FAILED");
    present = false;
    return;
  }
  uint8_t second = fromBcd(data[0] & 0x7F);
  uint8_t minute = fromBcd(data[1] & 0x7F);
  uint8_t hour = fromBcd(data[2] & 0x3F);
  uint8_t day = fromBcd(data[4] & 0x3F);
  uint8_t month = fromBcd(data[5] & 0x1F);
  uint8_t year = fromBcd(data[6]);
  bool valid = second <= 59 && minute <= 59 && hour <= 23 &&
               day >= 1 && day <= 31 && month >= 1 && month <= 12;
  Serial.printf("RTC_TIME=20%02u-%02u-%02u %02u:%02u:%02u VALID=%d\n",
                year, month, day, hour, minute, second, valid ? 1 : 0);
  if (!valid) {
    Serial.println("RTC_STATUS=INVALID_TIME; set a valid time before custody logging");
    return;
  }
  if (previousSecond >= 0 && second != previousSecond) ticked = true;
  previousSecond = second;
  Serial.println(ticked ? "RTC_STATUS=TICKING" : "RTC_STATUS=WAITING_FOR_SECOND_TO_ADVANCE");
}
