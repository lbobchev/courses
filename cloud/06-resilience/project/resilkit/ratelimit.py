import threading


class TokenBucket:
    def __init__(self, rate_per_second, capacity, clock):
        self._rate = rate_per_second
        self._capacity = capacity
        self._clock = clock
        self._lock = threading.Lock()
        self._tokens = float(capacity)
        self._last = clock.now()

    def _refill(self):
        # TODO(1): add elapsed * rate tokens, never more than capacity; remember the time
        pass

    def try_acquire(self, tokens=1):
        # TODO(1): refill, then take the tokens and return True, or return False and take nothing
        # TODO(1): raise ValueError when tokens is larger than the capacity
        # TODO(1): hold self._lock for the whole check-and-take
        return False

    def retry_after(self, tokens=1):
        # TODO(2): refill; return 0.0 when enough tokens exist, else the seconds until they exist
        return 0.0
