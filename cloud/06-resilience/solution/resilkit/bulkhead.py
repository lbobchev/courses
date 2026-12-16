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
        with self._lock:
            if self._in_flight >= self._max:
                return False
            self._in_flight += 1
            return True

    def release(self):
        with self._lock:
            if self._in_flight == 0:
                raise RuntimeError("release without acquire")
            self._in_flight -= 1

    @contextmanager
    def guard(self):
        if not self.acquire():
            raise BulkheadFull()
        try:
            yield
        finally:
            self.release()
