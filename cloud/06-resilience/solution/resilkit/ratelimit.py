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
        now = self._clock.now()
        elapsed = max(0.0, now - self._last)
        self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
        self._last = now

    def try_acquire(self, tokens=1):
        if tokens > self._capacity:
            raise ValueError("request is larger than the bucket")
        with self._lock:
            self._refill()
            if self._tokens >= tokens:
                self._tokens -= tokens
                return True
            return False

    def retry_after(self, tokens=1):
        with self._lock:
            self._refill()
            missing = tokens - self._tokens
            return 0.0 if missing <= 0 else missing / self._rate
