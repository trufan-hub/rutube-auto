import unittest
from datetime import datetime, timezone
from epg_schedule import merge_schedule, coverage

def row(start, stop, title, desc="", subtitle="", genres=()):
    return (start, stop, title, "ru", desc, "ru", subtitle, "ru", genres)

class EpgScheduleTests(unittest.TestCase):
    def test_extension_and_conflict(self):
        a = row("20261210000000 +0000", "20261211000000 +0000", "A")
        dup = row("20261210030000 +0300", "20261211030000 +0300", "A", "Description")
        b = row("20261211000000 +0000", "20261212000000 +0000", "B")
        conflict = row("20261210230000 +0000", "20261211010000 +0000", "Wrong")
        result = merge_schedule([a], [b, conflict, dup], str.casefold)
        self.assertEqual([x[2] for x in result], ["A", "B"])
        self.assertEqual(result[0][4], "Description")
        now = datetime(2026, 12, 10, tzinfo=timezone.utc)
        self.assertEqual(coverage({"a": result}, now)["channels_48h"], 1)

    def test_gap_not_counted_as_continuous(self):
        now = datetime(2026, 12, 10, tzinfo=timezone.utc)
        distant = row("20261215000000 +0000", "20261216000000 +0000", "Later")
        self.assertEqual(coverage({"a": [distant]}, now)["channels_24h"], 0)

    def test_invalid_times(self):
        bad = row("invalid", "20261212000000 +0000", "Invalid")
        self.assertEqual(merge_schedule([], [bad], str.casefold), [])

if __name__ == "__main__":
    unittest.main()
