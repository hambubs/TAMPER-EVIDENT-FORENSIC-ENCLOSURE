#pragma once

// Copy this file to secrets.h (git-ignored) before building.
// PINs are hashed (salted SHA-256) into NVS on first boot and are never logged.
// Changing them after provisioning requires clearing the NVS namespace or new salts.
#define DEMO_PIN_A     "111111"
#define DEMO_PIN_B     "222222"
#define DEMO_PIN_ADMIN "999999"

// Optional one-time NTP provisioning through Wi-Fi. Leave empty to set the DS3231
// manually with the serial command: TIME <unix_epoch_seconds>.
// Wi-Fi is disabled after provisioning.
#define NTP_SSID     ""
#define NTP_PASSWORD ""
