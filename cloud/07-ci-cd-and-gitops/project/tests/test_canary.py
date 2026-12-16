import math
import unittest

from pipekit import Samples, Thresholds, decide, error_rate, percentile


def samples(requests=1000, errors=2, latency=100.0, count=200):
    return Samples(requests, errors, tuple(latency + (i % 10) for i in range(count)))


class PercentileTests(unittest.TestCase):
    def test_nearest_rank(self):
        values = list(range(1, 101))
        self.assertEqual(percentile(values, 50), 50)
        self.assertEqual(percentile(values, 95), 95)
        self.assertEqual(percentile(values, 99), 99)
        self.assertEqual(percentile(values, 100), 100)

    def test_unsorted_input_and_small_samples(self):
        self.assertEqual(percentile([9, 1, 5], 50), 5)
        self.assertEqual(percentile([7], 95), 7)
        self.assertEqual(percentile([1, 2, 3, 4], 25), 1)

    def test_zero_percent_is_the_minimum(self):
        self.assertEqual(percentile([4, 2, 8], 0), 2)

    def test_empty_input_is_an_error(self):
        with self.assertRaises(ValueError):
            percentile([], 95)

    def test_input_is_not_changed(self):
        values = [3, 1, 2]
        percentile(values, 50)
        self.assertEqual(values, [3, 1, 2])


class ErrorRateTests(unittest.TestCase):
    def test_rate(self):
        self.assertEqual(error_rate(Samples(200, 5, ())), 0.025)

    def test_no_requests_is_zero(self):
        self.assertEqual(error_rate(Samples(0, 0, ())), 0.0)


class DecideTests(unittest.TestCase):
    def test_healthy_canary_is_promoted(self):
        decision = decide(samples(), samples(errors=3, latency=105))
        self.assertEqual(decision.action, "promote")

    def test_small_canary_waits(self):
        decision = decide(samples(), samples(requests=50, errors=0))
        self.assertEqual(decision.action, "hold")
        self.assertIn("canary", decision.reasons[0])

    def test_small_baseline_waits(self):
        decision = decide(samples(requests=10), samples())
        self.assertEqual(decision.action, "hold")
        self.assertIn("baseline", decision.reasons[0])

    def test_missing_latency_samples_wait(self):
        decision = decide(samples(), Samples(1000, 0, ()))
        self.assertEqual(decision.action, "hold")

    def test_small_error_increase_holds(self):
        decision = decide(samples(errors=2), samples(errors=10))
        self.assertEqual(decision.action, "hold")
        self.assertIn("error rate", decision.reasons[0])

    def test_large_error_increase_rolls_back(self):
        decision = decide(samples(errors=2), samples(errors=40))
        self.assertEqual(decision.action, "rollback")

    def test_error_increase_at_the_limit_is_still_fine(self):
        decision = decide(samples(errors=0), samples(errors=5))
        self.assertEqual(decision.action, "promote")

    def test_slower_canary_holds_then_rolls_back(self):
        self.assertEqual(decide(samples(), samples(latency=130)).action, "hold")
        self.assertEqual(decide(samples(), samples(latency=200)).action, "rollback")

    def test_rollback_wins_over_hold_and_lists_both_reasons(self):
        decision = decide(samples(errors=2), samples(errors=40, latency=130))
        self.assertEqual(decision.action, "rollback")
        self.assertEqual(len(decision.reasons), 2)

    def test_a_faster_canary_with_fewer_errors_is_promoted(self):
        self.assertEqual(decide(samples(errors=20), samples(errors=0, latency=50)).action, "promote")

    def test_zero_baseline_latency(self):
        zero = Samples(1000, 0, (0.0,) * 200)
        self.assertEqual(decide(zero, zero).action, "promote")
        self.assertEqual(decide(zero, samples()).action, "rollback")

    def test_thresholds_can_be_changed(self):
        strict = Thresholds(max_error_increase=0.0001, rollback_error_increase=0.001)
        self.assertEqual(decide(samples(errors=2), samples(errors=5), strict).action, "rollback")


if __name__ == "__main__":
    unittest.main()
