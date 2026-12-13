import hashlib
import hmac
import unittest

from verify import GENESIS, Failure, verify_rows

KEY = bytes(range(32))


def make_rows(count=6):
    rows = []
    prev = GENESIS
    for i in range(1, count + 1):
        fields = [
            str(i), "1", str(i * 1000), "1765400000", "SEALED", "A", "A", "A",
            "1", "1", "33", "0", "0", "1000", "0", prev,
        ]
        prefix = ",".join(fields)
        entry = hashlib.sha256(("DFIS2|" + prefix).encode()).hexdigest()
        tag = hmac.new(KEY, entry.encode("ascii"), hashlib.sha256).hexdigest()
        rows.append(fields + [entry, tag])
        prev = entry
    return rows


class VerifierTests(unittest.TestCase):
    def assert_kind(self, rows, kind, key=KEY, anchor=None):
        ok, result = verify_rows(rows, key, anchor)
        self.assertFalse(ok)
        self.assertIsInstance(result, Failure)
        self.assertEqual(kind, result.kind)

    def test_valid_chain(self):
        ok, result = verify_rows(make_rows(), KEY)
        self.assertTrue(ok, result)

    def test_edit_payload(self):
        rows = make_rows()
        rows[3][10] = "34"
        self.assert_kind(rows, "hash_mismatch")

    def test_delete_record(self):
        rows = make_rows()
        del rows[2]
        self.assert_kind(rows, "seq_gap")

    def test_reorder_records(self):
        rows = make_rows()
        rows[2], rows[3] = rows[3], rows[2]
        self.assert_kind(rows, "seq_gap")

    def test_wrong_key(self):
        self.assert_kind(make_rows(), "hmac_mismatch", key=bytes(32))

    def test_bad_genesis(self):
        rows = make_rows()
        rows[0][15] = "0" * 64
        self.assert_kind(rows, "unknown_genesis")

    def test_truncated_against_anchor(self):
        rows = make_rows()
        anchor = {"seq": 6, "entry_hash": rows[5][16]}
        self.assert_kind(rows[:4], "truncated", anchor=anchor)

    def test_rollback_against_anchor(self):
        rows = make_rows()
        anchor = {"seq": 6, "entry_hash": rows[5][16]}
        self.assert_kind(rows[:4], "truncated", anchor=anchor)

    def test_fork_against_anchor(self):
        rows = make_rows()
        anchor = {"seq": 3, "entry_hash": "0" * 64}
        self.assert_kind(rows, "fork", anchor=anchor)

    def test_sd_ahead_is_valid_unique_tail(self):
        rows = make_rows()
        anchor = {"seq": 3, "entry_hash": rows[2][16]}
        ok, result = verify_rows(rows, KEY, anchor)
        self.assertTrue(ok)
        self.assertIn("SD_AHEAD", result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
