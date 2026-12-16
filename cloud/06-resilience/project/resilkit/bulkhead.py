import threading
from contextlib import contextmanager


class BulkheadFull(Exception):
    pass


class Bulkhead:
    def __init__(self, max_concurrent):
        self._max = max_concurrent
        self._lock = threading.Lock()
        self._in_flight = 0

    @property
    def in_flight(self):
        with self._lock:
            return self._in_flight

    def acquire(self):
        # TODO(8): return False at the limit; else count one more in flight and return True
        return True

    def release(self):
        # TODO(8): count one less; raise RuntimeError when nothing is in flight
        pass

    @contextmanager
    def guard(self):
        if not self.acquire():
            raise BulkheadFull()
        try:
            yield
        finally:
            self.release()
