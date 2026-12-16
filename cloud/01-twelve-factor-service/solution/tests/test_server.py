import http.client
import io
import json
import signal
import socket
import threading
import time
import unittest

from app.config import Config
from app.logs import configure_logging
from app.server import InflightTracker, Service, install_signal_handlers


def make_service(grace=5.0, drain=0.0):
    config = Config("test", "127.0.0.1", 0, "INFO", grace, drain)
    logger = configure_logging("INFO", io.StringIO(), name="app.server-test")
    return Service(config, logger)


def get(port, path, timeout=5):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


def wait_until(predicate, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


class InflightTrackerTest(unittest.TestCase):
    def test_idle_when_empty(self):
        self.assertTrue(InflightTracker().wait_idle(0.05))

    def test_not_idle_while_a_request_is_inside(self):
        tracker = InflightTracker()
        tracker.enter()
        self.assertFalse(tracker.wait_idle(0.05))
        tracker.leave()
        self.assertTrue(tracker.wait_idle(0.05))

    def test_wait_wakes_up_when_last_request_leaves(self):
        tracker = InflightTracker()
        tracker.enter()
        threading.Timer(0.1, tracker.leave).start()
        started = time.monotonic()
        self.assertTrue(tracker.wait_idle(3.0))
        self.assertLess(time.monotonic() - started, 2.0)


class EndpointTest(unittest.TestCase):
    def setUp(self):
        self.service = make_service()
        self.service.start()
        self.addCleanup(self.service.shutdown)

    def test_healthz(self):
        self.assertEqual(get(self.service.port, "/healthz"), (200, {"status": "ok"}))

    def test_readyz_when_running(self):
        self.assertEqual(get(self.service.port, "/readyz"), (200, {"status": "ready"}))

    def test_root_returns_service_name(self):
        self.assertEqual(get(self.service.port, "/"), (200, {"service": "test"}))

    def test_unknown_path_is_404(self):
        self.assertEqual(get(self.service.port, "/nope")[0], 404)

    def test_slow_validates_input(self):
        self.assertEqual(get(self.service.port, "/slow?ms=abc")[0], 400)
        self.assertEqual(get(self.service.port, "/slow?ms=999999")[0], 400)

    def test_response_helpers(self):
        self.assertEqual(self.service.health_response(), (200, {"status": "ok"}))
        self.assertEqual(self.service.ready_response(), (200, {"status": "ready"}))


class ShutdownTest(unittest.TestCase):
    def test_not_ready_after_shutdown_starts_but_still_healthy(self):
        service = make_service(drain=0.6)
        service.start()
        port = service.port
        worker = threading.Thread(target=service.shutdown)
        worker.start()
        self.assertTrue(wait_until(lambda: not service.is_ready()))
        self.assertEqual(get(port, "/readyz"), (503, {"status": "shutting_down"}))
        self.assertEqual(get(port, "/healthz")[0], 200)
        worker.join()

    def test_in_flight_request_finishes(self):
        service = make_service(grace=5.0)
        service.start()
        port = service.port
        results = []
        client = threading.Thread(target=lambda: results.append(get(port, "/slow?ms=600")))
        client.start()
        self.assertTrue(wait_until(lambda: service.inflight.count == 1))
        drained = service.shutdown()
        client.join()
        self.assertTrue(drained)
        self.assertEqual(results, [(200, {"slept_ms": 600})])

    def test_new_connections_are_refused_after_shutdown(self):
        service = make_service()
        service.start()
        port = service.port
        service.shutdown()
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", port), timeout=1).close()

    def test_grace_period_limits_the_wait(self):
        service = make_service(grace=0.2)
        service.start()
        port = service.port
        client = threading.Thread(target=lambda: get_quiet(port, "/slow?ms=1500"))
        client.start()
        self.assertTrue(wait_until(lambda: service.inflight.count == 1))
        started = time.monotonic()
        drained = service.shutdown()
        self.assertFalse(drained)
        self.assertLess(time.monotonic() - started, 1.2)
        client.join()

    def test_shutdown_without_start_does_not_hang(self):
        service = make_service()
        self.assertTrue(service.shutdown())


def get_quiet(port, path):
    try:
        get(port, path)
    except OSError:
        pass


class SignalTest(unittest.TestCase):
    def test_sigterm_requests_stop(self):
        service = make_service()
        previous = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
        self.addCleanup(lambda: [signal.signal(s, h) for s, h in previous.items()])
        for received in previous:
            signal.signal(received, signal.SIG_IGN)
        install_signal_handlers(service)
        self.assertFalse(service.stop_requested())
        signal.raise_signal(signal.SIGTERM)
        self.assertTrue(service.stop_requested())
        service.shutdown()

    def test_sigint_requests_stop(self):
        service = make_service()
        previous = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
        self.addCleanup(lambda: [signal.signal(s, h) for s, h in previous.items()])
        for received in previous:
            signal.signal(received, signal.SIG_IGN)
        install_signal_handlers(service)
        signal.raise_signal(signal.SIGINT)
        self.assertTrue(service.stop_requested())
        service.shutdown()


if __name__ == "__main__":
    unittest.main()
