import json
import pathlib
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import auditor

CSP = "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
HSTS = "max-age=63072000; includeSubDomains"
GOOD = [
    ("Content-Security-Policy", CSP),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Permissions-Policy", "geolocation=(), camera=(), microphone=()"),
    ("Server", "webserver"),
    ("Cache-Control", "no-store"),
]


def make(https=False, drop=(), add=(), body="", status=200):
    headers = [(k, v) for k, v in GOOD if k not in drop]
    if https:
        headers.append(("Strict-Transport-Security", HSTS))
    headers.extend(add)
    return auditor.Response(status, headers, body, https)


def rules(response):
    return [finding.rule for finding in auditor.audit(response)]


class BaselineTests(unittest.TestCase):
    def test_good_http_response_is_clean(self):
        self.assertEqual(auditor.audit(make()), [])

    def test_good_https_response_is_clean(self):
        self.assertEqual(auditor.audit(make(https=True)), [])

    def test_header_names_are_case_insensitive(self):
        response = auditor.Response(200, [(k.lower(), v) for k, v in GOOD])
        self.assertEqual(auditor.audit(response), [])

    def test_findings_are_sorted_by_severity(self):
        response = make(drop=("Content-Security-Policy", "Referrer-Policy"))
        severities = [f.severity for f in auditor.audit(response)]
        self.assertEqual(severities, sorted(severities, key=auditor.SEVERITY_ORDER.get))
        self.assertEqual(severities[0], "high")


class CspTests(unittest.TestCase):
    def test_missing_csp(self):
        self.assertEqual(rules(make(drop=("Content-Security-Policy",))), ["MC001"])

    def test_unsafe_inline(self):
        csp = "default-src 'self'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
        self.assertEqual(rules(make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp)])), ["MC002"])

    def test_unsafe_inline_with_nonce_is_ignored_by_browsers(self):
        csp = "script-src 'nonce-r4nd0m' 'unsafe-inline'; frame-ancestors 'none'"
        self.assertEqual(rules(make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp)])), [])

    def test_unsafe_eval_still_counts_with_nonce(self):
        csp = "script-src 'nonce-r4nd0m' 'unsafe-eval'; frame-ancestors 'none'"
        self.assertEqual(rules(make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp)])), ["MC002"])

    def test_wildcard_and_scheme_sources(self):
        for source in ("*", "https:", "http:", "data:"):
            csp = f"default-src 'self'; script-src {source}; frame-ancestors 'none'"
            found = rules(make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp)]))
            self.assertEqual(found, ["MC002"], source)

    def test_default_src_is_used_when_script_src_is_absent(self):
        csp = "default-src 'unsafe-inline'; frame-ancestors 'none'"
        self.assertEqual(rules(make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp)])), ["MC002"])

    def test_policy_without_script_control(self):
        csp = "img-src 'self'; frame-ancestors 'none'"
        self.assertEqual(rules(make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp)])), ["MC002"])

    def test_no_frame_control(self):
        csp = "default-src 'self'"
        self.assertEqual(rules(make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp)])), ["MC003"])

    def test_x_frame_options_is_enough(self):
        csp = "default-src 'self'"
        response = make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp), ("X-Frame-Options", "DENY")])
        self.assertEqual(rules(response), [])

    def test_directive_names_are_case_insensitive(self):
        csp = "DEFAULT-SRC 'self'; FRAME-ANCESTORS 'none'"
        self.assertEqual(rules(make(drop=("Content-Security-Policy",), add=[("Content-Security-Policy", csp)])), [])


class HeaderTests(unittest.TestCase):
    def test_hsts_missing_on_https(self):
        response = make()
        response.https = True
        self.assertEqual(rules(response), ["MC004"])

    def test_hsts_not_needed_on_http(self):
        self.assertNotIn("MC004", rules(make()))

    def test_hsts_short_max_age(self):
        response = make(https=True, add=[])
        response.headers = [(k, "max-age=300") if k == "Strict-Transport-Security" else (k, v) for k, v in response.headers]
        self.assertEqual(rules(response), ["MC005"])

    def test_hsts_without_max_age(self):
        response = make(https=True)
        response.headers = [(k, "includeSubDomains") if k == "Strict-Transport-Security" else (k, v) for k, v in response.headers]
        self.assertEqual(rules(response), ["MC005"])

    def test_hsts_one_year_is_enough(self):
        response = make(https=True)
        response.headers = [(k, "max-age=31536000") if k == "Strict-Transport-Security" else (k, v) for k, v in response.headers]
        self.assertEqual(rules(response), [])

    def test_nosniff_missing_or_wrong(self):
        self.assertEqual(rules(make(drop=("X-Content-Type-Options",))), ["MC006"])
        self.assertEqual(rules(make(drop=("X-Content-Type-Options",), add=[("X-Content-Type-Options", "sniff")])), ["MC006"])

    def test_referrer_policy(self):
        self.assertEqual(rules(make(drop=("Referrer-Policy",))), ["MC007"])
        self.assertEqual(rules(make(drop=("Referrer-Policy",), add=[("Referrer-Policy", "unsafe-url")])), ["MC007"])
        self.assertEqual(rules(make(drop=("Referrer-Policy",), add=[("Referrer-Policy", "no-referrer-when-downgrade")])), ["MC007"])
        self.assertEqual(rules(make(drop=("Referrer-Policy",), add=[("Referrer-Policy", "no-referrer")])), [])

    def test_permissions_policy(self):
        self.assertEqual(rules(make(drop=("Permissions-Policy",))), ["MC008"])


class CookieTests(unittest.TestCase):
    def cookie(self, value, https=False):
        return rules(make(https=https, add=[("Set-Cookie", value)]))

    def test_good_cookie(self):
        self.assertEqual(self.cookie("sid=abc; Path=/; HttpOnly; SameSite=Lax"), [])
        self.assertEqual(self.cookie("sid=abc; Path=/; HttpOnly; SameSite=Strict; Secure", https=True), [])

    def test_missing_httponly(self):
        self.assertEqual(self.cookie("sid=abc; SameSite=Lax"), ["MC010"])

    def test_missing_samesite(self):
        self.assertEqual(self.cookie("sid=abc; HttpOnly"), ["MC011"])

    def test_missing_secure_on_https(self):
        self.assertEqual(self.cookie("sid=abc; HttpOnly; SameSite=Lax", https=True), ["MC012"])

    def test_attribute_names_are_case_insensitive(self):
        self.assertEqual(self.cookie("sid=abc; httponly; samesite=lax"), [])

    def test_samesite_none_needs_secure(self):
        self.assertEqual(self.cookie("sid=abc; HttpOnly; SameSite=None"), ["MC013"])
        self.assertEqual(self.cookie("sid=abc; HttpOnly; SameSite=None; Secure"), [])

    def test_host_prefix_rules(self):
        self.assertEqual(self.cookie("__Host-sid=abc; HttpOnly; SameSite=Lax; Path=/; Secure"), [])
        self.assertEqual(self.cookie("__Host-sid=abc; HttpOnly; SameSite=Lax; Path=/app; Secure"), ["MC014"])
        self.assertEqual(self.cookie("__Host-sid=abc; HttpOnly; SameSite=Lax; Path=/; Secure; Domain=example.test"), ["MC014"])
        self.assertEqual(self.cookie("__Host-sid=abc; HttpOnly; SameSite=Lax; Path=/"), ["MC014"])

    def test_secure_prefix_rule(self):
        self.assertEqual(self.cookie("__Secure-sid=abc; HttpOnly; SameSite=Lax"), ["MC014"])

    def test_each_cookie_is_checked(self):
        found = rules(make(add=[("Set-Cookie", "a=1; HttpOnly; SameSite=Lax"), ("Set-Cookie", "b=2")]))
        self.assertEqual(found, ["MC010", "MC011"])

    def test_cookie_needs_no_store(self):
        response = make(drop=("Cache-Control",), add=[("Set-Cookie", "sid=abc; HttpOnly; SameSite=Lax")])
        self.assertEqual(rules(response), ["MC016"])
        response = make(drop=("Cache-Control",), add=[("Set-Cookie", "sid=abc; HttpOnly; SameSite=Lax"), ("Cache-Control", "private, no-store")])
        self.assertEqual(rules(response), [])


class DisclosureTests(unittest.TestCase):
    def test_server_version(self):
        self.assertEqual(rules(make(drop=("Server",), add=[("Server", "BaseHTTP/0.6 Python/3.13.5")])), ["MC009"])
        self.assertEqual(rules(make(drop=("Server",), add=[("Server", "nginx/1.27.0")])), ["MC009"])

    def test_server_without_version(self):
        self.assertEqual(rules(make(drop=("Server",), add=[("Server", "nginx")])), [])
        self.assertEqual(rules(make(drop=("Server",))), [])

    def test_x_powered_by(self):
        self.assertEqual(rules(make(add=[("X-Powered-By", "Express")])), ["MC009"])

    def test_python_trace_in_body(self):
        body = 'Traceback (most recent call last):\n  File "/srv/app.py", line 12, in run\nValueError'
        self.assertEqual(rules(make(body=body, status=500)), ["MC017"])

    def test_java_trace_in_body(self):
        body = "java.lang.NullPointerException\n    at com.example.Shop.pay(Shop.java:42)\n"
        self.assertEqual(rules(make(body=body, status=500)), ["MC017"])

    def test_plain_error_body_is_fine(self):
        self.assertEqual(rules(make(body='{"error": "internal error", "id": "a1b2"}', status=500)), [])

    def test_directory_listing(self):
        self.assertEqual(rules(make(body="<html><title>Index of /static/</title>")), ["MC018"])
        self.assertEqual(rules(make(body="<h1>Directory listing for /x/</h1>")), ["MC018"])


class CorsTests(unittest.TestCase):
    def test_wildcard_with_credentials(self):
        response = make(add=[("Access-Control-Allow-Origin", "*"), ("Access-Control-Allow-Credentials", "true")])
        self.assertEqual(rules(response), ["MC015"])

    def test_wildcard_without_credentials_is_allowed_for_public_data(self):
        self.assertEqual(rules(make(add=[("Access-Control-Allow-Origin", "*")])), [])

    def test_null_origin(self):
        self.assertEqual(rules(make(add=[("Access-Control-Allow-Origin", "null")])), ["MC015"])

    def test_listed_origin_is_fine(self):
        response = make(add=[("Access-Control-Allow-Origin", "https://app.example.test"), ("Access-Control-Allow-Credentials", "true")])
        self.assertEqual(rules(response), [])


class FetchAndCliTests(unittest.TestCase):
    def serve(self, headers, body=b"ok"):
        class Fixed(BaseHTTPRequestHandler):
            def version_string(self):
                return "webserver"

            def do_GET(self):
                self.send_response(200)
                for key, value in headers:
                    self.send_header(key, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Fixed)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return "http://127.0.0.1:" + str(server.server_address[1]) + "/"

    def run_cli(self, *args):
        script = pathlib.Path(auditor.__file__).resolve()
        return subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, text=True, timeout=30)

    def test_fetch_reads_status_headers_and_body(self):
        url = self.serve([("X-Test", "1")], b"hello")
        response = auditor.fetch(url)
        self.assertEqual((response.status, response.body, response.https), (200, "hello", False))
        self.assertEqual(response.first("x-test"), "1")

    def test_fetch_rejects_other_schemes(self):
        with self.assertRaises(ValueError):
            auditor.fetch("file:///etc/passwd")

    def test_cli_reports_findings_with_exit_1(self):
        url = self.serve([("Content-Type", "text/plain")])
        result = self.run_cli(url)
        self.assertEqual(result.returncode, 1)
        self.assertIn("MC001", result.stdout)

    def test_cli_clean_exit_0(self):
        url = self.serve([(k, v) for k, v in GOOD])
        result = self.run_cli(url)
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_cli_json_output(self):
        url = self.serve([])
        result = self.run_cli(url, "--json")
        self.assertEqual(result.returncode, 1)
        data = json.loads(result.stdout)
        self.assertEqual(data[0]["rule"], "MC001")
        self.assertEqual(set(data[0]), {"rule", "severity", "message"})

    def test_cli_usage_and_bad_url_exit_2(self):
        self.assertEqual(self.run_cli().returncode, 2)
        self.assertEqual(self.run_cli("ftp://127.0.0.1/").returncode, 2)

    def test_cli_connection_error_exit_2(self):
        self.assertEqual(self.run_cli("http://127.0.0.1:1/").returncode, 2)


if __name__ == "__main__":
    unittest.main()
