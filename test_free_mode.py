import unittest
from datetime import date
from quote_check import build_client, dated_bar_parameters, is_nonempty_history

class TestFreeMode(unittest.TestCase):
    def test_client_does_not_take_over_device(self):
        # Exercise the injection boundary without contacting Tiger.
        def fake_factory(config, *, is_grab_permission=True):
            return config, is_grab_permission
        self.assertEqual(build_client(fake_factory, "config"), ("config", False))

    def test_dated_request_does_not_mix_pagination_or_time_bounds(self):
        adj = object()
        got = dated_bar_parameters(date(2026, 12, 11), adj)
        self.assertEqual(got, {"period": "1min", "date": "20261211", "right": adj})

    def test_empty_response_does_not_pass(self):
        self.assertFalse(is_nonempty_history({"data":{"rows":0}}))
        self.assertFalse(is_nonempty_history({"error_type":"TimeoutError"}))
        self.assertTrue(is_nonempty_history({"data":{"rows":1}}))

if __name__ == "__main__":
    unittest.main()
