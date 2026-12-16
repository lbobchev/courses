import http.client
import random
import time
from dataclasses import dataclass, replace
from email.utils import parsedate_to_datetime

IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE", "PUT", "DELETE"})
RETRYABLE_STATUS = frozenset({429, 502, 503, 504})


class DeadlineExceeded(Exception):
    pass


class CircuitOpen(Exception):
    pass


class SystemClock:
    def now(self):
        return time.monotonic()

    def wall(self):
        return time.time()

    def sleep(self, seconds):
        time.sleep(seconds)


@dataclass(frozen=True)
class Response:
    status: int
    headers: dict
    body: bytes
    attempts: int = 1


def full_jitter_delay(attempt, base, cap, rand):
    # TODO(1): return rand() * min(cap, base * 2**attempt). attempt starts at 0.
    # Keep the exponent small (at most 62) so a huge attempt number cannot overflow.
    raise NotImplementedError("TODO(1)")


def parse_retry_after(value, now_wall):
    # TODO(2): value is a Retry-After field value or None (RFC 9110 section 10.2.3).
    # Return the wait in seconds as a float, or None when the value is missing or invalid.
    # A date in the past gives 0.0. now_wall is the current Unix time in seconds.
    raise NotImplementedError("TODO(2)")


def should_retry(method, has_idempotency_key):
    # TODO(3): True when the method is idempotent (IDEMPOTENT_METHODS, any letter case)
    # or when the request carries an idempotency key.
    raise NotImplementedError("TODO(3)")


class CircuitBreaker:
    def __init__(self, failure_threshold, reset_timeout, clock):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.clock = clock
        self.state = "closed"
        self.failures = 0
        self.opened_at = 0.0
        self.probing = False

    def allow(self):
        # TODO(4): closed -> True. open -> False until reset_timeout passes, then
        # switch to "half_open" and allow exactly one probe. half_open -> False while a probe runs.
        raise NotImplementedError("TODO(4)")

    def record_success(self):
        # TODO(4): go to "closed", reset the failure count, clear the probe flag.
        raise NotImplementedError("TODO(4)")

    def record_failure(self):
        # TODO(4): a failed probe opens the circuit again with a new timer.
        # In "closed", count the failure and open at failure_threshold.
        raise NotImplementedError("TODO(4)")


class RetryBudget:
    def __init__(self, ratio, min_retries=0):
        self.ratio = ratio
        self.min_retries = min_retries
        self.requests = 0
        self.retries = 0

    def record_request(self):
        self.requests += 1

    def record_retry(self):
        self.retries += 1

    def can_retry(self):
        # TODO(5): one more retry is allowed when
        # retries + 1 <= ratio * requests + min_retries.
        raise NotImplementedError("TODO(5)")


class ResilientClient:
    def __init__(self, host, port, *, total_timeout=10.0, attempt_timeout=2.0,
                 max_attempts=4, base=0.1, cap=2.0, rand=random.random,
                 clock=None, breaker=None, budget=None):
        self.host = host
        self.port = port
        self.total_timeout = total_timeout
        self.attempt_timeout = attempt_timeout
        self.max_attempts = max_attempts
        self.base = base
        self.cap = cap
        self.rand = rand
        self.clock = clock or SystemClock()
        self.breaker = breaker or CircuitBreaker(5, 30.0, self.clock)
        self.budget = budget or RetryBudget(0.1, 3)

    def request(self, method, path, headers=None, body=None, idempotency_key=None):
        # TODO(6): the retry loop. Steps for each attempt:
        #  1. Raise DeadlineExceeded when no time is left. Raise CircuitOpen when the breaker says no.
        #  2. Call self._send with a timeout of min(attempt_timeout, time left).
        #  3. A network error or a status of 500 or more is a breaker failure. Else a breaker success.
        #  4. Return the response when the status is not in RETRYABLE_STATUS.
        #  5. Stop (self._finish) when the method is not retryable, max_attempts is reached,
        #     the budget refuses, or the wait would pass the deadline.
        #  6. Wait max(full_jitter_delay(...), Retry-After) with self.clock.sleep, then try again.
        # Call self.budget.record_request() once, and self.budget.record_retry() before each wait.
        # Set the Idempotency-Key header when idempotency_key is not None.
        raise NotImplementedError("TODO(6)")

    def _finish(self, response, error, attempt):
        if error is not None:
            raise error
        return replace(response, attempts=attempt)

    def _send(self, method, path, headers, body, timeout):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=timeout)
        try:
            conn.request(method, path, body=body, headers=headers)
            raw = conn.getresponse()
            data = raw.read()
            out = {name.lower(): value for name, value in raw.getheaders()}
            return Response(raw.status, out, data), None
        except (OSError, http.client.HTTPException) as exc:
            return None, exc
        finally:
            conn.close()
