import socket
import threading
import time
import unittest
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import resilient
from resilient import (CircuitBreaker, CircuitOpen, DeadlineExceeded, ResilientClient,
                       RetryBudget, full_jitter_delay, parse_retry_after, should_retry)


class FakeClock:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def now(self):
        return self.t

    def wall(self):
        return 1_000_000.0 + self.t

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += seconds


class Step:
    def __init__(self, status=200, headers=None, body=b"ok", delay=0.0):
        self.status = status
        self.headers = headers or {}
        self.body = body
        self.delay = delay


class ScriptedServer:
    def __init__(self, script):
        self.script = list(script)
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def handle_any(self):
                length = int(self.headers.get("Content-Length", 0))
                if length:
                    self.rfile.read(length)
                outer.requests.append((self.command, self.path, dict(self.headers)))
                index = min(len(outer.requests), len(outer.script)) - 1
                step = outer.script[index]
                time.sleep(step.delay)
                try:
                    self.send_response(step.status)
                    for name, value in step.headers.items():
                        self.send_header(name, value)
                    self.send_header("Content-Length", str(len(step.body)))
                    self.end_headers()
                    self.wfile.write(step.body)
                except OSError:
                    pass

            do_GET = do_POST = do_PUT = handle_any

            def log_message(self, *args):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class JitterTests(unittest.TestCase):
    def test_zero_random_gives_zero(self):
        self.assertEqual(full_jitter_delay(3, 0.1, 10, lambda: 0.0), 0.0)

    def test_ceiling_doubles_each_attempt(self):
        got = [full_jitter_delay(n, 0.1, 100, lambda: 1.0) for n in range(4)]
        self.assertEqual(got, [0.1, 0.2, 0.4, 0.8])

    def test_cap_limits_the_ceiling(self):
        self.assertEqual(full_jitter_delay(10, 0.1, 2.0, lambda: 1.0), 2.0)

    def test_random_scales_the_delay(self):
        self.assertAlmostEqual(full_jitter_delay(2, 0.1, 100, lambda: 0.5), 0.2)

    def test_huge_attempt_does_not_overflow(self):
        self.assertEqual(full_jitter_delay(5000, 0.1, 30.0, lambda: 1.0), 30.0)


class RetryAfterTests(unittest.TestCase):
    def test_seconds(self):
        self.assertEqual(parse_retry_after("120", 0.0), 120.0)

    def test_http_date(self):
        value = formatdate(1000.0 + 30, usegmt=True)
        self.assertEqual(parse_retry_after(value, 1000.0), 30.0)

    def test_date_in_the_past_is_zero(self):
        value = formatdate(900.0, usegmt=True)
        self.assertEqual(parse_retry_after(value, 1000.0), 0.0)

    def test_garbage_is_none(self):
        self.assertIsNone(parse_retry_after("soon", 0.0))

    def test_negative_is_none(self):
        self.assertIsNone(parse_retry_after("-5", 0.0))

    def test_missing_is_none(self):
        self.assertIsNone(parse_retry_after(None, 0.0))


class ShouldRetryTests(unittest.TestCase):
    def test_safe_and_idempotent_methods(self):
        for method in ("GET", "HEAD", "OPTIONS", "PUT", "DELETE", "get"):
            self.assertTrue(should_retry(method, False), method)

    def test_post_and_patch_need_a_key(self):
        for method in ("POST", "PATCH"):
            self.assertFalse(should_retry(method, False), method)
            self.assertTrue(should_retry(method, True), method)


class BreakerTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.breaker = CircuitBreaker(3, 30.0, self.clock)

    def trip(self):
        for _ in range(3):
            self.breaker.record_failure()

    def test_starts_closed(self):
        self.assertEqual(self.breaker.state, "closed")
        self.assertTrue(self.breaker.allow())

    def test_opens_at_threshold(self):
        self.trip()
        self.assertEqual(self.breaker.state, "open")
        self.assertFalse(self.breaker.allow())

    def test_success_resets_the_count(self):
        self.breaker.record_failure()
        self.breaker.record_failure()
        self.breaker.record_success()
        self.breaker.record_failure()
        self.assertEqual(self.breaker.state, "closed")

    def test_half_open_after_timeout_allows_one_probe(self):
        self.trip()
        self.clock.t = 30.0
        self.assertTrue(self.breaker.allow())
        self.assertEqual(self.breaker.state, "half_open")
        self.assertFalse(self.breaker.allow())

    def test_probe_success_closes(self):
        self.trip()
        self.clock.t = 31.0
        self.breaker.allow()
        self.breaker.record_success()
        self.assertEqual(self.breaker.state, "closed")
        self.assertTrue(self.breaker.allow())

    def test_probe_failure_reopens_with_new_timer(self):
        self.trip()
        self.clock.t = 31.0
        self.breaker.allow()
        self.breaker.record_failure()
        self.assertEqual(self.breaker.state, "open")
        self.clock.t = 50.0
        self.assertFalse(self.breaker.allow())
        self.clock.t = 61.0
        self.assertTrue(self.breaker.allow())


class BudgetTests(unittest.TestCase):
    def test_ratio_limits_retries(self):
        budget = RetryBudget(0.1)
        for _ in range(10):
            budget.record_request()
        self.assertTrue(budget.can_retry())
        budget.record_retry()
        self.assertFalse(budget.can_retry())
        for _ in range(10):
            budget.record_request()
        self.assertTrue(budget.can_retry())

    def test_min_retries_allow_a_start(self):
        budget = RetryBudget(0.0, min_retries=2)
        budget.record_request()
        self.assertTrue(budget.can_retry())
        budget.record_retry()
        budget.record_retry()
        self.assertFalse(budget.can_retry())


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.servers = []

    def tearDown(self):
        for server in self.servers:
            server.close()

    def serve(self, *steps):
        server = ScriptedServer(steps)
        self.servers.append(server)
        return server

    def client(self, server, **kwargs):
        options = dict(total_timeout=10.0, attempt_timeout=2.0, max_attempts=4,
                       base=0.1, cap=2.0, rand=lambda: 1.0, clock=self.clock)
        options.update(kwargs)
        return ResilientClient("127.0.0.1", server.port, **options)

    def test_success_on_first_try(self):
        server = self.serve(Step(200, body=b"hello"))
        response = self.client(server).request("GET", "/")
        self.assertEqual((response.status, response.body, response.attempts), (200, b"hello", 1))
        self.assertEqual(self.clock.sleeps, [])

    def test_retries_503_then_succeeds(self):
        server = self.serve(Step(503), Step(503), Step(200))
        response = self.client(server).request("GET", "/")
        self.assertEqual((response.status, response.attempts), (200, 3))
        self.assertEqual(self.clock.sleeps, [0.1, 0.2])

    def test_does_not_retry_404(self):
        server = self.serve(Step(404), Step(200))
        response = self.client(server).request("GET", "/")
        self.assertEqual((response.status, len(server.requests)), (404, 1))

    def test_retry_after_seconds_is_the_minimum_wait(self):
        server = self.serve(Step(429, {"Retry-After": "3"}), Step(200))
        response = self.client(server).request("GET", "/")
        self.assertEqual(response.status, 200)
        self.assertEqual(self.clock.sleeps, [3.0])

    def test_retry_after_beyond_deadline_gives_up_without_sleep(self):
        server = self.serve(Step(503, {"Retry-After": "30"}), Step(200))
        response = self.client(server, total_timeout=5.0).request("GET", "/")
        self.assertEqual((response.status, response.attempts), (503, 1))
        self.assertEqual(self.clock.sleeps, [])
        self.assertEqual(len(server.requests), 1)

    def test_post_without_key_is_not_retried(self):
        server = self.serve(Step(503), Step(200))
        response = self.client(server).request("POST", "/pay", body=b"x")
        self.assertEqual((response.status, len(server.requests)), (503, 1))

    def test_post_with_key_is_retried_with_the_same_key(self):
        server = self.serve(Step(503), Step(200))
        response = self.client(server).request("POST", "/pay", body=b"x", idempotency_key="k-1")
        self.assertEqual((response.status, response.attempts), (200, 2))
        keys = [headers.get("Idempotency-Key") for _, _, headers in server.requests]
        self.assertEqual(keys, ["k-1", "k-1"])

    def test_max_attempts_returns_last_response(self):
        server = self.serve(Step(503))
        response = self.client(server, max_attempts=3).request("GET", "/")
        self.assertEqual((response.status, response.attempts), (503, 3))
        self.assertEqual(len(server.requests), 3)

    def test_deadline_stops_the_backoff(self):
        server = self.serve(Step(503))
        response = self.client(server, total_timeout=1.0, max_attempts=100).request("GET", "/")
        self.assertEqual((response.status, response.attempts), (503, 4))
        self.assertEqual(self.clock.sleeps, [0.1, 0.2, 0.4])

    def test_zero_deadline_raises(self):
        server = self.serve(Step(200))
        with self.assertRaises(DeadlineExceeded):
            self.client(server, total_timeout=0.0).request("GET", "/")
        self.assertEqual(server.requests, [])

    def test_connection_refused_is_retried_then_raised(self):
        client = ResilientClient("127.0.0.1", free_port(), max_attempts=3, base=0.1,
                                 rand=lambda: 1.0, clock=self.clock)
        with self.assertRaises(ConnectionRefusedError):
            client.request("GET", "/")
        self.assertEqual(self.clock.sleeps, [0.1, 0.2])

    def test_read_timeout_is_retried(self):
        server = self.serve(Step(200, delay=0.4), Step(200, body=b"fast"))
        response = self.client(server, attempt_timeout=0.1).request("GET", "/")
        self.assertEqual((response.status, response.body, response.attempts), (200, b"fast", 2))

    def test_breaker_opens_and_blocks_requests(self):
        server = self.serve(Step(503))
        breaker = CircuitBreaker(2, 30.0, self.clock)
        client = self.client(server, breaker=breaker, max_attempts=5)
        with self.assertRaises(CircuitOpen):
            client.request("GET", "/")
        self.assertEqual(len(server.requests), 2)
        with self.assertRaises(CircuitOpen):
            client.request("GET", "/")
        self.assertEqual(len(server.requests), 2)

    def test_budget_stops_retries(self):
        server = self.serve(Step(503))
        budget = RetryBudget(0.0, min_retries=1)
        response = self.client(server, budget=budget, max_attempts=5).request("GET", "/")
        self.assertEqual((response.status, response.attempts), (503, 2))

    def test_zero_budget_means_no_retry(self):
        server = self.serve(Step(503))
        budget = RetryBudget(0.0, min_retries=0)
        response = self.client(server, budget=budget).request("GET", "/")
        self.assertEqual(response.attempts, 1)


if __name__ == "__main__":
    unittest.main()
