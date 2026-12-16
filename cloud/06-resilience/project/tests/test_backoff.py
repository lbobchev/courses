import random
import unittest

from resilkit import Deadline, FakeClock, RetryBudget, backoff_delays, retry


class MaxRng:
    def uniform(self, low, high):
        return high


class Flaky:
    def __init__(self, failures, error=ConnectionError):
        self.failures = failures
        self.error = error
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.error("boom")
        return "ok"


def transient(error):
    return isinstance(error, ConnectionError)


class BackoffTests(unittest.TestCase):
    def test_upper_bound_doubles_and_stops_at_the_cap(self):
        self.assertEqual(backoff_delays(6, 0.1, 1.0, MaxRng()), [0.1, 0.2, 0.4, 0.8, 1.0, 1.0])

    def test_full_jitter_stays_in_range(self):
        delays = backoff_delays(50, 0.05, 2.0, random.Random(3))
        self.assertEqual(len(delays), 50)
        for index, delay in enumerate(delays):
            self.assertGreaterEqual(delay, 0.0)
            self.assertLessEqual(delay, min(2.0, 0.05 * 2**index))

    def test_jitter_spreads_the_clients(self):
        first = backoff_delays(5, 1, 30, random.Random(1))
        second = backoff_delays(5, 1, 30, random.Random(2))
        self.assertNotEqual(first, second)

    def test_zero_attempts(self):
        self.assertEqual(backoff_delays(0, 1, 1, MaxRng()), [])


class RetryTests(unittest.TestCase):
    def run_retry(self, operation, delays=(0.1, 0.2, 0.4), **kwargs):
        slept = []
        try:
            result = retry(operation, is_retryable=transient, delays=list(delays), sleep=slept.append, **kwargs)
        except Exception as error:
            return error, slept
        return result, slept

    def test_success_needs_no_sleep(self):
        result, slept = self.run_retry(Flaky(0))
        self.assertEqual((result, slept), ("ok", []))

    def test_retries_with_the_given_delays(self):
        operation = Flaky(2)
        result, slept = self.run_retry(operation)
        self.assertEqual((result, slept, operation.calls), ("ok", [0.1, 0.2], 3))

    def test_gives_up_after_the_last_delay(self):
        operation = Flaky(10)
        result, slept = self.run_retry(operation)
        self.assertIsInstance(result, ConnectionError)
        self.assertEqual((slept, operation.calls), ([0.1, 0.2, 0.4], 4))

    def test_permanent_errors_are_not_retried(self):
        operation = Flaky(1, error=ValueError)
        result, slept = self.run_retry(operation)
        self.assertIsInstance(result, ValueError)
        self.assertEqual((slept, operation.calls), ([], 1))

    def test_stops_when_the_next_delay_does_not_fit_in_the_deadline(self):
        clock = FakeClock()
        deadline = Deadline(clock, 0.25)
        slept = []

        def sleep(seconds):
            slept.append(seconds)
            clock.advance(seconds)

        operation = Flaky(10)
        with self.assertRaises(ConnectionError):
            retry(operation, is_retryable=transient, delays=[0.1, 0.2, 0.4], sleep=sleep, deadline=deadline)
        self.assertEqual((slept, operation.calls), ([0.1], 2))

    def test_deadline_that_is_already_over_allows_no_retry(self):
        clock = FakeClock()
        deadline = Deadline(clock, 1.0)
        clock.advance(2.0)
        operation = Flaky(1)
        result, slept = self.run_retry(operation, deadline=deadline)
        self.assertIsInstance(result, ConnectionError)
        self.assertEqual(operation.calls, 1)

    def test_budget_stops_a_retry_storm(self):
        budget = RetryBudget(ratio=0.1, max_tokens=2)
        total_calls = 0
        for _ in range(20):
            operation = Flaky(100)
            self.run_retry(operation, budget=budget)
            total_calls += operation.calls
        self.assertLessEqual(total_calls, 20 + 2 + 20 * 0.1 + 1)

    def test_budget_refills_from_traffic(self):
        budget = RetryBudget(ratio=0.5, max_tokens=1)
        self.assertTrue(budget.try_retry())
        self.assertFalse(budget.try_retry())
        budget.record_request()
        budget.record_request()
        self.assertTrue(budget.try_retry())

    def test_budget_never_exceeds_its_maximum(self):
        budget = RetryBudget(ratio=1.0, max_tokens=2)
        for _ in range(100):
            budget.record_request()
        self.assertEqual([budget.try_retry() for _ in range(3)], [True, True, False])


if __name__ == "__main__":
    unittest.main()
