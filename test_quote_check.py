import unittest
from datetime import datetime
from quote_check import HK, expected_minutes, audit_bars, audit_ticks, audit_depth, ms

def time(h, m):
    return datetime(2026, 12, 11, h, m, tzinfo=HK)

class TestAudit(unittest.TestCase):
    def test_sessions_exclude_lunch_and_unfinished_bar(self):
        got = expected_minutes(time(13, 1))
        self.assertEqual(len(got), 151)
        self.assertNotIn(ms(time(12, 0)), got)
        self.assertIn(ms(time(13, 0)), got)
        self.assertNotIn(ms(time(13, 1)), got)

    def test_bar_gap_is_not_called_a_feed_loss(self):
        a, b = ms(time(9, 30)), ms(time(9, 31))
        got = audit_bars([{"time": a}, {"time": a}], {a, b})
        self.assertEqual(got["duplicate_rows"], 1)
        self.assertEqual(got["missing_minutes"], 1)
        self.assertEqual(got["first_missing_hkt"], ["2026-12-11T09:31:00+08:00"])

    def test_tick_gap_scoped_to_returned_sample(self):
        t = ms(time(14, 0))
        got = audit_ticks([{"index": 10, "time": t}, {"index": 12, "time": t+1000}, {"index": 12, "time": t+1000}], t+1700, time(14,0).date())
        self.assertEqual(got["missing_indices_between_first_and_last"], 1)
        self.assertEqual(got["duplicate_indices"], 1)
        self.assertEqual(got["latest_trade_age_ms"], 700)

    def test_depth_reports_locked_quote_as_observed(self):
        got = audit_depth({"bids": [(25, 100, 1)], "asks": [(25, 200, 1)]})
        self.assertEqual(got["spread_hkd"], 0)
        self.assertIsNone(got["exchange_timestamp_ms"])

if __name__ == "__main__":
    unittest.main()
