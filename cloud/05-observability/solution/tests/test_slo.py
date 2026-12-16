import unittest

from obskit import budget_consumed, burn_rate, error_ratio, firing_alerts


class SloTests(unittest.TestCase):
    def test_error_ratio(self):
        self.assertEqual(error_ratio(5, 1000), 0.005)
        self.assertEqual(error_ratio(0, 0), 0.0)

    def test_burn_rate_is_relative_to_the_budget(self):
        self.assertAlmostEqual(burn_rate(0.001, 0.999), 1.0)
        self.assertAlmostEqual(burn_rate(0.0144, 0.999), 14.4)
        self.assertAlmostEqual(burn_rate(0.0005, 0.999), 0.5)

    def test_budget_consumed_matches_the_published_table(self):
        self.assertAlmostEqual(budget_consumed(14.4, 60), 0.02)
        self.assertAlmostEqual(budget_consumed(6, 360), 0.05)
        self.assertAlmostEqual(budget_consumed(1, 4320), 0.10)

    def test_no_alert_when_quiet(self):
        self.assertEqual(firing_alerts(0.999, {60: 0.0, 5: 0.0, 360: 0.0, 30: 0.0, 4320: 0.0}), [])

    def test_fast_burn_pages(self):
        ratios = {60: 0.02, 5: 0.02, 360: 0.0, 30: 0.0, 4320: 0.0}
        self.assertEqual(firing_alerts(0.999, ratios), ["page-1h"])

    def test_long_window_alone_does_not_fire(self):
        ratios = {60: 0.02, 5: 0.0, 360: 0.0, 30: 0.0, 4320: 0.0}
        self.assertEqual(firing_alerts(0.999, ratios), [])

    def test_short_window_alone_does_not_fire(self):
        ratios = {60: 0.0, 5: 0.5, 360: 0.0, 30: 0.0, 4320: 0.0}
        self.assertEqual(firing_alerts(0.999, ratios), [])

    def test_slow_burn_opens_a_ticket(self):
        ratios = {60: 0.0, 5: 0.0, 360: 0.002, 30: 0.0, 4320: 0.002}
        self.assertEqual(firing_alerts(0.999, ratios), ["ticket-3d"])

    def test_threshold_is_inclusive(self):
        ratios = {60: 0.0, 5: 0.0, 360: 0.001, 30: 0.0, 4320: 0.001}
        self.assertEqual(firing_alerts(0.999, ratios), ["ticket-3d"])

    def test_a_total_outage_fires_every_rule(self):
        ratios = {60: 1.0, 5: 1.0, 360: 1.0, 30: 1.0, 4320: 1.0}
        self.assertEqual(firing_alerts(0.999, ratios), ["page-1h", "page-6h", "ticket-3d"])


if __name__ == "__main__":
    unittest.main()
