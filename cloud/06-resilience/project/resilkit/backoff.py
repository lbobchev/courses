import threading


def backoff_delays(attempts, base, cap, rng):
    # TODO(3): full jitter: delay i is rng.uniform(0, min(cap, base * 2**i)), for i in 0..attempts-1
    return []


class RetryBudget:
    def __init__(self, ratio=0.1, max_tokens=10.0):
        self._ratio = ratio
        self._max = float(max_tokens)
        self._tokens = float(max_tokens)
        self._lock = threading.Lock()

    def record_request(self):
        # TODO(4): add ratio tokens, never more than the maximum (use the lock)
        pass

    def try_retry(self):
        # TODO(4): take one token and return True when at least one token exists, else return False
        return False


def retry(operation, *, is_retryable, delays, sleep, deadline=None, budget=None):
    # TODO(5): call budget.record_request() once
    # TODO(5): call operation; on an error that is retryable and while delays remain, sleep and try again
    # TODO(5): re-raise when: not retryable, no delays left, the next delay is not shorter than deadline.remaining(), or the budget refuses
    return operation()
