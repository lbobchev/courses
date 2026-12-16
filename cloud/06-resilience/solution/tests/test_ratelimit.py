import threading
import unittest

from resilkit import FakeClock, TokenBucket


class TokenBucketTests(unittest.TestCase):
    def test_starts_full_and_then_refuses(self):
        bucket = TokenBucket(rate_per_second=1, capacity=3, clock=FakeClock())
        self.assertEqual([bucket.try_acquire() for _ in range(4)], [True, True, True, False])

    def test_refills_with_time(self):
        clock = FakeClock()
        bucket = TokenBucket(2, 4, clock)
        for _ in range(4):
            bucket.try_acquire()
        self.assertFalse(bucket.try_acquire())
        clock.advance(0.5)
        self.assertTrue(bucket.try_acquire())
        self.assertFalse(bucket.try_acquire())

    def test_never_holds_more_than_capacity(self):
        clock = FakeClock()
        bucket = TokenBucket(10, 3, clock)
        clock.advance(1000)
        self.assertEqual(sum(bucket.try_acquire() for _ in range(10)), 3)

    def test_multi_token_request(self):
        bucket = TokenBucket(1, 5, FakeClock())
        self.assertTrue(bucket.try_acquire(4))
        self.assertFalse(bucket.try_acquire(2))
        self.assertTrue(bucket.try_acquire(1))

    def test_request_larger_than_capacity_is_an_error(self):
        with self.assertRaises(ValueError):
            TokenBucket(1, 2, FakeClock()).try_acquire(3)

    def test_retry_after(self):
        clock = FakeClock()
        bucket = TokenBucket(4, 2, clock)
        self.assertEqual(bucket.retry_after(), 0.0)
        bucket.try_acquire(2)
        self.assertAlmostEqual(bucket.retry_after(), 0.25)
        self.assertAlmostEqual(bucket.retry_after(2), 0.5)
        clock.advance(0.25)
        self.assertEqual(bucket.retry_after(), 0.0)

    def test_failed_acquire_does_not_take_tokens(self):
        bucket = TokenBucket(1, 3, FakeClock())
        bucket.try_acquire(2)
        self.assertFalse(bucket.try_acquire(2))
        self.assertTrue(bucket.try_acquire(1))

    def test_many_threads_never_get_more_than_the_capacity(self):
        bucket = TokenBucket(rate_per_second=1, capacity=100, clock=FakeClock())
        results = []
        lock = threading.Lock()
        start = threading.Barrier(16)

        def worker():
            start.wait()
            local = [bucket.try_acquire() for _ in range(25)]
            with lock:
                results.extend(local)

        threads = [threading.Thread(target=worker) for _ in range(16)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(len(results), 400)
        self.assertEqual(sum(results), 100)


if __name__ == "__main__":
    unittest.main()
