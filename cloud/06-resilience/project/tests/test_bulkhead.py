import threading
import time
import unittest

from resilkit import Bulkhead, BulkheadFull, LoadShedder


class BulkheadTests(unittest.TestCase):
    def test_acquire_up_to_the_limit(self):
        bulkhead = Bulkhead(2)
        self.assertEqual([bulkhead.acquire() for _ in range(3)], [True, True, False])
        self.assertEqual(bulkhead.in_flight, 2)
        bulkhead.release()
        self.assertTrue(bulkhead.acquire())

    def test_release_without_acquire_is_an_error(self):
        with self.assertRaises(RuntimeError):
            Bulkhead(1).release()

    def test_guard_releases_after_an_error(self):
        bulkhead = Bulkhead(1)
        with self.assertRaises(KeyError):
            with bulkhead.guard():
                raise KeyError("x")
        self.assertEqual(bulkhead.in_flight, 0)

    def test_guard_raises_when_full(self):
        bulkhead = Bulkhead(1)
        with bulkhead.guard():
            with self.assertRaises(BulkheadFull):
                with bulkhead.guard():
                    pass

    def test_full_bulkhead_rejects_extra_threads_at_once(self):
        bulkhead = Bulkhead(5)
        gate = threading.Event()
        inside = threading.Semaphore(0)
        rejected = []
        lock = threading.Lock()

        def holder():
            with bulkhead.guard():
                inside.release()
                gate.wait(5)

        def extra():
            try:
                with bulkhead.guard():
                    pass
            except BulkheadFull:
                with lock:
                    rejected.append(1)

        holders = [threading.Thread(target=holder) for _ in range(5)]
        for thread in holders:
            thread.start()
        for _ in range(5):
            self.assertTrue(inside.acquire(timeout=5))
        extras = [threading.Thread(target=extra) for _ in range(10)]
        for thread in extras:
            thread.start()
        for thread in extras:
            thread.join(5)
        self.assertEqual(len(rejected), 10)
        gate.set()
        for thread in holders:
            thread.join(5)
        self.assertEqual(bulkhead.in_flight, 0)

    def test_concurrency_never_passes_the_limit(self):
        bulkhead = Bulkhead(4)
        state = {"now": 0, "max": 0}
        lock = threading.Lock()

        def worker():
            for _ in range(20):
                try:
                    with bulkhead.guard():
                        with lock:
                            state["now"] += 1
                            state["max"] = max(state["max"], state["now"])
                        time.sleep(0.0005)
                        with lock:
                            state["now"] -= 1
                except BulkheadFull:
                    time.sleep(0.0005)

        threads = [threading.Thread(target=worker) for _ in range(24)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertLessEqual(state["max"], 4)
        self.assertGreaterEqual(state["max"], 1)
        self.assertEqual(bulkhead.in_flight, 0)


class LoadShedderTests(unittest.TestCase):
    def test_low_priority_is_shed_first(self):
        shedder = LoadShedder(10)
        self.assertEqual(sum(shedder.try_enter("low") for _ in range(20)), 5)
        self.assertTrue(shedder.try_enter("normal"))
        self.assertTrue(shedder.try_enter("normal"))
        self.assertTrue(shedder.try_enter("normal"))
        self.assertFalse(shedder.try_enter("normal"))
        self.assertEqual(shedder.in_flight, 8)

    def test_critical_uses_the_whole_limit(self):
        shedder = LoadShedder(10)
        self.assertEqual(sum(shedder.try_enter("critical") for _ in range(20)), 10)
        self.assertEqual(shedder.in_flight, 10)

    def test_counts_what_it_sheds(self):
        shedder = LoadShedder(2)
        for _ in range(3):
            shedder.try_enter("low")
        self.assertEqual(shedder.shed["low"], 2)
        self.assertEqual(shedder.shed["normal"], 0)

    def test_exit_makes_room(self):
        shedder = LoadShedder(2, {"normal": 1.0})
        self.assertTrue(shedder.try_enter("normal"))
        self.assertTrue(shedder.try_enter("normal"))
        self.assertFalse(shedder.try_enter("normal"))
        shedder.exit()
        self.assertTrue(shedder.try_enter("normal"))

    def test_unknown_priority_and_unbalanced_exit(self):
        shedder = LoadShedder(2)
        with self.assertRaises(ValueError):
            shedder.try_enter("vip")
        with self.assertRaises(RuntimeError):
            shedder.exit()

    def test_many_threads_admit_exactly_the_threshold(self):
        shedder = LoadShedder(100)
        start = threading.Barrier(40)
        admitted = []
        lock = threading.Lock()

        def worker():
            start.wait()
            count = sum(shedder.try_enter("normal") for _ in range(10))
            with lock:
                admitted.append(count)

        threads = [threading.Thread(target=worker) for _ in range(40)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sum(admitted), 80)
        self.assertEqual(shedder.shed["normal"], 320)


if __name__ == "__main__":
    unittest.main()
