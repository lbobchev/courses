import base64
import hashlib
import hmac
import http.client
import json
import threading
import unittest

import guards
from api import Api
from server import make_server

KEY = b"0123456789abcdef0123456789abcdef"
ISS = "https://id.example.test"
AUD = "accounts-api"
NOW = 1_800_000_000


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def forge(header, claims, key=KEY, signature=None):
    head = b64(json.dumps(header).encode())
    body = b64(json.dumps(claims).encode())
    sig = signature if signature is not None else b64(hmac.new(key, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return f"{head}.{body}.{sig}"


def claims(**changes):
    base = {"iss": ISS, "aud": AUD, "sub": "u1", "exp": NOW + 600}
    base.update(changes)
    return base


HEADER = {"alg": "HS256", "typ": "at+jwt"}


def token(**changes):
    return forge(HEADER, claims(**changes))


def verify(tok, **kw):
    args = dict(key=KEY, issuer=ISS, audience=AUD, now=NOW)
    args.update(kw)
    return guards.verify_jwt(tok, **args)


class JwtTest(unittest.TestCase):
    def test_valid_token(self):
        self.assertEqual(verify(token())["sub"], "u1")

    def test_issue_and_verify_round_trip(self):
        self.assertEqual(verify(guards.issue_jwt(claims(), KEY))["sub"], "u1")

    def test_alg_none_is_rejected(self):
        tok = forge({"alg": "none", "typ": "at+jwt"}, claims(), signature="")
        with self.assertRaises(guards.JwtError):
            verify(tok)

    def test_other_algorithms_are_rejected(self):
        for alg in ("HS512", "RS256", "hs256", None, 5):
            with self.subTest(alg=alg), self.assertRaises(guards.JwtError):
                verify(forge({"alg": alg, "typ": "at+jwt"}, claims()))

    def test_wrong_type_is_rejected(self):
        for typ in ("JWT", None, "id+jwt"):
            with self.subTest(typ=typ), self.assertRaises(guards.JwtError):
                verify(forge({"alg": "HS256", "typ": typ}, claims()))

    def test_dangerous_header_parameters(self):
        for name in ("jku", "jwk", "x5u", "x5c", "crit", "zip"):
            header = dict(HEADER)
            header[name] = "x"
            with self.subTest(name=name), self.assertRaises(guards.JwtError):
                verify(forge(header, claims()))

    def test_wrong_key_and_tampered_claims(self):
        with self.assertRaises(guards.JwtError):
            verify(forge(HEADER, claims(), key=b"z" * 32))
        head, body, sig = token().split(".")
        evil = b64(json.dumps(claims(sub="a1")).encode())
        with self.assertRaises(guards.JwtError):
            verify(f"{head}.{evil}.{sig}")

    def test_expiry(self):
        with self.assertRaises(guards.JwtError):
            verify(token(exp=NOW))
        with self.assertRaises(guards.JwtError):
            verify(token(exp=NOW - 1))
        verify(token(exp=NOW - 1), leeway=5)

    def test_exp_is_required_and_numeric(self):
        for value in ("soon", None, True, [1]):
            with self.subTest(value=value), self.assertRaises(guards.JwtError):
                verify(token(exp=value))
        missing = claims()
        del missing["exp"]
        with self.assertRaises(guards.JwtError):
            verify(forge(HEADER, missing))

    def test_non_finite_numbers(self):
        head = b64(json.dumps(HEADER).encode())
        body = b64(b'{"iss":"%s","aud":"%s","sub":"u1","exp":Infinity}' % (ISS.encode(), AUD.encode()))
        sig = b64(hmac.new(KEY, f"{head}.{body}".encode(), hashlib.sha256).digest())
        with self.assertRaises(guards.JwtError):
            verify(f"{head}.{body}.{sig}")

    def test_not_before(self):
        with self.assertRaises(guards.JwtError):
            verify(token(nbf=NOW + 60))
        verify(token(nbf=NOW - 1))

    def test_issuer_must_match_exactly(self):
        for iss in ("https://id.example.test/", "https://evil.example.test", None, ["x"]):
            with self.subTest(iss=iss), self.assertRaises(guards.JwtError):
                verify(token(iss=iss))

    def test_audience(self):
        verify(token(aud=["other", AUD]))
        for aud in ("other", ["other"], None, 5, {"x": AUD}):
            with self.subTest(aud=aud), self.assertRaises(guards.JwtError):
                verify(token(aud=aud))

    def test_subject_is_required(self):
        for sub in ("", None, 5):
            with self.subTest(sub=sub), self.assertRaises(guards.JwtError):
                verify(token(sub=sub))

    def test_malformed_tokens(self):
        for tok in ("", "a.b", "a.b.c.d", "!!.!!.!!", token() + "=", None, 5, "x" * 5000):
            with self.subTest(tok=str(tok)[:12]), self.assertRaises(guards.JwtError):
                verify(tok)

    def test_signature_with_wrong_encoding(self):
        head, body, sig = token().split(".")
        with self.assertRaises(guards.JwtError):
            verify(f"{head}.{body}.{sig}!")

    def test_short_key_is_a_programming_error(self):
        with self.assertRaises(ValueError):
            verify(token(), key=b"short")


class TokenBucketTest(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.bucket = guards.TokenBucket(capacity=3, refill_per_second=1.0, clock=lambda: self.now)

    def test_burst_then_block(self):
        results = [self.bucket.allow("c")[0] for _ in range(4)]
        self.assertEqual(results, [True, True, True, False])

    def test_retry_after(self):
        for _ in range(3):
            self.bucket.allow("c")
        allowed, retry = self.bucket.allow("c")
        self.assertFalse(allowed)
        self.assertAlmostEqual(retry, 1.0)

    def test_refill_over_time(self):
        for _ in range(3):
            self.bucket.allow("c")
        self.now += 2
        self.assertTrue(self.bucket.allow("c")[0])
        self.assertTrue(self.bucket.allow("c")[0])
        self.assertFalse(self.bucket.allow("c")[0])

    def test_capacity_is_a_ceiling(self):
        self.now += 1000
        self.assertEqual([self.bucket.allow("c")[0] for _ in range(4)], [True, True, True, False])

    def test_keys_are_independent(self):
        for _ in range(3):
            self.bucket.allow("a")
        self.assertFalse(self.bucket.allow("a")[0])
        self.assertTrue(self.bucket.allow("b")[0])

    def test_cost(self):
        self.assertTrue(self.bucket.allow("c", cost=3)[0])
        self.assertFalse(self.bucket.allow("c", cost=1)[0])
        with self.assertRaises(ValueError):
            self.bucket.allow("c", cost=4)

    def test_memory_is_bounded(self):
        small = guards.TokenBucket(capacity=1, refill_per_second=1.0, clock=lambda: 0.0, max_keys=5)
        for i in range(50):
            small.allow(f"client-{i}")
        self.assertLessEqual(len(small.buckets), 5)


class PageTest(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(guards.parse_page({}), (20, 0))

    def test_values(self):
        self.assertEqual(guards.parse_page({"limit": "50", "offset": "100"}), (50, 100))
        self.assertEqual(guards.parse_page({"limit": "100"}), (100, 0))

    def test_limits_are_enforced(self):
        bad = [{"limit": "0"}, {"limit": "101"}, {"limit": "-1"}, {"limit": "abc"}, {"limit": ""}, {"limit": "1.5"},
               {"limit": "٣"}, {"limit": "9" * 30}, {"offset": "-1"}, {"offset": "100001"}, {"offset": " 1"}]
        for query in bad:
            with self.subTest(query=query), self.assertRaises(guards.ApiError) as ctx:
                guards.parse_page(query)
            self.assertEqual(ctx.exception.status, 400)

    def test_custom_maximum(self):
        self.assertEqual(guards.parse_page({"limit": "5"}, default=2, maximum=5), (5, 0))
        with self.assertRaises(guards.ApiError):
            guards.parse_page({"limit": "6"}, default=2, maximum=5)


class ProfileTest(unittest.TestCase):
    def test_allowed_properties(self):
        self.assertEqual(
            guards.apply_profile_update({"display_name": "Ann", "email": "ann@example.test"}),
            {"display_name": "Ann", "email": "ann@example.test"},
        )

    def test_mass_assignment_is_rejected(self):
        for name in ("role", "plan", "id", "password_hash", "internal_notes", "is_admin"):
            with self.subTest(name=name), self.assertRaises(guards.ApiError) as ctx:
                guards.apply_profile_update({"display_name": "Ann", name: "x"})
            self.assertEqual(ctx.exception.status, 400)

    def test_value_checks(self):
        bad = [{}, [], "x", {"display_name": ""}, {"display_name": "x" * 81}, {"display_name": 5},
               {"display_name": "a\nb"}, {"email": "nope"}, {"email": "a@b"}, {"email": "a b@c.de"},
               {"email": "x" * 121 + "@e.test"}, {"email": None}]
        for body in bad:
            with self.subTest(body=body), self.assertRaises(guards.ApiError):
                guards.apply_profile_update(body)

    def test_view_hides_internal_properties(self):
        account = Api(KEY).accounts["u1"]
        view = guards.account_view(account, False)
        self.assertEqual(set(view), {"id", "display_name", "email", "plan"})

    def test_admin_view_adds_role_only(self):
        account = Api(KEY).accounts["u1"]
        self.assertEqual(set(guards.account_view(account, True)), {"id", "display_name", "email", "plan", "role"})


class AuthorizeTest(unittest.TestCase):
    def setUp(self):
        self.accounts = Api(KEY).accounts

    def test_owner_and_admin_can_read(self):
        guards.authorize(self.accounts, "u1", "read", "u1")
        guards.authorize(self.accounts, "a1", "read", "u1")

    def test_other_user_gets_404(self):
        with self.assertRaises(guards.ApiError) as ctx:
            guards.authorize(self.accounts, "u1", "read", "u2")
        self.assertEqual(ctx.exception.status, 404)

    def test_missing_account_is_404_for_admin_too(self):
        with self.assertRaises(guards.ApiError) as ctx:
            guards.authorize(self.accounts, "a1", "read", "nobody")
        self.assertEqual(ctx.exception.status, 404)

    def test_function_level_checks(self):
        for action in ("list", "delete"):
            with self.subTest(action=action), self.assertRaises(guards.ApiError) as ctx:
                guards.authorize(self.accounts, "u1", action, "u1" if action == "delete" else None)
            self.assertEqual(ctx.exception.status, 403)
        guards.authorize(self.accounts, "a1", "list")
        guards.authorize(self.accounts, "a1", "delete", "u2")

    def test_unknown_subject_is_401(self):
        with self.assertRaises(guards.ApiError) as ctx:
            guards.authorize(self.accounts, "ghost", "read", "u1")
        self.assertEqual(ctx.exception.status, 401)


class InventoryTest(unittest.TestCase):
    def test_diff(self):
        documented = ["GET /accounts", "GET /accounts/{account_id}", "PATCH /accounts/{account_id}", "GET /health"]
        diff = guards.inventory_diff(Api(KEY).routes(), documented)
        self.assertEqual(diff["undocumented"], ["DELETE /accounts/{}"])
        self.assertEqual(diff["unimplemented"], ["GET /health"])

    def test_no_difference(self):
        api = Api(KEY)
        self.assertEqual(guards.inventory_diff(api.routes(), api.routes()), {"undocumented": [], "unimplemented": []})

    def test_method_case_and_parameter_names_do_not_matter(self):
        diff = guards.inventory_diff(["get /a/{x}"], ["GET /a/{y}"])
        self.assertEqual(diff, {"undocumented": [], "unimplemented": []})


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.api = Api(KEY)

    def call(self, method, target, sub="u1", body=None, headers=None, client="c1", **token_changes):
        hdrs = dict(headers or {})
        if sub is not None:
            hdrs["Authorization"] = "Bearer " + token(sub=sub, **token_changes)
        raw = b""
        if body is not None:
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            hdrs.setdefault("Content-Type", "application/json")
        return self.api.handle(method, target, hdrs, raw, client=client, now=NOW)

    def test_get_own_account(self):
        status, _, payload = self.call("GET", "/accounts/u1")
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"id": "u1", "display_name": "Alice", "email": "alice@example.test", "plan": "free"})

    def test_bola_other_users_account(self):
        status, _, payload = self.call("GET", "/accounts/u2")
        self.assertEqual((status, payload), (404, {"error": "not found"}))

    def test_bola_update_other_users_account(self):
        status, _, _ = self.call("PATCH", "/accounts/u2", body={"display_name": "Mallory"})
        self.assertEqual(status, 404)
        self.assertEqual(self.api.accounts["u2"]["display_name"], "Bob")

    def test_role_claim_in_token_is_ignored(self):
        status, _, _ = self.call("GET", "/accounts", role="admin")
        self.assertEqual(status, 403)

    def test_update_own_profile(self):
        status, _, payload = self.call("PATCH", "/accounts/u1", body={"display_name": "Ann"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["display_name"], "Ann")
        self.assertEqual(self.api.accounts["u1"]["display_name"], "Ann")

    def test_mass_assignment_changes_nothing(self):
        status, _, _ = self.call("PATCH", "/accounts/u1", body={"display_name": "Ann", "role": "admin", "plan": "pro"})
        self.assertEqual(status, 400)
        self.assertEqual(self.api.accounts["u1"]["role"], "user")
        self.assertEqual(self.api.accounts["u1"]["display_name"], "Alice")

    def test_content_type_size_and_json(self):
        self.assertEqual(self.call("PATCH", "/accounts/u1", body=b"{}", headers={"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.call("PATCH", "/accounts/u1", body=b"x" * 9000)[0], 413)
        self.assertEqual(self.call("PATCH", "/accounts/u1", body=b"{")[0], 400)

    def test_admin_list_with_paging(self):
        status, _, payload = self.call("GET", "/accounts?limit=2&offset=1", sub="a1")
        self.assertEqual(status, 200)
        self.assertEqual([i["id"] for i in payload["items"]], ["u1", "u2"])
        self.assertEqual(payload["total"], 3)
        self.assertNotIn("internal_notes", json.dumps(payload))
        self.assertNotIn("password_hash", json.dumps(payload))

    def test_paging_caps(self):
        self.assertEqual(self.call("GET", "/accounts?limit=101", sub="a1")[0], 400)
        self.assertEqual(self.call("GET", "/accounts?limit=5&limit=6", sub="a1")[0], 400)

    def test_list_and_delete_need_admin(self):
        self.assertEqual(self.call("GET", "/accounts")[0], 403)
        self.assertEqual(self.call("DELETE", "/accounts/u1")[0], 403)
        self.assertIn("u1", self.api.accounts)

    def test_admin_delete(self):
        status, _, payload = self.call("DELETE", "/accounts/u2", sub="a1")
        self.assertEqual((status, payload), (200, {"deleted": "u2"}))
        self.assertNotIn("u2", self.api.accounts)

    def test_authentication_failures_are_401(self):
        self.assertEqual(self.api.handle("GET", "/accounts/u1", {}, b"", now=NOW)[0], 401)
        status, headers, payload = self.api.handle("GET", "/accounts/u1", {"Authorization": "Bearer abc"}, b"", now=NOW)
        self.assertEqual(status, 401)
        self.assertEqual(headers["WWW-Authenticate"], "Bearer")
        self.assertEqual(payload, {"error": "unauthorized"})
        self.assertEqual(self.call("GET", "/accounts/u1", exp=NOW - 1)[0], 401)
        self.assertEqual(self.call("GET", "/accounts/u1", aud="other")[0], 401)
        self.assertEqual(self.call("GET", "/accounts/u1", sub="ghost")[0], 401)

    def test_unknown_route_and_method(self):
        self.assertEqual(self.call("GET", "/nope")[0], 404)
        status, headers, _ = self.call("PUT", "/accounts/u1")
        self.assertEqual(status, 405)
        self.assertEqual(headers["Allow"], "DELETE, GET, PATCH")

    def test_rate_limit(self):
        api = Api(KEY, limiter=guards.TokenBucket(capacity=2, refill_per_second=0.5, clock=lambda: 0.0))
        hdrs = {"Authorization": "Bearer " + token()}
        codes = [api.handle("GET", "/accounts/u1", hdrs, b"", client="c1", now=NOW)[0] for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])
        status, headers, _ = api.handle("GET", "/accounts/u1", hdrs, b"", client="c1", now=NOW)
        self.assertEqual(headers["Retry-After"], "2")
        self.assertEqual(api.handle("GET", "/accounts/u1", hdrs, b"", client="c2", now=NOW)[0], 200)

    def test_unexpected_error_is_generic(self):
        self.api.accounts["u1"] = {"id": "u1"}
        status, _, payload = self.call("GET", "/accounts/u1")
        self.assertEqual((status, payload), (500, {"error": "internal error"}))


class ServerTest(unittest.TestCase):
    def test_get_over_loopback(self):
        api = Api(KEY)
        httpd = make_server(api)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = httpd.server_address
            self.assertEqual(host, "127.0.0.1")
            conn = http.client.HTTPConnection(host, port, timeout=5)
            conn.request("GET", "/accounts/u1", headers={"Authorization": "Bearer " + token(exp=4_000_000_000)})
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.read())["id"], "u1")
            conn.request("GET", "/accounts/u1")
            response = conn.getresponse()
            self.assertEqual(response.status, 401)
            self.assertEqual(response.getheader("WWW-Authenticate"), "Bearer")
            response.read()
            conn.close()
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(5)


if __name__ == "__main__":
    unittest.main()
