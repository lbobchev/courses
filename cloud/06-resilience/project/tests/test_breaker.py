import unittest

from resilkit import CircuitBreaker, CircuitOpen, Deadline, DeadlineExceeded, FakeClock


def fail():
    raise ConnectionError("down")


class BreakerTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.breaker = CircuitBreaker(failure_threshold=3, reset_timeout=10, clock=self.clock)

    def trip(self):
        for _ in range(3):
            with self.assertRaises(ConnectionError):
                self.breaker.call(fail)

    def test_closed_until_the_threshold(self):
        for _ in range(2):
            with self.assertRaises(ConnectionError):
                self.breaker.call(fail)
        self.assertEqual(self.breaker.state, "closed")

    def test_success_resets_the_count(self):
        for _ in range(2):
            with self.assertRaises(ConnectionError):
                self.breaker.call(fail)
        self.breaker.call(lambda: "ok")
        for _ in range(2):
            with self.assertRaises(ConnectionError):
                self.breaker.call(fail)
        self.assertEqual(self.breaker.state, "closed")

    def test_open_rejects_without_calling(self):
        self.trip()
        calls = []
        with self.assertRaises(CircuitOpen):
            self.breaker.call(lambda: calls.append(1))
        self.assertEqual(calls, [])

    def test_half_open_after_the_timeout_and_closes_on_success(self):
        self.trip()
        self.clock.advance(10)
        self.assertEqual(self.breaker.state, "half-open")
        self.assertEqual(self.breaker.call(lambda: "ok"), "ok")
        self.assertEqual(self.breaker.state, "closed")

    def test_failed_trial_opens_again(self):
        self.trip()
        self.clock.advance(10)
        with self.assertRaises(ConnectionError):
            self.breaker.call(fail)
        self.assertEqual(self.breaker.state, "open")
        self.clock.advance(9)
        self.assertEqual(self.breaker.state, "open")


class DeadlineTests(unittest.TestCase):
    def test_remaining_and_expiry(self):
        clock = FakeClock()
        deadline = Deadline(clock, 2.0)
        clock.advance(0.5)
        self.assertAlmostEqual(deadline.remaining(), 1.5)
        self.assertFalse(deadline.expired())
        clock.advance(5)
        self.assertEqual(deadline.remaining(), 0.0)
        with self.assertRaises(DeadlineExceeded):
            deadline.check()


if __name__ == "__main__":
    unittest.main()
