import contextlib
import io
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import netdoctor

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
FIXTURES = os.path.join(HERE, "fixtures")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status = {"/ok": 200, "/missing": 404, "/boom": 500}.get(self.path, 200)
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


class TlsServer:
    def __init__(self, certfile, keyfile):
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.minimum_version = ssl.TLSVersion.TLSv1_3
        self.context.load_cert_chain(certfile, keyfile)
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(8)
        self.sock.settimeout(0.05)
        self.port = self.sock.getsockname()[1]
        self.running = True
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def loop(self):
        while self.running:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                continue
            try:
                self.context.wrap_socket(conn, server_side=True).close()
            except OSError:
                conn.close()

    def close(self):
        self.running = False
        self.thread.join()
        self.sock.close()


def make_cert(directory, name, days):
    key = os.path.join(directory, name + ".key")
    cert = os.path.join(directory, name + ".pem")
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
         "-nodes", "-keyout", key, "-out", cert, "-days", str(days), "-subj", "/CN=localhost",
         "-addext", "subjectAltName=IP:127.0.0.1"],
        check=True, capture_output=True)
    return cert, key


class ClassifyTests(unittest.TestCase):
    def test_signatures(self):
        cases = [
            (ConnectionRefusedError(), "refused"),
            (ConnectionResetError(), "reset"),
            (TimeoutError(), "timeout"),
            (socket.timeout(), "timeout"),
            (socket.gaierror(-2, "Name or service not known"), "dns"),
            (ssl.SSLCertVerificationError(1, "bad"), "certificate"),
            (ssl.SSLError(1, "handshake"), "tls"),
            (OSError("other"), "other"),
        ]
        for exc, expected in cases:
            self.assertEqual(netdoctor.classify_error(exc), expected, repr(exc))


class PortTests(unittest.TestCase):
    def test_open_port(self):
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            server.listen(1)
            out = netdoctor.check_port("127.0.0.1", server.getsockname()[1])
        self.assertTrue(out["ok"])
        self.assertEqual(out["state"], "open")

    def test_closed_port_is_refused(self):
        out = netdoctor.check_port("127.0.0.1", free_port())
        self.assertFalse(out["ok"])
        self.assertEqual(out["state"], "refused")


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, kwargs={"poll_interval": 0.01},
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_ok(self):
        out = netdoctor.check_http("127.0.0.1", self.port, "/ok")
        self.assertEqual((out["ok"], out["status"]), (True, 200))

    def test_not_found(self):
        out = netdoctor.check_http("127.0.0.1", self.port, "/missing")
        self.assertEqual((out["ok"], out["status"], out["state"]), (False, 404, "http_error"))
        self.assertIn("404", out["detail"])

    def test_server_error(self):
        out = netdoctor.check_http("127.0.0.1", self.port, "/boom")
        self.assertEqual((out["ok"], out["status"]), (False, 500))

    def test_refused(self):
        out = netdoctor.check_http("127.0.0.1", free_port())
        self.assertEqual((out["ok"], out["state"]), (False, "refused"))


class DaysLeftTests(unittest.TestCase):
    def test_whole_days(self):
        now = ssl.cert_time_to_seconds("Jan  1 00:00:00 2030 GMT") - 10 * 86400
        self.assertEqual(netdoctor.days_left("Jan  1 00:00:00 2030 GMT", now), 10)

    def test_partial_day_rounds_down(self):
        now = ssl.cert_time_to_seconds("Jan  1 00:00:00 2030 GMT") - 10 * 86400 - 3600
        self.assertEqual(netdoctor.days_left("Jan  1 00:00:00 2030 GMT", now), 10)

    def test_expired_is_negative(self):
        now = ssl.cert_time_to_seconds("Jan  1 00:00:00 2030 GMT") + 86400
        self.assertEqual(netdoctor.days_left("Jan  1 00:00:00 2030 GMT", now), -1)


class TlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.cert, cls.key = make_cert(cls.tmp.name, "good", 30)
        cls.other_cert, _ = make_cert(cls.tmp.name, "other", 30)
        cls.short_cert, cls.short_key = make_cert(cls.tmp.name, "short", 3)
        cls.server = TlsServer(cls.cert, cls.key)
        cls.short_server = TlsServer(cls.short_cert, cls.short_key)

    @classmethod
    def tearDownClass(cls):
        cls.server.close()
        cls.short_server.close()
        cls.tmp.cleanup()

    def test_good_certificate(self):
        out = netdoctor.check_tls("127.0.0.1", self.server.port, cafile=self.cert)
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["version"], "TLSv1.3")
        self.assertIn(out["days_left"], (28, 29, 30))

    def test_unknown_ca(self):
        out = netdoctor.check_tls("127.0.0.1", self.server.port, cafile=self.other_cert)
        self.assertEqual((out["ok"], out["state"]), (False, "certificate"))

    def test_certificate_close_to_expiry(self):
        out = netdoctor.check_tls("127.0.0.1", self.short_server.port, cafile=self.short_cert)
        self.assertEqual((out["ok"], out["state"]), (False, "expiring"))
        self.assertIn(out["days_left"], (1, 2, 3))

    def test_warn_days_is_a_parameter(self):
        out = netdoctor.check_tls("127.0.0.1", self.short_server.port,
                                  cafile=self.short_cert, warn_days=1)
        self.assertTrue(out["ok"], out)

    def test_port_without_tls(self):
        with socket.socket() as plain:
            plain.bind(("127.0.0.1", 0))
            plain.listen(1)
            port = plain.getsockname()[1]
            threading.Thread(target=lambda: plain.accept()[0].close(), daemon=True).start()
            out = netdoctor.check_tls("127.0.0.1", port, cafile=self.cert)
        self.assertFalse(out["ok"])
        self.assertIn(out["state"], ("tls", "reset", "other"))

    def test_refused(self):
        out = netdoctor.check_tls("127.0.0.1", free_port(), cafile=self.cert)
        self.assertEqual((out["ok"], out["state"]), (False, "refused"))


class ReportTests(unittest.TestCase):
    def test_all_ok(self):
        checks = [{"ok": True}, {"ok": True}]
        report = netdoctor.build_report("t", checks)
        self.assertEqual(report, {"target": "t", "ok": True, "checks": checks})

    def test_one_failure_fails_the_report(self):
        self.assertFalse(netdoctor.build_report("t", [{"ok": True}, {"ok": False}])["ok"])

    def test_run_checks_is_json(self):
        port = free_port()
        report = netdoctor.run_checks("127.0.0.1", port)
        self.assertEqual(json.loads(json.dumps(report))["target"], f"127.0.0.1:{port}")
        self.assertFalse(report["ok"])
        self.assertEqual([c["name"] for c in report["checks"]], ["port", "http"])

    def test_cli_exit_code(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = netdoctor.main(["--port", str(free_port())])
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(out.getvalue())["ok"])


class FixtureTests(unittest.TestCase):
    ALLOWED = [ipaddress.ip_network(n) for n in (
        "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "10.0.0.0/8",
        "127.0.0.0/8", "0.0.0.0/32")]

    def test_fixtures_use_documentation_addresses(self):
        names = sorted(os.listdir(FIXTURES))
        self.assertEqual(len(names), 8)
        for name in names:
            with open(os.path.join(FIXTURES, name)) as handle:
                for text in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", handle.read()):
                    address = ipaddress.ip_address(text)
                    self.assertTrue(any(address in net for net in self.ALLOWED), (name, text))


QUESTIONS = {
    1: [r"127\.0\.0\.1|loopback|localhost", r"0\.0\.0\.0|all interfaces|bound|bind"],
    2: [r"time[sd]? ?out|no (reply|answer|response)|unanswered", r"firewall|filter|drop|security group|route|unreachable"],
    3: [r"expired|expiry|notAfter", r"renew|new certificate|acme|certbot|replace|rotate"],
    4: [r"san\b|subject alternative name", r"api\.example\.net", r"www\.example\.net|mismatch|does not match|not listed"],
    5: [r"nxdomain|does not exist|no such (name|domain)|not exist", r"typo|reporting|misspell|wrong name|spelling|record"],
    6: [r"rst|reset", r"server|peer|application|203\.0\.113\.80", r"after|request|payload|received|accepted"],
    7: [r"mtu|pmtu", r"icmp|fragmentation needed|mss|black ?hole"],
    8: [r"close-wait", r"not close|never close|leak|does not call close|forgot to close|descriptor|\bfd\b"],
}


def read_answers():
    path = os.path.join(MODULE, "ANSWERS.md")
    with open(path) as handle:
        text = handle.read()
    answers = {}
    pieces = re.split(r"^## Q(\d+)\b.*$", text, flags=re.M)
    for number, body in zip(pieces[1::2], pieces[2::2]):
        match = re.search(r"^Answer:(.*)", body, flags=re.M | re.S)
        answers[int(number)] = match.group(1).strip() if match else ""
    return answers


class AnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.answers = read_answers()


def make_answer_test(number, groups):
    def test(self):
        answer = self.answers.get(number, "")
        self.assertNotIn("TODO", answer)
        self.assertGreaterEqual(len(answer.split()), 15, "write at least 15 words")
        for pattern in groups:
            self.assertRegex(answer.lower(), pattern, f"Q{number}: a key fact is missing")
    return test


for _number, _groups in QUESTIONS.items():
    setattr(AnswerTests, f"test_q{_number}", make_answer_test(_number, _groups))


if __name__ == "__main__":
    unittest.main()
