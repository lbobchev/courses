import http.client
import pathlib
import shutil
import tempfile
import threading
import unittest

import auditor
import sample_server

ORIGIN = "https://app.example.test"


class ServerCase(unittest.TestCase):
    https = False

    @classmethod
    def setUpClass(cls):
        cls.folder = pathlib.Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.folder, ignore_errors=True)
        (cls.folder / "app.js").write_text("console.log(1);", encoding="utf-8")
        (cls.folder / "sub").mkdir()
        (cls.folder / "sub" / "x.txt").write_text("x", encoding="utf-8")
        (cls.folder.parent / (cls.folder.name + "-secret.txt")).write_text("SECRET-DEMO", encoding="utf-8")
        cls.addClassCleanup((cls.folder.parent / (cls.folder.name + "-secret.txt")).unlink)
        cls.server = sample_server.make_server(cls.folder, origins=[ORIGIN], https=cls.https)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.addClassCleanup(cls.stop)

    @classmethod
    def stop(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(5)

    def get(self, path, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request("GET", path, headers=headers or {})
            reply = connection.getresponse()
            body = reply.read().decode("utf-8", "replace")
            return auditor.Response(reply.status, reply.getheaders(), body, self.https)
        finally:
            connection.close()


class HttpServerTests(ServerCase):
    def test_every_route_passes_the_auditor(self):
        for path in ("/", "/api/data", "/boom", "/static/app.js", "/static/", "/static/sub/", "/nothing"):
            response = self.get(path)
            self.assertEqual(auditor.audit(response), [], path)

    def test_status_codes(self):
        self.assertEqual(self.get("/").status, 200)
        self.assertEqual(self.get("/boom").status, 500)
        self.assertEqual(self.get("/nothing").status, 404)
        self.assertEqual(self.get("/static/app.js").status, 200)

    def test_banner_has_no_version(self):
        self.assertEqual(self.get("/").first("Server"), "webserver")

    def test_no_hsts_over_plain_http(self):
        self.assertIsNone(self.get("/").first("Strict-Transport-Security"))

    def test_session_cookie_flags(self):
        cookie = self.get("/").first("Set-Cookie")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertNotIn("Secure", cookie)

    def test_error_page_is_generic_and_logged(self):
        response = self.get("/boom")
        self.assertNotIn("Traceback", response.body)
        self.assertNotIn("password", response.body)
        self.assertNotIn(".py", response.body)
        self.assertIn("internal error", response.body)
        error_id, detail = self.server.error_log[-1]
        self.assertIn(error_id, response.body)
        self.assertIn("password rejected", detail)

    def test_directory_has_no_listing(self):
        for path in ("/static/", "/static/sub/", "/static/sub"):
            response = self.get(path)
            self.assertEqual(response.status, 404, path)
            self.assertNotIn("app.js", response.body)

    def test_static_file_content_type(self):
        self.assertTrue(self.get("/static/app.js").first("Content-Type").startswith("text/javascript"))

    def test_static_traversal_is_refused(self):
        name = self.folder.name + "-secret.txt"
        for path in ("/static/../" + name, "/static/sub/../../" + name):
            response = self.get(path)
            self.assertNotIn("SECRET-DEMO", response.body)

    def test_listed_origin_gets_cors(self):
        response = self.get("/api/data", {"Origin": ORIGIN})
        self.assertEqual(response.first("Access-Control-Allow-Origin"), ORIGIN)
        self.assertEqual(response.first("Vary"), "Origin")
        self.assertIsNone(response.first("Access-Control-Allow-Credentials"))

    def test_other_origin_gets_no_cors(self):
        for origin in ("https://evil.example.test", "null", "https://app.example.test.evil.test"):
            response = self.get("/api/data", {"Origin": origin})
            self.assertIsNone(response.first("Access-Control-Allow-Origin"), origin)
            self.assertEqual(response.first("Vary"), "Origin")

    def test_no_origin_header_gets_no_cors(self):
        self.assertIsNone(self.get("/api/data").first("Access-Control-Allow-Origin"))


class HttpsModeTests(ServerCase):
    https = True

    def test_hsts_and_secure_cookie(self):
        response = self.get("/")
        self.assertIn("max-age=63072000", response.first("Strict-Transport-Security"))
        self.assertIn("Secure", response.first("Set-Cookie"))

    def test_https_responses_pass_the_auditor(self):
        for path in ("/", "/api/data", "/boom", "/static/app.js", "/static/"):
            self.assertEqual(auditor.audit(self.get(path)), [], path)


class HelperTests(unittest.TestCase):
    def test_security_headers(self):
        headers = sample_server.security_headers(False)
        for name in ("Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy", "Permissions-Policy", "Cache-Control"):
            self.assertIn(name, headers)
        self.assertNotIn("Strict-Transport-Security", headers)
        self.assertIn("Strict-Transport-Security", sample_server.security_headers(True))

    def test_cors_headers(self):
        allowed = frozenset([ORIGIN])
        self.assertEqual(sample_server.cors_headers(ORIGIN, allowed)["Access-Control-Allow-Origin"], ORIGIN)
        self.assertNotIn("Access-Control-Allow-Origin", sample_server.cors_headers("https://x.test", allowed))
        self.assertNotIn("Access-Control-Allow-Origin", sample_server.cors_headers(None, allowed))

    def test_session_cookie(self):
        self.assertEqual(sample_server.session_cookie("t", False), "sid=t; Path=/; HttpOnly; SameSite=Lax")
        self.assertTrue(sample_server.session_cookie("t", True).endswith("; Secure"))


if __name__ == "__main__":
    unittest.main()
