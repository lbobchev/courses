import threading
import unittest

from resilkit import FakeClock, IdempotencyStore, handle_post


class Action:
    def __init__(self):
        self.calls = 0
        self.lock = threading.Lock()

    def __call__(self, body):
        with self.lock:
            self.calls += 1
            number = self.calls
        return 201, {"order": number, "body": body}


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = IdempotencyStore(self.clock, ttl=60)

    def test_new_then_in_progress_then_replay(self):
        self.assertEqual(self.store.begin("k", "f").kind, "new")
        self.assertEqual(self.store.begin("k", "f").kind, "in_progress")
        self.store.complete("k", (201, {"id": 1}))
        outcome = self.store.begin("k", "f")
        self.assertEqual((outcome.kind, outcome.response), ("replay", (201, {"id": 1})))

    def test_other_fingerprint_is_a_mismatch(self):
        self.store.begin("k", "f1")
        self.assertEqual(self.store.begin("k", "f2").kind, "mismatch")
        self.store.complete("k", (201, {}))
        self.assertEqual(self.store.begin("k", "f2").kind, "mismatch")

    def test_abandon_frees_the_key(self):
        self.store.begin("k", "f")
        self.store.abandon("k")
        self.assertEqual(self.store.begin("k", "f").kind, "new")

    def test_completed_entries_expire(self):
        self.store.begin("k", "f")
        self.store.complete("k", (201, {}))
        self.clock.advance(59)
        self.assertEqual(self.store.begin("k", "f").kind, "replay")
        self.clock.advance(2)
        self.assertEqual(self.store.begin("k", "f").kind, "new")

    def test_keys_are_independent(self):
        self.assertEqual(self.store.begin("a", "f").kind, "new")
        self.assertEqual(self.store.begin("b", "f").kind, "new")


class HandlePostTests(unittest.TestCase):
    def setUp(self):
        self.store = IdempotencyStore(FakeClock())
        self.action = Action()

    def test_missing_key_is_400(self):
        for key in (None, ""):
            status, _ = handle_post(self.store, key, "{}", self.action)
            self.assertEqual(status, 400)
        self.assertEqual(self.action.calls, 0)

    def test_retry_gets_the_first_response_and_runs_once(self):
        first = handle_post(self.store, "k1", '{"item": 1}', self.action)
        second = handle_post(self.store, "k1", '{"item": 1}', self.action)
        self.assertEqual(first, (201, {"order": 1, "body": '{"item": 1}'}))
        self.assertEqual(second, first)
        self.assertEqual(self.action.calls, 1)

    def test_same_key_with_other_body_is_422(self):
        handle_post(self.store, "k1", '{"item": 1}', self.action)
        status, _ = handle_post(self.store, "k1", '{"item": 2}', self.action)
        self.assertEqual(status, 422)
        self.assertEqual(self.action.calls, 1)

    def test_failed_action_frees_the_key(self):
        def broken(body):
            raise RuntimeError("db down")

        with self.assertRaises(RuntimeError):
            handle_post(self.store, "k1", "{}", broken)
        status, _ = handle_post(self.store, "k1", "{}", self.action)
        self.assertEqual(status, 201)

    def test_request_during_the_first_one_gets_409(self):
        entered = threading.Event()
        release = threading.Event()
        results = []

        def slow(body):
            entered.set()
            release.wait(5)
            return 201, {"ok": True}

        worker = threading.Thread(target=lambda: results.append(handle_post(self.store, "k1", "{}", slow)))
        worker.start()
        self.assertTrue(entered.wait(5))
        status, _ = handle_post(self.store, "k1", "{}", self.action)
        self.assertEqual(status, 409)
        release.set()
        worker.join(5)
        self.assertEqual(results, [(201, {"ok": True})])
        self.assertEqual(handle_post(self.store, "k1", "{}", self.action), (201, {"ok": True}))
        self.assertEqual(self.action.calls, 0)

    def test_many_threads_with_one_key_run_the_action_once(self):
        start = threading.Barrier(30)
        results = []
        lock = threading.Lock()

        def worker():
            start.wait()
            result = handle_post(self.store, "same", "{}", self.action)
            with lock:
                results.append(result[0])

        threads = [threading.Thread(target=worker) for _ in range(30)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(self.action.calls, 1)
        self.assertEqual(len(results), 30)
        self.assertEqual(set(results) - {201, 409}, set())
        self.assertIn(201, results)


if __name__ == "__main__":
    unittest.main()
