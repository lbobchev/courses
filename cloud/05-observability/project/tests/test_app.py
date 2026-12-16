import io
import json
import random
import threading
import unittest
import urllib.request

from obskit import IdGenerator, JsonLogger, Registry, current_context, make_server, new_root, traced_get


class Ticker:
    def __init__(self, step):
        self.step = step
        self.now = 0.0

    def __call__(self):
        self.now += self.step
        return self.now


def records(stream):
    return [json.loads(line) for line in stream.getvalue().splitlines()]


class AppTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()
        self.server_log = io.StringIO()
        self.client_log = io.StringIO()
        self.ids = IdGenerator(random.Random(42))
        self.server = make_server(
            self.registry, JsonLogger(self.server_log, "server"), self.ids, clock=Ticker(0.25)
        )
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.base = f"http://{host}:{port}"
        self.client = JsonLogger(self.client_log, "client")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(5)

    def test_client_and_server_share_one_trace(self):
        status, body = traced_get(self.base + "/hello", self.client, self.ids)
        self.assertEqual(status, 200)
        (client_record,) = records(self.client_log)
        (server_record,) = records(self.server_log)
        self.assertEqual(client_record["trace_id"], server_record["trace_id"])
        self.assertNotEqual(client_record["span_id"], server_record["span_id"])
        self.assertEqual(json.loads(body)["span_id"], server_record["span_id"])

    def test_server_starts_a_new_trace_without_a_header(self):
        with urllib.request.urlopen(self.base + "/hello", timeout=5) as response:
            body = json.load(response)
        (server_record,) = records(self.server_log)
        self.assertEqual(body["trace_id"], server_record["trace_id"])
        self.assertRegex(body["trace_id"], r"^[0-9a-f]{32}$")

    def test_client_inside_a_span_continues_that_trace(self):
        parent = new_root(self.ids)
        token = current_context.set(parent)
        try:
            traced_get(self.base + "/hello", self.client, self.ids)
        finally:
            current_context.reset(token)
        (server_record,) = records(self.server_log)
        self.assertEqual(server_record["trace_id"], parent.trace_id)

    def test_request_log_has_http_attributes(self):
        traced_get(self.base + "/boom", self.client, self.ids)
        (server_record,) = records(self.server_log)
        self.assertEqual(
            server_record["attributes"],
            {"http_method": "GET", "http_route": "/boom", "http_status_code": 500},
        )

    def test_metrics_count_requests_and_time(self):
        traced_get(self.base + "/hello", self.client, self.ids)
        traced_get(self.base + "/hello", self.client, self.ids)
        traced_get(self.base + "/boom", self.client, self.ids)
        text = self.registry.render()
        self.assertIn('http_server_requests_total{method="GET",route="/hello",status_code="200"} 2', text)
        self.assertIn('http_server_requests_total{method="GET",route="/boom",status_code="500"} 1', text)
        self.assertIn('http_server_request_duration_seconds_count{method="GET",route="/hello"} 2', text)
        self.assertIn('http_server_request_duration_seconds_sum{method="GET",route="/hello"} 0.5', text)

    def test_unknown_paths_share_one_route_label(self):
        for name in ("a", "b", "c"):
            status, _ = traced_get(self.base + "/" + name, self.client, self.ids)
            self.assertEqual(status, 404)
        text = self.registry.render()
        self.assertIn('route="unmatched",status_code="404"} 3', text)
        self.assertNotIn('route="/a"', text)

    def test_metrics_endpoint_serves_the_text_format(self):
        traced_get(self.base + "/hello", self.client, self.ids)
        with urllib.request.urlopen(self.base + "/metrics", timeout=5) as response:
            content_type = response.headers["Content-Type"]
            text = response.read().decode()
        self.assertTrue(content_type.startswith("text/plain; version=0.0.4"))
        self.assertIn("# TYPE http_server_requests_total counter", text)


if __name__ == "__main__":
    unittest.main()
