import http.client
import json
import os
import pathlib
import shutil
import tempfile
import threading
import unittest

import notesapp

PUBLIC_IP = "93.184.216.34"
OTHER_PUBLIC_IP = "8.8.4.4"
ALLOWLIST = ("preview.example.test", "docs.example.test")
RESOLVED = {
    "preview.example.test": [PUBLIC_IP],
    "docs.example.test": [OTHER_PUBLIC_IP],
}


class Lab(unittest.TestCase):
    secure_cookies = False

    @classmethod
    def setUpClass(cls):
        cls.folder = pathlib.Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.folder, ignore_errors=True)
        cls.attachments = cls.folder / "attachments"
        cls.attachments.mkdir()
        (cls.attachments / "public.txt").write_text("public file", encoding="utf-8")
        (cls.folder / "outside.txt").write_text("OUTSIDE-DEMO-DATA", encoding="utf-8")
        os.symlink(cls.folder / "outside.txt", cls.attachments / "link.txt")
        db_path = str(cls.folder / "notes.db")
        notesapp.init_db(db_path)
        cls.calls = []
        cls.resolved = dict(RESOLVED)

        def resolver(host, port):
            return cls.resolved.get(host, [])

        def fetcher(target):
            cls.calls.append(target)
            return 200, "preview of " + target.host

        app = notesapp.App(
            db_path,
            str(cls.attachments),
            allowlist=ALLOWLIST,
            resolver=resolver,
            fetcher=fetcher,
            secure_cookies=cls.secure_cookies,
        )
        cls.server = notesapp.make_server(app, "127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.addClassCleanup(cls.stop_server)
        cls.cookies = {}
        for name in ("alice", "bob", "carol"):
            response, _ = cls.request("POST", "/login", body={"user": name, "password": name + "-demo-pass"})
            cls.cookies[name] = response.getheader("Set-Cookie").split(";")[0]

    @classmethod
    def stop_server(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(5)

    @classmethod
    def request(cls, method, path, user=None, body=None, headers=None, csrf=False):
        sent = dict(headers or {})
        if user:
            sent["Cookie"] = cls.cookies[user]
        if csrf:
            sent["X-CSRF-Token"] = cls.csrf_token(user)
        payload = None
        if body is not None:
            payload = json.dumps(body)
            sent["Content-Type"] = "application/json"
        connection = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        try:
            connection.request(method, path, body=payload, headers=sent)
            response = connection.getresponse()
            data = response.read()
        finally:
            connection.close()
        try:
            return response, json.loads(data)
        except ValueError:
            return response, data.decode("utf-8", "replace")

    @classmethod
    def csrf_token(cls, user):
        connection = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        try:
            connection.request("GET", "/csrf", headers={"Cookie": cls.cookies[user]})
            return json.loads(connection.getresponse().read())["token"]
        finally:
            connection.close()


class ObjectLevelTests(Lab):
    def test_owner_reads_own_note(self):
        response, data = self.request("GET", "/notes/1", user="alice")
        self.assertEqual(response.status, 200)
        self.assertEqual(data["title"], "Alice plan")

    def test_other_user_gets_404_for_a_foreign_note(self):
        response, data = self.request("GET", "/notes/2", user="alice")
        self.assertEqual(response.status, 404)
        self.assertNotIn("Bob", json.dumps(data))

    def test_foreign_note_and_missing_note_look_the_same(self):
        foreign = self.request("GET", "/notes/2", user="alice")
        missing = self.request("GET", "/notes/999", user="alice")
        self.assertEqual((foreign[0].status, foreign[1]), (missing[0].status, missing[1]))

    def test_admin_has_no_object_access_to_foreign_notes(self):
        response, _ = self.request("GET", "/notes/1", user="carol")
        self.assertEqual(response.status, 404)

    def test_list_shows_only_own_notes(self):
        response, data = self.request("GET", "/notes", user="bob")
        self.assertEqual(response.status, 200)
        self.assertEqual([note["title"] for note in data], ["Bob secret"])

    def test_foreign_delete_is_refused_and_keeps_the_note(self):
        response, _ = self.request("DELETE", "/notes/2", user="alice", csrf=True)
        self.assertEqual(response.status, 404)
        again, data = self.request("GET", "/notes/2", user="bob")
        self.assertEqual((again.status, data["title"]), (200, "Bob secret"))

    def test_owner_can_create_and_delete(self):
        response, data = self.request("POST", "/notes", user="alice", body={"title": "t", "body": "b"}, csrf=True)
        self.assertEqual(response.status, 201)
        deleted, _ = self.request("DELETE", "/notes/" + str(data["id"]), user="alice", csrf=True)
        self.assertEqual(deleted.status, 200)

    def test_requests_without_a_session_get_401(self):
        for path in ("/notes", "/notes/1", "/admin/notes", "/csrf"):
            response, _ = self.request("GET", path)
            self.assertEqual(response.status, 401, path)

    def test_unknown_session_gets_401(self):
        response, _ = self.request("GET", "/notes", headers={"Cookie": "session=not-a-session"})
        self.assertEqual(response.status, 401)

    def test_unknown_route_is_denied(self):
        response, _ = self.request("GET", "/secret-admin", user="carol")
        self.assertEqual(response.status, 404)


class RoleTests(Lab):
    def test_user_cannot_use_the_admin_route(self):
        response, _ = self.request("GET", "/admin/notes", user="alice")
        self.assertEqual(response.status, 403)

    def test_admin_can_use_the_admin_route(self):
        response, data = self.request("GET", "/admin/notes", user="carol")
        self.assertEqual(response.status, 200)
        self.assertGreaterEqual(len(data), 3)

    def test_has_role(self):
        self.assertTrue(notesapp.has_role({"role": "admin"}, "admin"))
        self.assertFalse(notesapp.has_role({"role": "user"}, "admin"))

    def test_require_owner(self):
        self.assertTrue(notesapp.require_owner({"owner_id": 1}, {"id": 1}))
        self.assertFalse(notesapp.require_owner({"owner_id": 1}, {"id": 2}))


class CsrfTests(Lab):
    def test_post_without_token_is_refused(self):
        response, _ = self.request("POST", "/notes", user="alice", body={"title": "x"})
        self.assertEqual(response.status, 403)

    def test_post_with_wrong_token_is_refused(self):
        response, _ = self.request("POST", "/notes", user="alice", body={"title": "x"}, headers={"X-CSRF-Token": "abc"})
        self.assertEqual(response.status, 403)

    def test_token_of_another_session_is_refused(self):
        other = self.csrf_token("bob")
        response, _ = self.request("POST", "/notes", user="alice", body={"title": "x"}, headers={"X-CSRF-Token": other})
        self.assertEqual(response.status, 403)

    def test_delete_without_token_is_refused(self):
        response, _ = self.request("DELETE", "/notes/1", user="alice")
        self.assertEqual(response.status, 403)

    def test_post_with_valid_token_works(self):
        response, _ = self.request("POST", "/notes", user="alice", body={"title": "x"}, csrf=True)
        self.assertEqual(response.status, 201)

    def test_cross_site_request_is_refused_even_with_a_valid_token(self):
        response, _ = self.request(
            "POST", "/notes", user="alice", body={"title": "x"}, csrf=True, headers={"Sec-Fetch-Site": "cross-site"}
        )
        self.assertEqual(response.status, 403)

    def test_same_origin_request_is_accepted(self):
        response, _ = self.request(
            "POST", "/notes", user="alice", body={"title": "x"}, csrf=True, headers={"Sec-Fetch-Site": "same-origin"}
        )
        self.assertEqual(response.status, 201)

    def test_token_functions(self):
        secret = b"k" * 32
        token = notesapp.csrf_token_for(secret, "session-1")
        self.assertEqual(token, notesapp.csrf_token_for(secret, "session-1"))
        self.assertNotEqual(token, notesapp.csrf_token_for(secret, "session-2"))
        self.assertTrue(notesapp.csrf_ok(secret, "session-1", token))
        self.assertFalse(notesapp.csrf_ok(secret, "session-1", ""))
        self.assertFalse(notesapp.csrf_ok(secret, "session-1", token[:-1]))
        self.assertFalse(notesapp.csrf_ok(secret, "session-1", "é" * 64))

    def test_cross_site_blocked(self):
        self.assertTrue(notesapp.cross_site_blocked({"Sec-Fetch-Site": "cross-site"}))
        self.assertTrue(notesapp.cross_site_blocked({"Sec-Fetch-Site": "same-site"}))
        self.assertFalse(notesapp.cross_site_blocked({"Sec-Fetch-Site": "same-origin"}))
        self.assertFalse(notesapp.cross_site_blocked({"Sec-Fetch-Site": "none"}))
        self.assertFalse(notesapp.cross_site_blocked({}))


class CookieTests(Lab):
    def test_login_cookie_flags(self):
        response, _ = self.request("POST", "/login", body={"user": "alice", "password": "alice-demo-pass"})
        cookie = response.getheader("Set-Cookie")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertIn("Path=/", cookie)

    def test_wrong_password_is_refused(self):
        response, _ = self.request("POST", "/login", body={"user": "alice", "password": "wrong"})
        self.assertEqual(response.status, 401)
        self.assertIsNone(response.getheader("Set-Cookie"))

    def test_unknown_user_is_refused(self):
        response, _ = self.request("POST", "/login", body={"user": "mallory", "password": "x"})
        self.assertEqual(response.status, 401)

    def test_session_cookie_secure_flag(self):
        self.assertIn("Secure", notesapp.session_cookie("t", True))
        self.assertNotIn("Secure", notesapp.session_cookie("t", False))
        self.assertTrue(notesapp.session_cookie("t", False).startswith("session=t;"))


class SecureCookieServerTests(Lab):
    secure_cookies = True

    def test_server_sets_secure_when_configured(self):
        response, _ = self.request("POST", "/login", body={"user": "bob", "password": "bob-demo-pass"})
        self.assertIn("Secure", response.getheader("Set-Cookie"))


class PathTraversalTests(Lab):
    def get(self, name):
        return self.request("GET", "/attachments/" + name)

    def test_public_file_is_served(self):
        response, data = self.get("public.txt")
        self.assertEqual((response.status, data), (200, "public file"))

    def test_dot_dot_encoded_slash(self):
        self.assertEqual(self.get("..%2foutside.txt")[0].status, 404)

    def test_encoded_dot_dot(self):
        self.assertEqual(self.get("%2e%2e/outside.txt")[0].status, 404)

    def test_absolute_path(self):
        self.assertEqual(self.get("%2fetc%2fpasswd")[0].status, 404)

    def test_symlink_that_leaves_the_folder(self):
        response, data = self.get("link.txt")
        self.assertEqual(response.status, 404)
        self.assertNotIn("OUTSIDE", str(data))

    def test_null_byte(self):
        self.assertEqual(self.get("public.txt%00.png")[0].status, 404)

    def test_folder_itself(self):
        self.assertEqual(self.get("")[0].status, 404)

    def test_safe_join_unit(self):
        root = str(self.attachments)
        self.assertIsNotNone(notesapp.safe_join(root, "public.txt"))
        self.assertIsNone(notesapp.safe_join(root, "../outside.txt"))
        self.assertIsNone(notesapp.safe_join(root, "a/../../outside.txt"))
        self.assertIsNone(notesapp.safe_join(root, "/etc/passwd"))
        self.assertIsNone(notesapp.safe_join(root, ""))
        self.assertIsNone(notesapp.safe_join(root, "link.txt"))


class UrlValidationTests(unittest.TestCase):
    def check(self, url, resolved=None, allowlist=ALLOWLIST):
        table = dict(RESOLVED)
        table.update(resolved or {})
        return notesapp.validate_url(url, allowlist, lambda host, port: table.get(host, []))

    def assert_rejected(self, url, resolved=None, allowlist=ALLOWLIST):
        with self.assertRaises(notesapp.UrlRejected):
            self.check(url, resolved, allowlist)

    def test_allowed_url(self):
        target = self.check("https://preview.example.test/page?x=1")
        self.assertEqual(target.scheme, "https")
        self.assertEqual(target.host, "preview.example.test")
        self.assertEqual(target.port, 443)
        self.assertEqual(target.path, "/page?x=1")
        self.assertEqual(target.ip, PUBLIC_IP)

    def test_host_is_case_insensitive(self):
        self.assertEqual(self.check("http://PREVIEW.example.test/").host, "preview.example.test")

    def test_empty_path_becomes_slash(self):
        self.assertEqual(self.check("http://preview.example.test").path, "/")

    def test_other_schemes(self):
        for url in ("file:///etc/passwd", "gopher://preview.example.test/", "ftp://preview.example.test/", "//preview.example.test/"):
            self.assert_rejected(url)

    def test_host_not_in_allowlist(self):
        self.assert_rejected("http://evil.example.test/", {"evil.example.test": [PUBLIC_IP]})

    def test_userinfo_trick(self):
        self.assert_rejected("http://preview.example.test@evil.example.test/", {"evil.example.test": [PUBLIC_IP]})
        self.assert_rejected("http://evil.example.test@preview.example.test/")

    def test_backslash_and_whitespace(self):
        self.assert_rejected("http://evil.example.test\\@preview.example.test/")
        self.assert_rejected("http://preview.example.test/ x")
        self.assert_rejected("http://preview.example.test/\r\nHost: x")

    def test_other_port(self):
        self.assert_rejected("http://preview.example.test:8080/")
        self.assert_rejected("https://preview.example.test:80/")
        self.assert_rejected("http://preview.example.test:99999/")

    def test_ip_literal_is_not_in_the_allowlist(self):
        for url in ("http://127.0.0.1/", "http://169.254.169.254/latest/meta-data/", "http://[::1]/", "http://2130706433/"):
            self.assert_rejected(url)

    def test_loopback_resolution(self):
        self.assert_rejected("http://preview.example.test/", {"preview.example.test": ["127.0.0.1"]})

    def test_metadata_address_resolution(self):
        self.assert_rejected("http://preview.example.test/", {"preview.example.test": ["169.254.169.254"]})

    def test_private_ranges(self):
        for address in ("10.0.0.5", "172.16.0.1", "192.168.1.1", "100.64.0.1", "0.0.0.0"):
            self.assert_rejected("http://preview.example.test/", {"preview.example.test": [address]})

    def test_one_bad_address_among_good_ones(self):
        self.assert_rejected("http://preview.example.test/", {"preview.example.test": [PUBLIC_IP, "10.0.0.5"]})

    def test_ipv6_special_addresses(self):
        for address in ("::1", "fe80::1", "fc00::1", "::ffff:127.0.0.1", "64:ff9b::7f00:1", "2002:7f00:1::"):
            self.assert_rejected("http://preview.example.test/", {"preview.example.test": [address]})

    def test_public_ipv6_is_accepted(self):
        target = self.check("http://preview.example.test/", {"preview.example.test": ["2606:4700:4700::1111"]})
        self.assertEqual(target.ip, "2606:4700:4700::1111")

    def test_no_resolution(self):
        self.assert_rejected("http://preview.example.test/", {"preview.example.test": []})

    def test_empty_and_odd_input(self):
        for url in ("", "http://", "http:///path", "preview.example.test"):
            self.assert_rejected(url)


class FetchEndpointTests(Lab):
    def setUp(self):
        self.calls.clear()
        self.resolved.clear()
        self.resolved.update(RESOLVED)

    def post(self, url):
        return self.request("POST", "/fetch", user="alice", body={"url": url}, csrf=True)

    def test_allowed_url_is_fetched_from_the_checked_address(self):
        response, data = self.post("http://preview.example.test/doc")
        self.assertEqual(response.status, 200)
        self.assertEqual(data["preview"], "preview of preview.example.test")
        self.assertEqual([call.ip for call in self.calls], [PUBLIC_IP])

    def test_rejected_url_is_not_fetched(self):
        for url in ("http://169.254.169.254/", "http://127.0.0.1/", "file:///etc/passwd", "http://evil.example.test/"):
            response, _ = self.post(url)
            self.assertEqual(response.status, 400, url)
        self.assertEqual(self.calls, [])

    def test_rebinding_to_a_private_address_is_rejected(self):
        self.resolved["preview.example.test"] = ["10.1.2.3"]
        response, _ = self.post("http://preview.example.test/")
        self.assertEqual(response.status, 400)
        self.assertEqual(self.calls, [])

    def test_fetch_needs_a_token(self):
        response, _ = self.request("POST", "/fetch", user="alice", body={"url": "http://preview.example.test/"})
        self.assertEqual(response.status, 403)
        self.assertEqual(self.calls, [])


class RawFetchTests(unittest.TestCase):
    def test_raw_fetch_connects_to_the_given_address_and_sends_the_host(self):
        import http.server

        seen = {}

        class Local(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen["host"] = self.headers["Host"]
                seen["path"] = self.path
                self.send_response(200)
                self.send_header("Content-Length", "5")
                self.end_headers()
                self.wfile.write(b"hello")

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Local)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        target = notesapp.Target("http", "preview.example.test", server.server_address[1], "/x?y=1", "127.0.0.1")
        status, body = notesapp.raw_fetch(target)
        self.assertEqual((status, body), (200, "hello"))
        self.assertEqual(seen, {"host": "preview.example.test", "path": "/x?y=1"})


if __name__ == "__main__":
    unittest.main()
