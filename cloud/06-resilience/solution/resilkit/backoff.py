import threading


def backoff_delays(attempts, base, cap, rng):
    return [rng.uniform(0, min(cap, base * 2**index)) for index in range(attempts)]


class RetryBudget:
    def __init__(self, ratio=0.1, max_tokens=10.0):
        self._ratio = ratio
        self._max = float(max_tokens)
        self._tokens = float(max_tokens)
        self._lock = threading.Lock()

    def record_request(self):
        with self._lock:
            self._tokens = min(self._max, self._tokens + self._ratio)

    def try_retry(self):
        with self._lock:
            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return True
            return False


def retry(operation, *, is_retryable, delays, sleep, deadline=None, budget=None):
    if budget is not None:
        budget.record_request()
    attempt = 0
    while True:
        try:
            return operation()
        except Exception as error:
            if not is_retryable(error) or attempt >= len(delays):
                raise
            delay = delays[attempt]
            if deadline is not None and delay >= deadline.remaining():
                raise
            if budget is not None and not budget.try_retry():
                raise
            sleep(delay)
            attempt += 1
