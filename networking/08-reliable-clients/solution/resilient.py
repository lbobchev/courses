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
    ceiling = min(cap, base * (2 ** min(attempt, 62)))
    return rand() * ceiling


def parse_retry_after(value, now_wall):
    if value is None:
        return None
    value = value.strip()
    if value.isascii() and value.isdigit():
        return float(int(value))
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, when.timestamp() - now_wall)


def should_retry(method, has_idempotency_key):
    return method.upper() in IDEMPOTENT_METHODS or has_idempotency_key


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
        if self.state == "closed":
            return True
        if self.state == "open":
            if self.clock.now() - self.opened_at < self.reset_timeout:
                return False
            self.state = "half_open"
            self.probing = True
            return True
        if self.probing:
            return False
        self.probing = True
        return True

    def record_success(self):
        self.state = "closed"
        self.failures = 0
        self.probing = False

    def record_failure(self):
        if self.state == "half_open":
            self._open()
            return
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self._open()

    def _open(self):
        self.state = "open"
        self.opened_at = self.clock.now()
        self.probing = False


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
        return self.retries + 1 <= self.ratio * self.requests + self.min_retries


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
        deadline = self.clock.now() + self.total_timeout
        headers = dict(headers or {})
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        retry_allowed = should_retry(method, idempotency_key is not None)
        self.budget.record_request()
        attempt = 0
        while True:
            remaining = deadline - self.clock.now()
            if remaining <= 0:
                raise DeadlineExceeded()
            if not self.breaker.allow():
                raise CircuitOpen()
            attempt += 1
            response, error = self._send(
                method, path, headers, body, min(self.attempt_timeout, remaining))
            if error is None and response.status < 500:
                self.breaker.record_success()
            else:
                self.breaker.record_failure()
            retry_after = None
            if error is None:
                if response.status not in RETRYABLE_STATUS:
                    return replace(response, attempts=attempt)
                retry_after = parse_retry_after(
                    response.headers.get("retry-after"), self.clock.wall())
            if (not retry_allowed or attempt >= self.max_attempts
                    or not self.budget.can_retry()):
                return self._finish(response, error, attempt)
            delay = full_jitter_delay(attempt - 1, self.base, self.cap, self.rand)
            if retry_after is not None:
                delay = max(delay, retry_after)
            if delay >= deadline - self.clock.now():
                return self._finish(response, error, attempt)
            self.budget.record_retry()
            self.clock.sleep(delay)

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
