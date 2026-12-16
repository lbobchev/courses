import threading


class CircuitOpen(Exception):
    pass


class CircuitBreaker:
    def __init__(self, failure_threshold, reset_timeout, clock):
        self._threshold = failure_threshold
        self._reset_timeout = reset_timeout
        self._clock = clock
        self._lock = threading.Lock()
        self._failures = 0
        self._opened_at = None
        self._trial_running = False

    @property
    def state(self):
        with self._lock:
            return self._state()

    def _state(self):
        if self._opened_at is None:
            return "closed"
        if self._clock.now() - self._opened_at >= self._reset_timeout:
            return "half-open"
        return "open"

    def call(self, operation):
        with self._lock:
            state = self._state()
            if state == "open" or (state == "half-open" and self._trial_running):
                raise CircuitOpen()
            if state == "half-open":
                self._trial_running = True
        try:
            result = operation()
        except Exception:
            with self._lock:
                self._trial_running = False
                self._failures += 1
                if state == "half-open" or self._failures >= self._threshold:
                    self._opened_at = self._clock.now()
            raise
        with self._lock:
            self._trial_running = False
            self._failures = 0
            self._opened_at = None
        return result
