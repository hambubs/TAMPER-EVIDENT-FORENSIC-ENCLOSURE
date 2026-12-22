#!/usr/bin/env python3
"""
Generate REPORT.docx for DFIS 26MSDFR022 — Tamper-Evident Forensic Enclosure.
This script creates a comprehensive technical report matching the firmware and documentation.
"""
from __future__ import annotations

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
import datetime
import sys

# ─── Document Setup ──────────────────────────────────────────────────────────
doc = Document()

# Default font
style = doc.styles['Normal']
font = style.font
font.name = 'Calibri'
font.size = Pt(11)
style.paragraph_format.space_after = Pt(6)
style.paragraph_format.line_spacing = 1.15

# Heading styles
for level in range(1, 4):
    hstyle = doc.styles[f'Heading {level}']
    hstyle.font.name = 'Calibri'
    hstyle.font.color.rgb = RGBColor(0x1A, 0x2A, 0x4A)

# Page margins
for section in doc.sections:
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)

# ─── Helper Functions ────────────────────────────────────────────────────────

def add_table(doc, headers, rows, col_widths=None):
    """Add a formatted table to the document."""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header row
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(10)
    # Data rows
    for r_idx, row_data in enumerate(rows):
        for c_idx, val in enumerate(row_data):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = str(val)
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(10)
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Cm(w)
    return table


def add_code_block(doc, text):
    """Add a monospaced code block."""
    p = doc.add_paragraph()
    p.style = 'No Spacing'
    run = p.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.left_indent = Cm(1)


def add_bullet(doc, text, level=0, bold_prefix=None):
    """Add a bullet point with optional bold prefix."""
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Cm(1.27 + level * 1.27)
    if bold_prefix:
        run = p.add_run(bold_prefix)
        run.bold = True
        run.font.size = Pt(11)
        run2 = p.add_run(text)
        run2.font.size = Pt(11)
    else:
        run = p.add_run(text)
        run.font.size = Pt(11)
    return p


# ─── Title Page ──────────────────────────────────────────────────────────────
for _ in range(6):
    doc.add_paragraph()

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run('DFIS 26MSDFR022')
run.bold = True
run.font.size = Pt(36)
run.font.color.rgb = RGBColor(0x1A, 0x2A, 0x4A)

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = subtitle.add_run('Tamper-Evident Forensic Enclosure')
run.font.size = Pt(20)
run.font.color.rgb = RGBColor(0x4A, 0x6A, 0x8A)

doc.add_paragraph()

meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = meta.add_run(f'Technical Report\nGenerated: {datetime.date.today().isoformat()}\nRevision: Production Release\nClassification: UNVERIFIED HARDWARE — FOR BENCH USE ONLY')
run.font.size = Pt(12)
run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

doc.add_page_break()

# ─── Table of Contents Placeholder ───────────────────────────────────────────
doc.add_heading('Table of Contents', level=1)
doc.add_paragraph('(Update field codes in Word: Ctrl+A → F9)')
toc_items = [
    ('1', 'Introduction & Scope'),
    ('2', 'System Architecture'),
    ('3', 'Sensor Suite & Fusion'),
    ('4', 'Custody State Machine'),
    ('5', 'Enclosure & Hardware Design'),
    ('6', 'Calibration Procedures'),
    ('7', 'Custody Flow Walkthrough'),
    ('8', 'Dashboard Access Portal'),
    ('9', 'Offline Verification'),
    ('10', 'Firmware Reference'),
    ('11', 'Security Considerations'),
    ('12', 'Known Limitations & UNVERIFIED Items'),
    ('A', 'Appendix: Pin Map Summary'),
    ('B', 'Appendix: Serial Command Reference'),
    ('C', 'Appendix: CSV Log Format'),
]
for num, title in toc_items:
    p = doc.add_paragraph()
    run = p.add_run(f'{num}  {title}')
    run.font.size = Pt(11)

doc.add_page_break()

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 1: Introduction & Scope
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('1  Introduction & Scope', level=1)

doc.add_paragraph(
    'This document describes the DFIS 26MSDFR022, a portable evidence enclosure that records an '
    'independently verifiable access history for a stored mobile device. An ESP32-S3 inside the '
    'enclosure senses lid opening, internal light, evidence presence, motion, time, and operator '
    'intent, fuses them in a fail-closed custody state machine, and writes each event into an '
    'append-only SHA-256 hash chain on a microSD card.'
)

doc.add_heading('1.1  Purpose', level=2)
doc.add_paragraph(
    'The enclosure provides tamper-evident custody logging for mobile devices in transit or storage. '
    'Every state transition (lid open/close, evidence present/removed, light breach, handover) is '
    'cryptographically chained so that any edit, deletion, reordering, truncation, or rollback of '
    'the log is detectable offline without trusting the device.'
)

doc.add_heading('1.2  Deliverables', level=2)
add_table(doc,
    ['Deliverable', 'Location'],
    [
        ['Enclosure design, geometry, assembly', 'Section 5, images/'],
        ['Firmware (sensing, fusion, custody, hash chain)', 'firmware/main.cpp'],
        ['Offline verifier (integrity & rollback check)', 'verify.py'],
        ['Host dashboard (live serial view)', 'dashboard.py, static/index.html'],
        ['License', 'LICENSE (MIT)'],
    ],
    col_widths=[8, 8]
)

doc.add_heading('1.3  Threat Model', level=2)
doc.add_paragraph(
    'The system assumes the enclosure hardware may be physically accessed by an adversary. '
    'The hash chain and HMAC are designed so that:'
)
add_bullet(doc, 'The device itself is never trusted — verification is offline via verify.py')
add_bullet(doc, 'The HMAC key never leaves the ESP32 NVS (generated on first boot, salted PIN hashes)')
add_bullet(doc, 'NVS anchor (sequence + entry_hash) survives reboot and detects SD rollback')
add_bullet(doc, 'Fail-closed logic: any sensor fault, unauthorized transition, or log error latches RECOVERY_HOLD')
doc.add_paragraph(
    'UNVERIFIED: The physical enclosure tamper resistance (hinge strength, screw placement, '
    'UV glue, etc.) has not been tested against a motivated adversary with tools.'
)

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 2: System Architecture
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('2  System Architecture', level=1)

doc.add_heading('2.1  Block Diagram', level=2)
doc.add_paragraph(
    'The following ASCII diagram shows the data flow from sensors through the custody state machine '
    'to the hash chain and external tools.'
)
add_code_block(doc, """ sensors ──► ESP32-S3 sensor fusion ──► SHA-256 hash chain + HMAC-SHA256 ──► microSD /custody.csv
 (reed, LDR, 4 corner switches,         custody state machine                         │
  IMU, RTC, 4x4 keypad)                              │                                   ▼
                                                  │                         NVS anchor (seq, hash)
                                                  │                                   │
                                                  ▼                                   ▼
                                       dashboard.py (serial, diagnostic)      verify.py (offline)""")

doc.add_heading('2.2  Hardware Platform', level=2)
add_table(doc,
    ['Component', 'Part', 'Interface', 'Address / Pins'],
    [
        ['MCU', 'ESP32-S3 (ESP32-S3-DevKitC-1)', '—', 'Dual-core Xtensa LX7, 240 MHz'],
        ['Lid sensor', 'Reed switch', 'GPIO5 (INPUT_PULLUP)', 'LOW = closed'],
        ['Evidence sensors', '4× corner lever switches', 'GPIO42/41/40/39 (INPUT_PULLUP)', 'LOW = pressed'],
        ['Light sensor', 'GL5528 LDR module', 'GPIO6 (ADC1_CH5, 12-bit)', 'AO pin'],
        ['IMU', 'MPU6050-compatible (WHO_AM_I=0x74)', 'I²C @ 0x69 (AD0=3.3V)', 'SDA=GPIO8, SCL=GPIO9'],
        ['RTC', 'DS3231', 'I²C @ 0x68', 'SDA=GPIO8, SCL=GPIO9'],
        ['Keypad', '4×4 matrix', 'Rows 14/15/16/17, Cols 2/18/21/7', 'Col 3 = GPIO7 (shared)'],
        ['Storage', 'microSD (SPI)', 'SPI CS=10, MOSI=11, SCK=12, MISO=13', '/custody.csv'],
        ['USB-UART', 'CH343 bridge', 'UART0 (Serial0)', 'COM port @ 115200'],
        ['Indicators', 'Green/Red LED, Buzzer', 'GPIO4, GPIO47, GPIO48', 'Buzzer disabled by default'],
    ],
    col_widths=[3.5, 4, 4.5, 5]
)

doc.add_heading('2.3  Software Architecture', level=2)
doc.add_paragraph('The firmware (firmware/main.cpp) runs on Arduino/ESP32 core with these modules:')
add_bullet(doc, 'Sensor polling loop (20 ms lid, 20 ms evidence, 100 ms LDR, 50 ms IMU, 25 ms keypad)')
add_bullet(doc, 'Custody state machine (9 states, fail-closed transitions)')
add_bullet(doc, 'Hash chain logger (SHA-256 + HMAC-SHA256, NVS checkpoint)')
add_bullet(doc, 'Serial command parser (diagnostics, calibration, export)')
add_bullet(doc, 'Security provisioning (HMAC key, salted PIN hashes, lockout)')
add_bullet(doc, 'NTP time sync (optional, one-time, Wi-Fi disabled after)')

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 3: Sensor Suite & Fusion
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('3  Sensor Suite & Fusion', level=1)

doc.add_heading('3.1  Lid Position — Reed Switch (GPIO5)', level=2)
doc.add_paragraph(
    'A single unsupervised reed contact shorts GPIO5 to GND when the lid is closed (magnet present). '
    'The internal pull-up makes an open lid read HIGH. Debounce: 3 consecutive samples at 20 ms '
    '(40–60 ms stable). Events: LID_OPEN_AUTHORIZED, LID_CLOSED_PENDING, UNAUTHORIZED_ENCLOSURE, '
    'OPEN_DURING_AUTH, REOPEN_AFTER_CLOSE.'
)
doc.add_paragraph('UNVERIFIED: Single unsupervised contact — no tamper detection on the reed wire itself.')

doc.add_heading('3.2  Evidence Presence — Four Corner Switches (GPIO42/41/40/39)', level=2)
doc.add_paragraph(
    'Four independent switches at the enclosure floor corners. Each reads LOW when pressed. '
    'A 4-bit mask is maintained: bit 0=SW1, bit 1=SW2, bit 2=SW3, bit 3=SW4. '
    'Only 1111 (0x0F) = FULL = evidence present. Any partial mask (1–3 corners) = EVIDENCE_PARTIAL_MASK, '
    'fails closed, latches RECOVERY_HOLD unless an authorized handover is in progress.'
)
add_table(doc,
    ['Mask', 'State', 'Action'],
    [
        ['0000', 'NONE', 'EVIDENCE_REMOVED / HOLD if not authorized'],
        ['0001–0111', 'PARTIAL_FAULT', 'EVIDENCE_PARTIAL_MASK / HOLD'],
        ['1111', 'FULL', 'EVIDENCE_SEATED / EVIDENCE_SEATED_AUTHORIZED'],
    ],
    col_widths=[3, 4, 8]
)

doc.add_heading('3.3  Internal Light — GL5528 LDR (GPIO6, ADC)', level=2)
doc.add_paragraph(
    'The LDR module AO pin is sampled at 12-bit resolution (0–3300 mV). The module polarity (whether '
    'resistance increases or decreases with light) is UNKNOWN until measured. Calibration captures '
    'DARK and LIGHT reference medians (21 samples each), computes direction, and sets ON/OFF thresholds '
    'at 75% / 55% of span. Minimum span 200 mV required. Calibration persists to NVS (ldrDark, ldrBright). '
    'Light breach is supporting evidence only — never accepted alone as a tamper verdict.'
)
doc.add_paragraph('Commands: LDR DARK, LDR LIGHT, LDR APPLY, LDR STATUS')

doc.add_heading('3.4  Motion — MPU6050-compatible IMU (I²C 0x69)', level=2)
doc.add_paragraph(
    'Polled at 20 Hz (50 ms). Accelerometer ±2 g (16384 LSB/g). Gyro ±250 dps (FS_SEL=0), '
    'assumed 131 LSB/(°/s) — MPU-6050 register-map assumption, UNVERIFIED on WHO_AM_I=0x74 module. '
    'Motion detector: sample-to-sample delta magnitude with hysteresis (ON 120 mg, OFF 60 mg, '
    '3 confirm samples). Motion is an environmental annotation only — NEVER a tamper verdict. '
    'Rate-limited to 10 s between MOTION log entries to protect SD card during transport.'
)
doc.add_paragraph('UNVERIFIED: WHO_AM_I=0x74 is not a standard MPU6050 ID (expected 0x68). Gyro scale, '
                  'accel scale, and register map are assumed compatible but not validated.')

doc.add_heading('3.5  Time — DS3231 RTC (I²C 0x68)', level=2)
doc.add_paragraph(
    'Battery-backed RTC. Lost-power flag logged on boot (RTC_LOST_POWER). Time can be set via serial '
    'TIME <epoch> or one-time NTP (if NTP_SSID configured). All log timestamps use RTC. '
    'Lockout expiry requires valid RTC (≥ 2020-09-13); fail-closed if time invalid.'
)

doc.add_heading('3.6  Operator Intent — 4×4 Keypad (Rows 14/15/16/17, Cols 2/18/21/7)', level=2)
doc.add_paragraph(
    'Custom row-drive/col-read scan (no Keypad library). Rows driven LOW (OUTPUT), columns read with '
    'INPUT_PULLUP. 25 ms scan period, 50 ms debounce. Keys:'
)
add_table(doc,
    ['Key', 'Function'],
    [
        ['0–9', 'PIN digit entry (6 digits)'],
        ['#', 'Submit PIN / Confirm custody (CLOSED_PENDING_CONFIRM)'],
        ['*', 'Start handover (SEALED) / Cancel transfer (SENDER_AUTH, RECEIVER_AUTH, AUTHORIZED_SEALED) / Clear buffer'],
        ['A, B, C, D', 'Reserved (not used in current firmware)'],
    ],
    col_widths=[3, 10]
)
doc.add_paragraph('UNVERIFIED: Keypad wiring uses GPIO7 for Col 3 which is shared with USB-C service port CH343. '
                  'Ensure no electrical conflict when CH343 is connected.')

doc.add_heading('3.7  Sensor Fusion Logic', level=2)
doc.add_paragraph(
    'The custody state machine (Section 4) fuses sensors with these rules:'
)
add_bullet(doc, 'Lid & evidence transitions only accepted as *_AUTHORIZED during active handover')
add_bullet(doc, 'Light breach only authorized during AUTHORIZED_OPEN or CLOSED_PENDING_CONFIRM')
add_bullet(doc, 'Motion never latches HOLD; logged as MOTION or MOTION_AUTHORIZED')
add_bullet(doc, 'Partial evidence mask (1–3 corners) fails closed unless authorized')
add_bullet(doc, '3 failed PIN attempts → 60 s lockout (persists in NVS)')
add_bullet(doc, 'Hold reasons persisted in NVS (key "hold") — survives reboot with cause')

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 4: Custody State Machine
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('4  Custody State Machine', level=1)

doc.add_heading('4.1  States', level=2)
add_table(doc,
    ['State', 'Description', 'Green LED', 'Red LED'],
    [
        ['PROVISIONING', 'First boot or NVS clear; awaits ADMIN PIN to arm', 'OFF', 'OFF'],
        ['SEALED', 'Armed, lid closed, evidence present, log healthy', 'ON', 'OFF'],
        ['SENDER_AUTH', 'Sender entering PIN (60 s window)', 'OFF', 'OFF'],
        ['RECEIVER_AUTH', 'Receiver entering PIN (60 s window)', 'OFF', 'OFF'],
        ['AUTHORIZED_SEALED', 'Transfer authorized, awaiting lid open (60 s)', 'ON', 'OFF'],
        ['AUTHORIZED_OPEN', 'Lid open, authorized transfer in progress (60 s)', 'ON', 'OFF'],
        ['CLOSED_PENDING_CONFIRM', 'Lid closed, awaiting # to commit (60 s)', 'ON', 'OFF'],
        ['RECOVERY_HOLD', 'Tamper/fault latched; requires ADMIN PIN to clear', 'OFF', 'ON'],
    ],
    col_widths=[3.5, 6.5, 2.5, 2.5]
)

doc.add_heading('4.2  State Transitions', level=2)
add_code_block(doc, """PROVISIONING ──(ADMIN PIN + stable)──► SEALED
SEALED ──(*)──► SENDER_AUTH ──(sender PIN)──► RECEIVER_AUTH ──(receiver PIN)──► AUTHORIZED_SEALED
AUTHORIZED_SEALED ──(lid OPEN)──► AUTHORIZED_OPEN ──(lid CLOSED)──► CLOSED_PENDING_CONFIRM
CLOSED_PENDING_CONFIRM ──(#)──► SEALED (custodian = receiver)

Any unauthorized lid/evidence/light/fault ──► RECOVERY_HOLD
RECOVERY_HOLD ──(ADMIN PIN + stable)──► SEALED

Timeouts (60 s): SENDER_AUTH, RECEIVER_AUTH, AUTHORIZED_SEALED → SEALED
                 AUTHORIZED_OPEN, CLOSED_PENDING_CONFIRM → RECOVERY_HOLD (TRANSFER_INCOMPLETE)""")

doc.add_heading('4.3  Event Log Entries', level=2)
doc.add_paragraph('Each state change writes one row to custody.csv. Key event types:')
add_table(doc,
    ['Event', 'When Logged', 'Actor'],
    [
        ['BOOT', 'Every boot (after chain verification)', 'BOOT'],
        ['ARMED', 'Provisioning: ADMIN PIN accepted', 'ADMIN'],
        ['SEALED', 'Normal seal or after custody commit', 'current custodian'],
        ['HANDOVER_BEGIN', 'Sender presses *', 'current custodian'],
        ['SENDER_VERIFIED', 'Sender PIN correct', 'sender (A/B)'],
        ['TRANSFER_AUTHORIZED', 'Receiver PIN correct (≠ sender)', 'receiver (A/B)'],
        ['LID_OPEN_AUTHORIZED', 'Lid opens during AUTHORIZED_SEALED', 'receiver'],
        ['LID_CLOSED_PENDING', 'Lid closes during AUTHORIZED_OPEN', 'receiver'],
        ['CUSTODY_COMMIT', 'Receiver presses # at CLOSED_PENDING_CONFIRM', 'receiver'],
        ['EVIDENCE_SEATED_AUTHORIZED', 'Evidence seated during authorized open', 'receiver'],
        ['EVIDENCE_REMOVED_AUTHORIZED', 'Evidence removed during authorized open', 'receiver'],
        ['LIGHT_AUTHORIZED', 'Light breach during authorized open', 'receiver'],
        ['MOTION_AUTHORIZED', 'Motion during authorized open', 'receiver'],
        ['EVIDENCE_PARTIAL_AUTHORIZED', 'Partial mask during authorized open', 'receiver'],
        ['AUTH_FAIL', 'Wrong PIN (any auth state)', 'UNKNOWN'],
        ['LOCKOUT_START', '3 failed PINs', 'UNKNOWN'],
        ['TRANSFER_CANCEL', '* pressed during auth/transfer', 'current custodian'],
        ['AUTH_OR_TRANSFER_TIMEOUT', '60 s window expired in auth states', 'current custodian'],
        ['TRANSFER_INCOMPLETE', '60 s expired in AUTHORIZED_OPEN/CLOSED_PENDING', 'current custodian'],
        ['UNAUTHORIZED_ENCLOSURE', 'Lid opened in SEALED', 'UNKNOWN'],
        ['OPEN_DURING_AUTH', 'Lid opened in SENDER/RECEIVER_AUTH', 'UNKNOWN'],
        ['REOPEN_AFTER_CLOSE', 'Lid reopened in CLOSED_PENDING_CONFIRM', 'UNKNOWN'],
        ['EVIDENCE_REMOVED', 'Evidence removed in SEALED', 'UNKNOWN'],
        ['EVIDENCE_PARTIAL', 'Partial mask in SEALED', 'UNKNOWN'],
        ['LIGHT_BREACH', 'Light breach in SEALED', 'UNKNOWN'],
        ['ADMIN_ACK', 'ADMIN PIN clears RECOVERY_HOLD', 'ADMIN'],
        ['MPU_ID_UNVERIFIED_0x74', 'Boot: WHO_AM_I=0x74 detected', 'BOOT'],
        ['RTC_LOST_POWER', 'Boot: DS3231 lost power flag', 'BOOT'],
        ['LDR_UNCALIBRATED', 'Boot: no DARK/LIGHT refs in NVS', 'BOOT'],
        ['LOG_FAULT', 'SD open/write/chain error', 'BOOT'],
        ['TIME_SET_SERIAL', 'TIME command accepted', 'SERIAL'],
        ['TIME_SYNC_NTP', 'NTP sync succeeded', 'BOOT'],
        ['ANCHOR_ROLL_FORWARD', 'SD ahead of NVS anchor on boot', 'BOOT'],
    ],
    col_widths=[4, 7, 4]
)

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 5: Enclosure & Hardware Design
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('5  Enclosure & Hardware Design', level=1)

doc.add_heading('5.1  Mechanical Overview', level=2)
doc.add_paragraph(
    'The enclosure is a three-part hinged box (base, lid, rear service panel) with floor locating rails '
    'for the mobile device. The rear panel provides a USB-C service port for the CH343 UART bridge '
    'and exposes GPIO7 for the 4th keypad column. All PCBs mount on standoffs in the base.'
)

doc.add_heading('5.2  USB-C Service Port', level=2)
doc.add_paragraph(
    'A rear-mounted USB-C receptacle connects to a CH343 USB-UART bridge IC. The CH343 TX/RX '
    'connect to ESP32-S3 UART0 (GPIO43/GPIO44), which the firmware remaps to `Serial` (Serial0) '
    'so all console/status output appears on the USB-C COM port at 115200 baud. '
    'This port is used for:'
)
add_bullet(doc, 'Live dashboard serial stream (dashboard.py --port COMx)')
add_bullet(doc, 'Serial command interface (TIME, STATUS, PINS, LDR DARK/LIGHT/APPLY, etc.)')
add_bullet(doc, 'Log export (EXPORT command)')
add_bullet(doc, 'Anchor JSON export (ANCHORJSON command)')
add_bullet(doc, 'Firmware upload (via PlatformIO/ESP-IDF)')
doc.add_paragraph(
    'UNVERIFIED: The USB-C port provides 5V power to the CH343 and ESP32-S3. The enclosure does not '
    'include a USB-PD controller; power negotiation is not implemented. The CH343 VCC must be '
    'compatible with ESP32-S3 3.3V logic (CH343 is 3.3V I/O tolerant).'
)

doc.add_heading('5.3  Keypad 4×4 Matrix Mapping', level=2)
doc.add_paragraph(
    'The 4×4 membrane keypad connects to 8 GPIOs. Row drive (OUTPUT LOW), column read (INPUT_PULLUP). '
    'Column 3 (keys A/B/C/D) uses GPIO7, which is shared with the USB-C service port. '
    'When the CH343 is connected via USB-C, the keypad column 3 may not function reliably. '
    'This is a known hardware constraint.'
)
add_table(doc,
    ['', 'Col 0 (GPIO2)', 'Col 1 (GPIO18)', 'Col 2 (GPIO21)', 'Col 3 (GPIO7)'],
    [
        ['Row 0 (GPIO14)', '1', '2', '3', 'A'],
        ['Row 1 (GPIO15)', '4', '5', '6', 'B'],
        ['Row 2 (GPIO16)', '7', '8', '9', 'C'],
        ['Row 3 (GPIO17)', '*', '0', '#', 'D'],
    ],
    col_widths=[3.5, 3, 3, 3, 3]
)
doc.add_paragraph('Scan firmware: firmware/main.cpp lines 173–200 (scanKeypad function). '
                  'Debounce: 50 ms, scan period: 25 ms.')

doc.add_heading('5.4  PCB & Wiring Summary', level=2)
add_table(doc,
    ['Net', 'ESP32-S3 Pin', 'Destination', 'Notes'],
    [
        ['REED', 'GPIO5', 'Reed switch (lid)', 'NO/C to GND, pull-up internal'],
        ['EVID_SW1', 'GPIO42', 'Corner switch 1', 'INPUT_PULLUP, LOW=pressed'],
        ['EVID_SW2', 'GPIO41', 'Corner switch 2', 'INPUT_PULLUP, LOW=pressed'],
        ['EVID_SW3', 'GPIO40', 'Corner switch 3', 'INPUT_PULLUP, LOW=pressed'],
        ['EVID_SW4', 'GPIO39', 'Corner switch 4', 'INPUT_PULLUP, LOW=pressed'],
        ['LDR_AO', 'GPIO6', 'GL5528 module AO', 'ADC1_CH5, 12-bit'],
        ['I2C_SDA', 'GPIO8', 'DS3231 SDA / MPU6050 SDA', '4.7k pull-up on PCB'],
        ['I2C_SCL', 'GPIO9', 'DS3231 SCL / MPU6050 SCL', '4.7k pull-up on PCB'],
        ['SD_CS', 'GPIO10', 'microSD CS', 'SPI mode'],
        ['SD_MOSI', 'GPIO11', 'microSD MOSI', ''],
        ['SD_SCK', 'GPIO12', 'microSD SCK', ''],
        ['SD_MISO', 'GPIO13', 'microSD MISO', ''],
        ['LED_GREEN', 'GPIO4', 'Green LED (anode)', 'Cathode to GND via 330Ω'],
        ['LED_RED', 'GPIO47', 'Red LED (anode)', 'Cathode to GND via 330Ω'],
        ['BUZZER', 'GPIO48', 'Piezo buzzer', 'Disabled (ENABLE_BUZZER=false)'],
        ['KP_ROW0', 'GPIO14', 'Keypad row 0', 'OUTPUT, drive LOW to scan'],
        ['KP_ROW1', 'GPIO15', 'Keypad row 1', 'OUTPUT, drive LOW to scan'],
        ['KP_ROW2', 'GPIO16', 'Keypad row 2', 'OUTPUT, drive LOW to scan'],
        ['KP_ROW3', 'GPIO17', 'Keypad row 3', 'OUTPUT, drive LOW to scan'],
        ['KP_COL0', 'GPIO2', 'Keypad col 0', 'INPUT_PULLUP'],
        ['KP_COL1', 'GPIO18', 'Keypad col 1', 'INPUT_PULLUP'],
        ['KP_COL2', 'GPIO21', 'Keypad col 2', 'INPUT_PULLUP'],
        ['KP_COL3', 'GPIO7', 'Keypad col 3', 'INPUT_PULLUP, SHARED w/ USB-C'],
        ['UART0_TX', 'GPIO43', 'CH343 RX', 'USB-C service port'],
        ['UART0_RX', 'GPIO44', 'CH343 TX', 'USB-C service port'],
    ],
    col_widths=[2.5, 2.5, 5.5, 4.5]
)

doc.add_heading('5.5  Power', level=2)
doc.add_paragraph(
    'The ESP32-S3 is powered from the CH343 5V output (via USB-C) or an external 5V supply. '
    'On-board LDO regulates to 3.3V for sensors. The DS3231 has a coin cell (CR2032) for RTC backup. '
    'UNVERIFIED: No low-battery monitor for the coin cell; RTC_LOST_POWER flag is the only indicator.'
)

doc.add_heading('5.6  Images', level=2)
doc.add_paragraph('Refer to the images/ directory for the following views:')
add_table(doc,
    ['File', 'Description'],
    [
        ['architecture.png', 'System block diagram'],
        ['assembly.png', 'Assembled enclosure (closed)'],
        ['assembly_open.png', 'Enclosure open, showing internals'],
        ['rear_view.png', 'Rear panel with USB-C service port'],
        ['open_view.png', 'Top-down open view, PCB visible'],
        ['exploded.png', 'Exploded assembly view'],
        ['assembly_animation.gif', 'Animated assembly sequence'],
        ['dashboard.png', 'Dashboard UI screenshot'],
    ],
    col_widths=[4, 10]
)

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 6: Calibration Procedures
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('6  Calibration Procedures', level=1)
doc.add_paragraph(
    'All calibrations are performed via serial commands at 115200 baud on the USB-C service port. '
    'Results persist to ESP32 NVS and survive reboot.'
)

doc.add_heading('6.1  LDR (Light Sensor) Calibration', level=2)
doc.add_paragraph('The GL5528 LDR module polarity and span are unknown until measured. '
                  'Calibration captures two reference points and computes thresholds.')

add_bullet(doc, 'Step 1 — Dark reference:', bold_prefix='Step 1 — Dark reference: ')
doc.add_paragraph('Close the lid in a dark environment (or cover the LDR). Send:', style='List Bullet 2')
add_code_block(doc, 'LDR DARK')
doc.add_paragraph('Response example:', style='List Bullet 2')
add_code_block(doc, 'LDR_DARK_MV=1850 SPAN=-1 CAL=0 ON=0 OFF=0 DIR=0')
doc.add_paragraph('(SPAN=-1 means LIGHT reference not yet captured; CAL=0 = not calibrated)')

add_bullet(doc, 'Step 2 — Light reference:', bold_prefix='Step 2 — Light reference: ')
doc.add_paragraph('Open the lid under the target ambient lighting condition. Send:', style='List Bullet 2')
add_code_block(doc, 'LDR LIGHT')
doc.add_paragraph('Response example:', style='List Bullet 2')
add_code_block(doc, 'LDR_LIGHT_MV=2650 SPAN=800 CAL=1 ON=2330 OFF=2110 DIR=1')
doc.add_paragraph('(SPAN=800 mV ≥ 200 mV minimum → CAL=1, ON=75th percentile, OFF=55th percentile)')

add_bullet(doc, 'Step 3 — Apply / Recompute:', bold_prefix='Step 3 — Apply / Recompute: ')
doc.add_paragraph('If references already exist in NVS (e.g., after reboot), recompute thresholds:', style='List Bullet 2')
add_code_block(doc, 'LDR APPLY')
doc.add_paragraph('Response:', style='List Bullet 2')
add_code_block(doc, 'LDR_APPLY=PASS DARK=1850 LIGHT=2650 SPAN=800 ON=2330 OFF=2110 DIR=1')

add_bullet(doc, 'Step 4 — Status check:', bold_prefix='Step 4 — Status check: ')
add_code_block(doc, 'LDR STATUS')
add_code_block(doc, 'LDR_MV=2600 DARK=1850 LIGHT=2650 SPAN=800 CAL=1 ON=2330 OFF=2110 DIR=1')

doc.add_paragraph('Threshold logic: DIR=1 means LIGHT > DARK (resistance decreases with light). '
                  'Breach = above ON (75%) when DIR=1, below ON when DIR=-1. '
                  'Clear = below OFF (55%) when DIR=1, above OFF when DIR=-1. '
                  'Hysteresis prevents chatter.')

doc.add_heading('6.2  Reed Switch (Lid) — No Calibration Required', level=2)
doc.add_paragraph(
    'The reed switch is a simple digital contact (LOW = closed). Verify with PINS or STATUS command. '
    'No calibration procedure exists. UNVERIFIED: No tamper detection on reed wiring.'
)

doc.add_heading('6.3  MPU6050 (IMU) — Verification & Orientation', level=2)
doc.add_paragraph('The IMU at I²C 0x69 reports WHO_AM_I=0x74 (not standard 0x68). '
                  'No firmware calibration exists for accel/gyro offsets. '
                  'Dashboard provides relative-yaw calibration:')

add_bullet(doc, 'Physical check:', bold_prefix='Physical check: ')
doc.add_paragraph('Rotate enclosure 360° on flat surface; dashboard yaw should show ~360° change.', style='List Bullet 2')
doc.add_paragraph('If yaw drift is excessive, the gyro bias or scale may be wrong.', style='List Bullet 2')

add_bullet(doc, 'Dashboard re-zero:', bold_prefix='Dashboard re-zero: ')
doc.add_paragraph('Place enclosure still and level. Click "Re-zero gyro / yaw" button in UI. '
                  'This restarts stationary zero-rate calibration (20 quiet samples at 10 Hz ≈ 2 s).', style='List Bullet 2')

add_bullet(doc, 'I²C scan:', bold_prefix='I²C scan: ')
doc.add_paragraph('Send I2CSCAN to verify both DS3231 (0x68) and MPU (0x69) respond.', style='List Bullet 2')

doc.add_paragraph('UNVERIFIED: Gyro scale 131 LSB/(°/s) assumes MPU-6050 register map on WHO_AM_I=0x74 module. '
                  'Accel scale 16384 LSB/g assumes ±2g. No factory calibration data available.')

doc.add_heading('6.4  RTC (DS3231) — Time Setting', level=2)
doc.add_paragraph('Two methods to set the RTC:')

add_bullet(doc, 'Serial TIME command:', bold_prefix='Serial TIME command: ')
add_code_block(doc, 'TIME 1734950400   # Unix epoch seconds (example: 2024-12-23 12:00:00 UTC)')
doc.add_paragraph('Response: TIME_SET_SERIAL logged to custody.csv')

add_bullet(doc, 'One-time NTP (compile-time):', bold_prefix='One-time NTP (compile-time): ')
doc.add_paragraph('Set NTP_SSID and NTP_PASSWORD in firmware/secrets.h before build. '
                  'On first boot with Wi-Fi, connects, syncs, writes RTC, disables Wi-Fi. '
                  'Logged as TIME_SYNC_NTP or NTP_TIMEOUT/WIFI_CONNECT_FAILED.')

doc.add_paragraph('Verify with STATUS command — shows RTC time and VALID flag.')

doc.add_heading('6.5  Evidence Corner Switches — No Calibration', level=2)
doc.add_paragraph('Four independent switches. Verify with PINS or STATUS command — shows 4-bit mask '
                  'and individual SW1–SW4 states. No calibration procedure.')

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 7: Custody Flow Walkthrough with PINs
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('7  Custody Flow Walkthrough with PINs', level=1)

doc.add_heading('7.1  Default PINs (from secrets.example.h)', level=2)
add_table(doc,
    ['Role', 'PIN', 'Hash Salt', 'NVS Keys'],
    [
        ['A (Sender)', '111111', 'saltA (16 bytes)', 'hashA (32 bytes)'],
        ['B (Receiver)', '222222', 'saltB (16 bytes)', 'hashB (32 bytes)'],
        ['ADMIN', '999999', 'saltM (16 bytes)', 'hashM (32 bytes)'],
    ],
    col_widths=[3, 3, 4, 4]
)
doc.add_paragraph(
    'PINs are salted with per-role random salts (generated on first boot) and hashed with SHA-256. '
    'The salt and hash are stored in NVS. Changing PINs after provisioning requires clearing the NVS '
    'namespace or generating new salts. The plaintext PINs are never logged.'
)

doc.add_heading('7.2  Complete Handover Scenario', level=2)
doc.add_paragraph('Scenario: Custodian A transfers device to Custodian B.')

doc.add_heading('7.2.1  Initial State: SEALED (Custodian A)', level=3)
doc.add_paragraph('Enclosure is SEALED: green LED on, lid closed, evidence present, log healthy.')

doc.add_heading('7.2.2  Sender Initiates Handover', level=3)
add_code_block(doc, '*                    # Sender presses * on keypad')
doc.add_paragraph('State: SENDER_AUTH (60 s window). Log: HANDOVER_BEGIN.')

doc.add_heading('7.2.3  Sender Authenticates', level=3)
add_code_block(doc, '1 1 1 1 1 1 #        # Sender enters PIN A (111111) + #')
doc.add_paragraph('State: RECEIVER_AUTH (60 s window). Log: SENDER_VERIFIED (actor=A).')

doc.add_heading('7.2.4  Receiver Authenticates', level=3)
add_code_block(doc, '2 2 2 2 2 2 #        # Receiver enters PIN B (222222) + #')
doc.add_paragraph('State: AUTHORIZED_SEALED (60 s window). Log: TRANSFER_AUTHORIZED (actor=B).')

doc.add_heading('7.2.5  Receiver Opens Lid', level=3)
doc.add_paragraph('Receiver physically opens the enclosure lid.')
doc.add_paragraph('State: AUTHORIZED_OPEN (60 s window). Log: LID_OPEN_AUTHORIZED (actor=B).')

doc.add_heading('7.2.6  Evidence Access / Swap', level=3)
doc.add_paragraph('Receiver removes/inserts mobile device. Evidence switches go partial → full.')
doc.add_paragraph('Log: EVIDENCE_REMOVED_AUTHORIZED, EVIDENCE_SEATED_AUTHORIZED (actor=B).')
doc.add_paragraph('Light breach if lid open in light: LIGHT_AUTHORIZED (actor=B).')
doc.add_paragraph('Motion during handling: MOTION_AUTHORIZED (actor=B).')

doc.add_heading('7.2.7  Receiver Closes Lid', level=3)
doc.add_paragraph('Receiver closes the lid.')
doc.add_paragraph('State: CLOSED_PENDING_CONFIRM (60 s window). Log: LID_CLOSED_PENDING (actor=B).')

doc.add_heading('7.2.8  Receiver Confirms Custody Transfer', level=3)
add_code_block(doc, '#                    # Receiver presses # to commit')
doc.add_paragraph('State: SEALED (new custodian = B). Log: CUSTODY_COMMIT (actor=B), SEALED (actor=B).')
doc.add_paragraph('Green LED on. Handover complete.')

doc.add_heading('7.3  Cancellation & Timeouts', level=2)
add_table(doc,
    ['Scenario', 'Key', 'Result', 'Log Entry'],
    [
        ['Cancel during SENDER_AUTH', '*', 'Back to SEALED (same custodian)', 'TRANSFER_CANCEL'],
        ['Cancel during RECEIVER_AUTH', '*', 'Back to SEALED (same custodian)', 'TRANSFER_CANCEL'],
        ['Cancel during AUTHORIZED_SEALED', '*', 'Back to SEALED (same custodian)', 'TRANSFER_CANCEL'],
        ['Timeout in SENDER_AUTH (60s)', '—', 'Back to SEALED', 'AUTH_OR_TRANSFER_TIMEOUT'],
        ['Timeout in RECEIVER_AUTH (60s)', '—', 'Back to SEALED', 'AUTH_OR_TRANSFER_TIMEOUT'],
        ['Timeout in AUTHORIZED_SEALED (60s)', '—', 'Back to SEALED', 'AUTH_OR_TRANSFER_TIMEOUT'],
        ['Timeout in AUTHORIZED_OPEN (60s)', '—', 'RECOVERY_HOLD', 'TRANSFER_INCOMPLETE'],
        ['Timeout in CLOSED_PENDING (60s)', '—', 'RECOVERY_HOLD', 'TRANSFER_INCOMPLETE'],
    ],
    col_widths=[4, 2, 4.5, 4.5]
)

doc.add_heading('7.4  Recovery Hold (Tamper/Fault)', level=2)
doc.add_paragraph('Any unauthorized event (lid open, evidence removed, light breach, log fault, '
                  'MPU read fail, RTC fail, SD fail) latches RECOVERY_HOLD (red LED on). '
                  'The specific cause is stored in NVS ("hold" key) and survives reboot.')
doc.add_paragraph('To clear:')
add_code_block(doc, '9 9 9 9 9 9 #        # ADMIN PIN (999999) + #')
doc.add_paragraph('Requires: lid CLOSED, evidence FULL (1111), log healthy. '
                  'Log: ADMIN_ACK (actor=ADMIN), state → SEALED (custodian unchanged).')

doc.add_heading('7.5  Lockout (3 Failed PINs)', level=2)
doc.add_paragraph('Three consecutive failed PIN attempts in any auth state triggers 60 s lockout. '
                  'Lockout persists in NVS ("lock" key = expiry UTC). '
                  'If RTC invalid at lockout time, lockout remains pending until valid time is set. '
                  'Log: LOCKOUT_START, AUTH_FAIL (×3).')

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 8: Dashboard Access Portal
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('8  Dashboard Access Portal', level=1)

doc.add_heading('8.1  Overview', level=2)
doc.add_paragraph(
    'dashboard.py runs on the host computer (not on the ESP32). It reads the serial diagnostic stream '
    'from the CH343 USB-UART (115200 baud), fuses the fields into a single live state, and serves a '
    'browser-based UI at http://127.0.0.1:8765 (configurable). The UI is implemented in static/index.html '
    'and uses fetch() to poll /api/state at 10 Hz.'
)

doc.add_heading('8.2  Usage', level=2)
add_code_block(doc, '# Live mode (requires hardware on COM6)\npython dashboard.py --port COM6 --http 8765\n\n# Demo mode (no hardware, synthetic tilt stream)\npython dashboard.py --demo --http 8765')
doc.add_paragraph('Dependencies: Python 3.10+, pyserial (requirements.txt).')

doc.add_heading('8.3  UI Panels', level=2)

doc.add_heading('8.3.1  Enclosure Orientation', level=3)
doc.add_paragraph('3D box visualization with three angles:')
add_table(doc,
    ['Angle', 'Source', 'Notes'],
    [
        ['Roll (X)', 'Gravity (static) or gyro (dynamic)', 'Positive = right wing down'],
        ['Pitch (Y)', 'Gravity (static) or gyro (dynamic)', 'Positive = nose up'],
        ['Yaw (Z)', 'Gyro only, zeroed at calibration', 'Relative, drifts, NOT compass heading'],
    ],
    col_widths=[3, 5, 7]
)
doc.add_paragraph('Static gate: MOTION_CLASS=STABLE and |a| 800–1250 mg. '
                  'During handling, all three axes are gyro-propagated (not gravity-verified). '
                  'Click "Re-zero gyro / yaw" to restart stationary calibration.')

doc.add_heading('8.3.2  Fused Sensor State', level=3)
doc.add_paragraph('Grid of cards showing live values:')
add_table(doc,
    ['Card', 'Fields', 'Color Coding'],
    [
        ['MPU acceleration', 'X/Y/Z mg, |a|', '—'],
        ['Gyro raw ticks', 'X/Y/Z raw, bias, cal progress', '—'],
        ['Motion', 'Class + Δ mg', 'Green=STABLE, Yellow=HANDLED, Red=IMPACT_POSSIBLE'],
        ['RTC time', 'Device time + valid flag', 'Green=TICKING, Red=NO_ACK'],
        ['Light breach', 'DARK / BRIGHT_POSSIBLE', 'Green=DARK, Red=BRIGHT_POSSIBLE'],
        ['Lid reed', 'OPEN / CLOSED', 'Green=CLOSED, Red=OPEN'],
        ['Evidence switches', 'Mask (0000–1111) + chain', 'Green=FULL, Yellow=ONE_CORNER, Red=PARTIAL_FAULT'],
        ['LDR mV / span', 'Current mV, calibrated span', '—'],
        ['Keypad', 'Last key pressed', '—'],
        ['MPU identity', 'WHO_AM_I value', 'Red=UNVERIFIED (0x74)'],
        ['SD / LEDs', 'SD status, LED states', '—'],
    ],
    col_widths=[3.5, 5, 6.5]
)

doc.add_heading('8.3.3  Recent Serial Output', level=3)
doc.add_paragraph('Scrolling log of raw diagnostic lines from the device (not hash-chained, '
                  'not part of evidence chain).')

doc.add_heading('8.4  HTTP API', level=2)
add_table(doc,
    ['Endpoint', 'Method', 'Description'],
    [
        ['/api/state', 'GET', 'Full fused state JSON (see SensorState.as_json())'],
        ['/api/log', 'GET', 'Recent serial log lines only'],
        ['/api/calibrate', 'POST', 'Restart gyro zero-rate calibration'],
        ['/', 'GET', 'Serve static/index.html'],
    ],
    col_widths=[3, 2, 10]
)

doc.add_heading('8.5  Orientation Disclaimer', level=2)
doc.add_paragraph(
    'UNVERIFIED: The fitted IMU reports WHO_AM_I=0x74 (not MPU-6050 standard 0x68). '
    'Gyro scale 131 LSB/(°/s) is an MPU-6050 register-map assumption. '
    'A physical 360° check is required. Yaw is relative to calibration zero and drifts — '
    'it is NOT a compass heading. Roll/pitch are gravity-referenced only when the static '
    'gate passes. Absolute heading requires a magnetometer, which this build does not have. '
    'Position, direction of travel, distance, and velocity CANNOT be derived from this data.'
)

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 9: Offline Verification
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('9  Offline Verification', level=1)

doc.add_heading('9.1  Purpose', level=2)
doc.add_paragraph(
    'verify.py recomputes the SHA-256 hash chain and HMAC-SHA256 tags from an exported custody.csv '
    'and compares the result against the NVS anchor (sequence + entry_hash). The device is never trusted; '
    'any edit, deletion, reordering, truncation, or rollback is detected.'
)

doc.add_heading('9.2  Data Collection', level=2)
doc.add_paragraph('Three artifacts are needed from the device:')

add_bullet(doc, 'custody.csv:', bold_prefix='custody.csv: ')
doc.add_paragraph('Send EXPORT command over serial, capture output to file.', style='List Bullet 2')

add_bullet(doc, 'anchor.json:', bold_prefix='anchor.json: ')
doc.add_paragraph('Send ANCHORJSON command, save output as JSON file with {"seq": N, "entry_hash": "..."}.', style='List Bullet 2')

add_bullet(doc, 'HMAC key (optional):', bold_prefix='HMAC key (optional): ')
doc.add_paragraph('32-byte key from NVS ("hmac" key) or from secrets.h if known. '
                  'Provided as 64 hex characters via --key-hex.', style='List Bullet 2')

doc.add_heading('9.3  Usage', level=2)
add_code_block(doc, '# Full verification with HMAC and anchor\npython verify.py custody.csv --key-hex <64 hex chars> --anchor-json anchor.json\n\n# Chain only (no HMAC, no anchor)\npython verify.py custody.csv\n\n# With anchor only (detects rollback/truncation)\npython verify.py custody.csv --anchor-json anchor.json\n\n# Machine-readable JSON output\npython verify.py custody.csv --key-hex <...> --anchor-json anchor.json --json')
doc.add_paragraph('Exit code: 0 = PASS, 1 = FAIL.')

doc.add_heading('9.4  Verification Logic', level=2)
doc.add_paragraph('For each row (1-indexed):')
add_bullet(doc, 'seq must equal row index (no gaps)')
add_bullet(doc, 'prev_hash (field 16) must equal previous row\'s entry_hash (field 17); row 1 uses genesis')
add_bullet(doc, 'entry_hash (field 17) = SHA256("DFIS2|" + first 16 fields joined by commas)')
add_bullet(doc, 'hmac (field 18) = HMAC-SHA256(key, entry_hash_hex_lowercase) — if key provided')
add_bullet(doc, 'If anchor provided: anchor entry_hash must match row[anchor_seq-1][16]; SD cannot have more rows than anchor without PASS_WITH_SD_AHEAD')

doc.add_heading('9.5  Genesis & Hash Format', level=2)
add_code_block(doc, 'GENESIS = SHA256("DFIS-26MSDFR022-GENESIS-v2")\n    = 3b8c... (64 hex chars)\n\nPrefix for row N = fields 0–15 joined by ","\nEntry hash = SHA256("DFIS2|" + prefix)\nHMAC = HMAC-SHA256(key, entry_hash_hex)')

doc.add_heading('9.6  Failure Modes Detected', level=2)
add_table(doc,
    ['Failure Type', 'Description', 'verify.py Kind'],
    [
        ['Seq gap', 'Missing or duplicate sequence numbers', 'seq_gap'],
        ['Broken link', 'prev_hash ≠ previous entry_hash', 'broken_link'],
        ['Hash mismatch', 'Recomputed entry_hash ≠ stored entry_hash', 'hash_mismatch'],
        ['HMAC mismatch', 'HMAC ≠ HMAC(key, entry_hash)', 'hmac_mismatch'],
        ['Wrong genesis', 'Row 1 prev_hash ≠ GENESIS', 'unknown_genesis'],
        ['Truncation', 'Anchor seq > file length', 'truncated'],
        ['Rollback/fork', 'Anchor seq exists but hash differs', 'fork'],
        ['SD ahead', 'File has valid rows beyond anchor', 'PASS_WITH_SD_AHEAD (warning)'],
    ],
    col_widths=[3, 6.5, 3.5]
)

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 10: Firmware Reference
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('10  Firmware Reference', level=1)

doc.add_heading('10.1  Build', level=2)
add_code_block(doc, '# Copy secrets template\ncopy firmware\\secrets.example.h firmware\\secrets.h\n# Edit secrets.h with PINs, optional NTP credentials\n\ncd firmware\npio run -e esp32-s3-devkitc-1\n\n# Upload (via USB-C service port)\npio run -e esp32-s3-devkitc-1 -t upload')
doc.add_paragraph('PlatformIO: firmware/platformio.ini. Target: esp32-s3-devkitc-1. '
                  'Framework: Arduino. USB CDC on boot enabled (ARDUINO_USB_CDC_ON_BOOT=1).')

doc.add_heading('10.2  Key Constants', level=2)
add_table(doc,
    ['Constant', 'Value', 'Description'],
    [
        ['AUTH_WINDOW_MS', '60000', 'PIN entry / transfer window (60 s)'],
        ['MAX_AUTH_FAILURES', '3', 'Failed PINs before lockout'],
        ['LOCKOUT_SECONDS', '60', 'Lockout duration'],
        ['LDR_MIN_SPAN_MV', '200', 'Minimum DARK–LIGHT span for calibration'],
        ['LDR_ON_PERCENT', '75', 'Breach threshold (% of span)'],
        ['LDR_OFF_PERCENT', '55', 'Clear threshold (% of span)'],
        ['MPU_DELTA_ON_MG', '120', 'Motion detector ON threshold'],
        ['MPU_DELTA_OFF_MG', '60', 'Motion detector OFF threshold'],
        ['MOTION_LOG_MIN_MS', '10000', 'Minimum interval between MOTION logs'],
        ['KP_SCAN_MS', '25', 'Keypad scan period'],
        ['KP_DEBOUNCE_MS', '50', 'Keypad debounce'],
        ['GENESIS', '"DFIS-26MSDFR022-GENESIS-v2"', 'Hash chain seed'],
    ],
    col_widths=[4, 3, 8]
)

doc.add_heading('10.3  CSV Log Format (18 Fields)', level=2)
add_table(doc,
    ['#', 'Field', 'Type', 'Description'],
    [
        ['1', 'seq', 'uint32', 'Monotonic sequence (1, 2, 3…)'],
        ['2', 'boot_count', 'uint32', 'Boot counter (persists in NVS)'],
        ['3', 'uptime_ms', 'uint64', 'esp_timer_get_time() / 1000 at log time'],
        ['4', 'utc', 'uint32', 'RTC unix epoch seconds'],
        ['5', 'event', 'string', 'Event name (BOOT, SEALED, LID_OPEN_AUTHORIZED, etc.)'],
        ['6', 'actor', 'string', 'A, B, ADMIN, BOOT, UNKNOWN, SERIAL'],
        ['7', 'custody_from', 'string', 'Custodian before transition'],
        ['8', 'custody_to', 'string', 'Custodian after transition'],
        ['9', 'lid', '0/1', '1=closed, 2=open (matches LidState enum)'],
        ['10', 'evidence_present', '0/1', '1=full mask (1111)'],
        ['11', 'light_mv', 'int', 'LDR millivolts at log time'],
        ['12', 'ax', 'int', 'Accel X (mg)'],
        ['13', 'ay', 'int', 'Accel Y (mg)'],
        ['14', 'az', 'int', 'Accel Z (mg)'],
        ['15', 'reset_reason', 'int', 'esp_reset_reason() (only on BOOT, else 0)'],
        ['16', 'prev_hash', 'hex64', 'Previous row entry_hash (genesis for row 1)'],
        ['17', 'entry_hash', 'hex64', 'SHA256("DFIS2|" + fields 1–16)'],
        ['18', 'hmac', 'hex64', 'HMAC-SHA256(key, entry_hash)'],
    ],
    col_widths=[1, 3, 2.5, 8.5]
)

doc.add_heading('10.4  NVS Keys', level=2)
add_table(doc,
    ['Key', 'Type', 'Description'],
    [
        ['hmac', 'bytes(32)', 'HMAC-SHA256 key (generated first boot)'],
        ['saltA/saltB/saltM', 'bytes(16)', 'Per-role PIN salts'],
        ['hashA/hashB/hashM', 'bytes(32)', 'Salted SHA-256 PIN hashes'],
        ['cust', 'char', 'Current custodian (A/B/M)'],
        ['fails', 'uchar', 'Consecutive auth failures (0–3)'],
        ['lock', 'uint32', 'Lockout expiry UTC (0=none, 1=pending valid RTC)'],
        ['boot', 'uint32', 'Boot counter'],
        ['anchor', 'string', '"seq,entry_hash" checkpoint'],
        ['armed', 'bool', 'True after provisioning'],
        ['tamper', 'bool', 'True if RECOVERY_HOLD latched'],
        ['fault', 'bool', 'True if log fault latched'],
        ['hold', 'string', 'Specific hold reason (persists cause)'],
        ['ldrDark/ldrBright', 'int', 'LDR calibration references (mV)'],
    ],
    col_widths=[3, 2.5, 9.5]
)

doc.add_heading('10.5  Serial Diagnostics (Output Lines)', level=2)
doc.add_paragraph('Key diagnostic lines emitted by firmware (for dashboard parsing):')
add_table(doc,
    ['Line Prefix', 'Content'],
    [
        ['BOOT_HELLO 26MSDFR022', 'Boot banner with chip revision'],
        ['STAGE <name>', 'Custody state name'],
        ['MPU_ACCEL_MG=x,y,z UP_MS=ms', 'Accelerometer at 10 Hz'],
        ['MPU_GYRO_RAW=x,y,z UP_MS=ms', 'Gyro raw ticks at 10 Hz'],
        ['MPU_GYRO_STATUS=READ_FAILED', 'Gyro read error'],
        ['MPU_ID_UNVERIFIED=0x74', 'WHO_AM_I unexpected'],
        ['RTC_STATUS=ACK_AT_0x68 / TICKING / NO_ACK / READ_FAILED', 'RTC status'],
        ['REED=OPEN/CLOSED', 'Lid state'],
        ['CHAIN=FULL/PARTIAL_FAULT/NONE/ONE_CORNER', 'Evidence chain state'],
        ['MOTION_CLASS=STABLE/HANDLED/IMPACT_POSSIBLE DELTA_MG=n', 'Motion classification'],
        ['SWITCH_MASK=0000/1111/… SW1=n SW2=n SW3=n SW4=n', 'Evidence switches'],
        ['LDR_MV=mv SPAN=span LIGHT=DARK/BRIGHT_POSSIBLE', 'LDR reading'],
        ['KEY_DOWN=x / KEY_UP', 'Keypad press/release'],
        ['SD_STATUS=WRITE_READ_OK/NO_CARD/INIT_FAILED', 'SD health'],
        ['LEDS GREEN=n RED=n', 'LED states'],
        ['CUSTODY_RTC_TIME=YYYY-MM-DD HH:MM:SS VALID=n ...', 'Fused custody status'],
        ['PINS REED_RAW=n LID=n LDR_MV=n LDR_CAL=n ...', 'PINS command response'],
        ['ANCHOR,seq,hash,utc', 'NVS anchor checkpoint'],
    ],
    col_widths=[4.5, 10.5]
)

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 11: Security Considerations
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('11  Security Considerations', level=1)

doc.add_heading('11.1  Cryptographic Design', level=2)
add_bullet(doc, 'Hash chain: SHA-256 over "DFIS2|" + first 16 CSV fields. Genesis: SHA-256("DFIS-26MSDFR022-GENESIS-v2").')
add_bullet(doc, 'HMAC: HMAC-SHA256 over lowercase hex entry_hash, key = 32-byte random from ESP32 TRNG (esp_random).')
add_bullet(doc, 'PIN storage: Salted SHA-256 (salt + role + "|" + PIN). Per-role unique 16-byte salts.')
add_bullet(doc, 'Key persistence: HMAC key and PIN hashes in ESP32 NVS (encrypted flash).')
add_bullet(doc, 'Anchor checkpoint: (seq, entry_hash) written to NVS atomically after each SD append.')

doc.add_heading('11.2  Fail-Closed Properties', level=2)
add_bullet(doc, 'Any sensor fault (SD, RTC, MPU, log chain) → RECOVERY_HOLD (red LED, tamper flag)')
add_bullet(doc, 'Unauthorized lid/evidence/light → RECOVERY_HOLD with specific cause persisted')
add_bullet(doc, '3 failed PINs → 60 s lockout (persists across reboot)')
add_bullet(doc, 'Lockout without valid RTC → remains pending until time is set (fail-closed)')
add_bullet(doc, 'Partial evidence mask (1–3 corners) → treated as evidence absent, fails closed')
add_bullet(doc, 'NVS hold reason survives reboot — cause not lost on power cycle')

doc.add_heading('11.3  Physical Security (UNVERIFIED)', level=2)
doc.add_paragraph('The following have NOT been validated against a motivated adversary:')
add_bullet(doc, 'Enclosure hinge and latch tamper resistance')
add_bullet(doc, 'Reed switch wiring — single unsupervised contact')
add_bullet(doc, 'Evidence switch mounting — could be shimmed or bypassed')
add_bullet(doc, 'LDR module — easily covered or blinded')
add_bullet(doc, 'USB-C service port — provides direct UART access to firmware commands')
add_bullet(doc, 'microSD card — physically removable; chain verification detects rollback but not theft')
add_bullet(doc, 'ESP32-S3 flash — NVS encryption depends on efuse configuration (not verified enabled)')

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 12: Known Limitations & UNVERIFIED Items
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('12  Known Limitations & UNVERIFIED Items', level=1)

doc.add_paragraph('Items marked UNVERIFIED throughout this report are collected here:')

unverified = [
    ('IMU Identity', 'WHO_AM_I=0x74 ≠ standard MPU6050 (0x68). Gyro scale 131 LSB/(°/s), accel scale 16384 LSB/g, and register map assumed compatible but not validated.'),
    ('Gyro Scale', '131 LSB/(°/s) is MPU-6050 register-map assumption. Physical 360° check required.'),
    ('Accel Scale', '±2g / 16384 LSB/g assumed. No factory calibration.'),
    ('LDR Polarity', 'GL5528 module AO polarity (resistance vs light) unknown until measured. Firmware auto-detects direction from DARK vs LIGHT refs.'),
    ('LDR Calibration', 'Thresholds at 75%/55% of span are arbitrary diagnostic choices, not calibrated spec limits.'),
    ('Reed Switch', 'Single unsupervised contact — no tamper detection on wiring.'),
    ('Evidence Switches', 'Mechanical lever switches could be shimmed or bypassed. Partial mask (1–3 corners) fails closed but may not detect all tamper.'),
    ('Enclosure Physical', 'Hinge strength, screw security, UV glue, tamper-evident seals not tested.'),
    ('USB-C Port', 'CH343 provides direct UART access to all serial commands. No authentication on serial port.'),
    ('microSD', 'Physically removable. Chain verification detects rollback/truncation but not card swap without anchor.'),
    ('NVS Encryption', 'ESP32-S3 NVS encryption depends on efuse config; not verified enabled in this build.'),
    ('Buzzer', 'GPIO48 buzzer disabled by default (ENABLE_BUZZER=false); not tested for interference.'),
    ('Keypad GPIO7 Conflict', 'Col 3 (keys A/B/C/D) shares GPIO7 with USB-C service port. May not function when CH343 connected.'),
    ('NTP Provisioning', 'One-time Wi-Fi NTP sync optional; Wi-Fi disabled after. Not tested in production.'),
    ('Orientation Yaw', 'Relative yaw only, drifts, NOT a compass heading. No magnetometer.'),
    ('Orientation Roll/Pitch', 'Gravity-referenced only when static gate passes (STABLE, |a| 800–1250 mg).'),
    ('Motion Detection', 'Provisional thresholds (120/60 mg delta). Not calibrated to enclosure mechanical response.'),
    ('Coin Cell Monitor', 'No low-battery monitor for DS3231 CR2032; only RTC_LOST_POWER flag on boot.'),
]

for title, desc in unverified:
    p = doc.add_paragraph()
    run = p.add_run(f'{title}: ')
    run.bold = True
    run.font.size = Pt(11)
    run2 = p.add_run(desc)
    run2.font.size = Pt(11)

# ═══════════════════════════════════════════════════════════════════════════════
# APPENDIX A: Pin Map Summary
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_page_break()
doc.add_heading('Appendix A: Pin Map Summary', level=1)
add_table(doc,
    ['GPIO', 'Function', 'Direction', 'Notes'],
    [
        ['2', 'Keypad Col 0', 'INPUT_PULLUP', ''],
        ['4', 'Green LED', 'OUTPUT', 'Anode, cathode via 330Ω to GND'],
        ['5', 'Reed Switch', 'INPUT_PULLUP', 'LOW = closed'],
        ['6', 'LDR AO', 'ADC INPUT', 'ADC1_CH5, 12-bit'],
        ['7', 'Keypad Col 3', 'INPUT_PULLUP', 'SHARED: USB-C service port'],
        ['8', 'I²C SDA', 'I²C', 'DS3231 (0x68) + MPU (0x69)'],
        ['9', 'I²C SCL', 'I²C', 'DS3231 (0x68) + MPU (0x69)'],
        ['10', 'SD CS', 'OUTPUT', 'SPI'],
        ['11', 'SD MOSI', 'OUTPUT', 'SPI'],
        ['12', 'SD SCK', 'OUTPUT', 'SPI'],
        ['13', 'SD MISO', 'INPUT', 'SPI'],
        ['14', 'Keypad Row 0', 'OUTPUT', 'Drive LOW to scan'],
        ['15', 'Keypad Row 1', 'OUTPUT', 'Drive LOW to scan'],
        ['16', 'Keypad Row 2', 'OUTPUT', 'Drive LOW to scan'],
        ['17', 'Keypad Row 3', 'OUTPUT', 'Drive LOW to scan'],
        ['18', 'Keypad Col 1', 'INPUT_PULLUP', ''],
        ['21', 'Keypad Col 2', 'INPUT_PULLUP', ''],
        ['39', 'Evidence SW4', 'INPUT_PULLUP', 'LOW = pressed'],
        ['40', 'Evidence SW3', 'INPUT_PULLUP', 'LOW = pressed'],
        ['41', 'Evidence SW2', 'INPUT_PULLUP', 'LOW = pressed'],
        ['42', 'Evidence SW1', 'INPUT_PULLUP', 'LOW = pressed'],
        ['43', 'UART0 TX', 'OUTPUT', 'CH343 RX (USB-C)'],
        ['44', 'UART0 RX', 'INPUT', 'CH343 TX (USB-C)'],
        ['47', 'Red LED', 'OUTPUT', 'Anode, cathode via 330Ω to GND'],
        ['48', 'Buzzer', 'OUTPUT', 'Disabled (ENABLE_BUZZER=false)'],
    ],
    col_widths=[1.5, 3.5, 2.5, 7.5]
)

# ═══════════════════════════════════════════════════════════════════════════════
# APPENDIX B: Serial Command Reference
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('Appendix B: Serial Command Reference', level=1)
add_table(doc,
    ['Command', 'Args', 'Description', 'Example'],
    [
        ['TIME', '<epoch>', 'Set RTC from Unix epoch', 'TIME 1734950400'],
        ['STATUS', '—', 'Fused state summary', 'STATUS'],
        ['PINS', '—', 'Raw pin diagnostics', 'PINS'],
        ['MPU', '—', 'IMU status', 'MPU'],
        ['LDR DARK', '—', 'Capture dark reference', 'LDR DARK'],
        ['LDR LIGHT', '—', 'Capture light reference', 'LDR LIGHT'],
        ['LDR APPLY', '—', 'Recompute thresholds from NVS', 'LDR APPLY'],
        ['LDR STATUS', '—', 'Show LDR cal state', 'LDR STATUS'],
        ['I2CSCAN', '—', 'Scan I²C bus', 'I2CSCAN'],
        ['HEALTH', '—', 'One-line health check', 'HEALTH'],
        ['ANCHORJSON', '—', 'Export NVS anchor for verify.py', 'ANCHORJSON'],
        ['EXPORT', '—', 'Stream custody.csv to serial', 'EXPORT'],
        ['KPTEST', '—', 'Keypad diagnostic (drive rows)', 'KPTEST'],
        ['KPTEST2', '—', 'Keypad transpose (drive cols)', 'KPTEST2'],
        ['KPTEST3', '—', 'Monitor all 8 KP GPIOs', 'KPTEST3'],
        ['KPTEST4', '—', 'Diagnostic scan (stage06 style)', 'KPTEST4'],
        ['KPTEST5', '—', 'Transpose of KPTEST4', 'KPTEST5'],
    ],
    col_widths=[2.5, 1.5, 6.5, 4.5]
)

# ═══════════════════════════════════════════════════════════════════════════════
# APPENDIX C: CSV Log Format Detail
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_heading('Appendix C: CSV Log Format Detail', level=1)
doc.add_paragraph('File: /custody.csv on microSD. One row per event. 18 comma-separated fields.')
doc.add_paragraph('Example row (wrapped for readability):')
add_code_block(doc, '1,1,123456789,1734950400,BOOT,BOOT,BOOT,BOOT,2,1,1850,12,-45,987,24,'
'dfis2genesis...,a1b2c3d4...,deadbeef...')
doc.add_paragraph('Field-by-field: (see Section 10.3 for table)')
doc.add_paragraph('Entry hash verification (Python):')
add_code_block(doc, 'import hashlib, hmac\n\ndef verify_row(row, prev_hash, key=None):\n    prefix = ",".join(row[:16])\n    entry_hash = hashlib.sha256(b"DFIS2|" + prefix.encode()).hexdigest()\n    if entry_hash != row[16]:\n        return False, "hash_mismatch"\n    if row[15] != prev_hash:\n        return False, "broken_link"\n    if key:\n        mac = hmac.new(key, entry_hash.encode(), hashlib.sha256).hexdigest()\n        if not hmac.compare_digest(mac, row[17]):\n            return False, "hmac_mismatch"\n    return True, entry_hash')

# ─── Save ────────────────────────────────────────────────────────────────────
output_path = 'REPORT.docx'
doc.save(output_path)
print(f'Generated {output_path}')
print(f'Sections: 12 + 3 appendices')
print(f'UNVERIFIED items documented: {len(unverified)}')