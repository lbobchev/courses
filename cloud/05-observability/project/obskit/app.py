import json
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .context import current_context
from .propagation import extract, inject
from .traceparent import child_context, new_root

ROUTES = {"/hello": 200, "/boom": 500}


def make_server(registry, logger, ids, clock=time.perf_counter):
    requests_total = registry.counter(
        "http_server_requests_total", "Requests handled.", ("method", "route", "status_code")
    )
    duration = registry.histogram(
        "http_server_request_duration_seconds", "Request duration.", ("method", "route")
    )

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            # TODO(8): extract the parent from the request headers; make a child span, or a new root span when there is none
            span = new_root(ids)
            token = current_context.set(span)
            started = clock()
            try:
                if self.path == "/metrics":
                    self._send(200, registry.render().encode(), registry.CONTENT_TYPE)
                    return
                route = self.path if self.path in ROUTES else "unmatched"
                status = ROUTES.get(self.path, 404)
                body = json.dumps({"trace_id": span.trace_id, "span_id": span.span_id}).encode()
                self._send(status, body, "application/json")
                # TODO(8): log "request handled" with http_method, http_route, http_status_code
                # TODO(8): count the request in requests_total and observe the duration (seconds) in duration
            finally:
                current_context.reset(token)

        def _send(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def traced_get(url, logger, ids, timeout=5):
    parent = current_context.get()
    span = child_context(parent, ids) if parent else new_root(ids)
    token = current_context.set(span)
    try:
        # TODO(9): send the span as the traceparent header (and tracestate when set)
        request = urllib.request.Request(url)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                status, body = response.status, response.read()
        except urllib.error.HTTPError as error:
            status, body = error.code, error.read()
        logger.info("request sent", http_method="GET", url_full=url, http_status_code=status)
        return status, body
    finally:
        current_context.reset(token)
