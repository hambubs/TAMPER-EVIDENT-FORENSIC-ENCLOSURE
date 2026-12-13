"""Generate a deterministic demonstration log and anchor using the firmware format."""
import csv
import hashlib
import hmac
import json
from datetime import datetime, timezone
from pathlib import Path

from verify import GENESIS

OUT = Path(__file__).parent
KEY = bytes(range(32))  # demonstration only; firmware generates a random NVS key

EVENTS = [
    ("BOOT", "A", "A", "A", 1, 1, 33, 0, 0, 1000, 1),
    ("ARMED", "ADMIN", "NONE", "A", 1, 1, 33, 0, 0, 1000, 0),
    ("HANDOVER_BEGIN", "A", "A", "A", 1, 1, 33, 0, 0, 1000, 0),
    ("SENDER_VERIFIED", "A", "A", "A", 1, 1, 33, 0, 0, 1000, 0),
    ("TRANSFER_AUTHORIZED", "B", "A", "B", 1, 1, 33, 0, 0, 1000, 0),
    ("LID_OPEN_AUTHORIZED", "B", "A", "B", 2, 1, 530, 0, 0, 1000, 0),
    ("EVIDENCE_REMOVED_AUTHORIZED", "B", "A", "B", 2, 0, 1919, 0, 0, 1000, 0),
    ("EVIDENCE_SEATED_AUTHORIZED", "B", "A", "B", 2, 1, 530, 0, 0, 1000, 0),
    ("LID_CLOSED_PENDING", "B", "A", "B", 1, 1, 33, 0, 0, 1000, 0),
    ("CUSTODY_COMMIT", "B", "A", "B", 1, 1, 33, 0, 0, 1000, 0),
    ("SEALED", "B", "B", "B", 1, 1, 33, 0, 0, 1000, 0),
]

rows = []
prev = GENESIS
base_epoch = int(datetime(2026, 12, 10, tzinfo=timezone.utc).timestamp())
for seq, values in enumerate(EVENTS, 1):
    event, actor, custody_from, custody_to, eolr, present, light, ax, ay, az, reset = values
    fields = [str(seq), "1", str(seq * 1000), str(base_epoch + seq), event,
              actor, custody_from, custody_to, str(eolr), str(present), str(light),
              str(ax), str(ay), str(az), str(reset), prev]
    prefix = ",".join(fields)
    entry = hashlib.sha256(("DFIS2|" + prefix).encode()).hexdigest()
    tag = hmac.new(KEY, entry.encode("ascii"), hashlib.sha256).hexdigest()
    rows.append(fields + [entry, tag])
    prev = entry

log_path = OUT / "demo_custody.csv"
with log_path.open("w", newline="", encoding="utf-8") as handle:
    csv.writer(handle).writerows(rows)
anchor = {"seq": 6, "entry_hash": rows[5][16]}
(OUT / "demo_anchor.json").write_text(json.dumps(anchor, indent=2), encoding="utf-8")
print(log_path)
print(OUT / "demo_anchor.json")
print("demo key hex:", KEY.hex())
