from __future__ import annotations

import json
import logging
import signal
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .config import Config

MAX_SLOW_MS = 10_000


class InflightTracker:
    def __init__(self) -> None:
        self._count = 0
        self._condition = threading.Condition()

    @property
    def count(self) -> int:
        with self._condition:
            return self._count

    def enter(self) -> None:
        with self._condition:
            self._count += 1

    def leave(self) -> None:
        with self._condition:
            self._count -= 1
            if self._count == 0:
                self._condition.notify_all()

    def wait_idle(self, timeout: float) -> bool:
        with self._condition:
            return self._condition.wait_for(lambda: self._count == 0, timeout)


class Service:
    def __init__(self, config: Config, logger: logging.Logger) -> None:
        self.config = config
        self.logger = logger
        self.inflight = InflightTracker()
        self._ready = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._httpd = ThreadingHTTPServer((config.host, config.port), self._make_handler())
        self._httpd.daemon_threads = True

    @property
    def port(self) -> int:
        return self._httpd.server_address[1]

    def is_ready(self) -> bool:
        return self._ready.is_set()

    def health_response(self) -> tuple[int, dict]:
        return 200, {"status": "ok"}

    def ready_response(self) -> tuple[int, dict]:
        if self.is_ready():
            return 200, {"status": "ready"}
        return 503, {"status": "shutting_down"}

    def start(self) -> None:
        self._thread = threading.Thread(target=self._httpd.serve_forever, name="http", daemon=True)
        self._thread.start()
        self._ready.set()
        self.logger.info("listening", extra={"host": self.config.host, "port": self.port})

    def request_stop(self) -> None:
        self._stop.set()

    def stop_requested(self) -> bool:
        return self._stop.is_set()

    def run(self) -> bool:
        self.start()
        self._stop.wait()
        return self.shutdown()

    def shutdown(self) -> bool:
        self._ready.clear()
        self.logger.info("shutdown started", extra={"inflight": self.inflight.count})
        if self.config.drain_delay_seconds > 0:
            time.sleep(self.config.drain_delay_seconds)
        if self._thread is not None:
            self._httpd.shutdown()
            self._thread.join()
        drained = self.inflight.wait_idle(self.config.shutdown_grace_seconds)
        self._httpd.server_close()
        self.logger.info("shutdown complete", extra={"drained": drained})
        return drained

    def _make_handler(self):
        service = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                service.inflight.enter()
                started = time.monotonic()
                try:
                    status, body = self._route()
                    self._send(status, body)
                    service.logger.info(
                        "request",
                        extra={
                            "method": "GET",
                            "path": self.path,
                            "status": status,
                            "duration_ms": round((time.monotonic() - started) * 1000, 1),
                        },
                    )
                finally:
                    service.inflight.leave()

            def _route(self) -> tuple[int, dict]:
                url = urlsplit(self.path)
                if url.path == "/healthz":
                    return service.health_response()
                if url.path == "/readyz":
                    return service.ready_response()
                if url.path == "/slow":
                    return self._slow(parse_qs(url.query))
                if url.path == "/":
                    return 200, {"service": service.config.service_name}
                return 404, {"error": "not found"}

            def _slow(self, query: dict) -> tuple[int, dict]:
                try:
                    millis = int(query.get("ms", ["0"])[0])
                except ValueError:
                    return 400, {"error": "ms must be an integer"}
                if not 0 <= millis <= MAX_SLOW_MS:
                    return 400, {"error": f"ms must be between 0 and {MAX_SLOW_MS}"}
                time.sleep(millis / 1000)
                return 200, {"slept_ms": millis}

            def _send(self, status: int, body: dict) -> None:
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, format: str, *args) -> None:
                return None

        return Handler


def install_signal_handlers(service: Service, signals=(signal.SIGTERM, signal.SIGINT)) -> None:
    for signum in signals:
        signal.signal(signum, lambda received, frame: service.request_stop())
