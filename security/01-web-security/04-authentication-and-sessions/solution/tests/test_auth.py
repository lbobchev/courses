import hashlib
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import authsvc

FAST = authsvc.ScryptParams(n=2**10)
RFC_SECRET = b"12345678901234567890"
RFC_VECTORS = [
    (59, "94287082"),
    (1111111109, "07081804"),
    (1111111111, "14050471"),
    (1234567890, "89005924"),
    (2000000000, "69279037"),
    (20000000000, "65353130"),
]
GOOD = "correct horse battery staple"


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class PasswordHashTests(unittest.TestCase):
    def test_default_parameters_follow_the_owasp_cheat_sheet(self):
        params = authsvc.DEFAULT_PARAMS
        self.assertEqual((params.n, params.r, params.p), (2**17, 8, 1))

    def test_hash_format_and_default_cost(self):
        stored = authsvc.hash_password("sample-password")
        self.assertTrue(stored.startswith("scrypt$131072$8$1$"))
        self.assertTrue(authsvc.verify_password(stored, "sample-password"))

    def test_same_password_gets_different_salts(self):
        first = authsvc.hash_password(GOOD, FAST)
        second = authsvc.hash_password(GOOD, FAST)
        self.assertNotEqual(first, second)

    def test_hash_does_not_contain_the_password(self):
        self.assertNotIn(GOOD, authsvc.hash_password(GOOD, FAST))

    def test_verify_accepts_right_and_rejects_wrong(self):
        stored = authsvc.hash_password(GOOD, FAST)
        self.assertTrue(authsvc.verify_password(stored, GOOD))
        self.assertFalse(authsvc.verify_password(stored, GOOD + "x"))
        self.assertFalse(authsvc.verify_password(stored, ""))

    def test_verify_uses_constant_time_compare(self):
        stored = authsvc.hash_password(GOOD, FAST)
        with mock.patch.object(authsvc.hmac, "compare_digest", wraps=authsvc.hmac.compare_digest) as spy:
            authsvc.verify_password(stored, GOOD)
        self.assertEqual(spy.call_count, 1)

    def test_malformed_hash_is_a_failed_login_not_an_error(self):
        for bad in ("", "scrypt$x", "md5$1$2$3$AAAA$AAAA", "scrypt$1024$8$1$!!$!!"):
            self.assertFalse(authsvc.verify_password(bad, GOOD))

    def test_unicode_forms_match_after_nfc(self):
        composed = "café au lait 123"
        decomposed = "café au lait 123"
        stored = authsvc.hash_password(composed, FAST)
        self.assertTrue(authsvc.verify_password(stored, decomposed))

    def test_needs_rehash_when_cost_changes(self):
        stored = authsvc.hash_password(GOOD, FAST)
        self.assertFalse(authsvc.needs_rehash(stored, FAST))
        self.assertTrue(authsvc.needs_rehash(stored, authsvc.ScryptParams(n=2**11)))


class PolicyTests(unittest.TestCase):
    def problems(self, password, username="ann", mfa=False, blocklist=frozenset()):
        return authsvc.check_password(password, username, blocklist, mfa=mfa)

    def test_minimum_length_depends_on_mfa(self):
        self.assertIn("too_short", self.problems("abcdefghijklmn"))
        self.assertEqual(self.problems("abcdefghijklmno"), [])
        self.assertIn("too_short", self.problems("abcdefg", mfa=True))
        self.assertEqual(self.problems("abcdefgh", mfa=True), [])

    def test_no_composition_rules(self):
        self.assertEqual(self.problems("all lowercase words only here"), [])

    def test_long_passphrase_is_accepted(self):
        self.assertEqual(self.problems("word " * 20), [])

    def test_very_long_input_is_rejected(self):
        self.assertIn("too_long", self.problems("a" * 300))

    def test_blocklist_is_case_insensitive(self):
        blocklist = frozenset({"passwordpassword1"})
        self.assertIn("blocklisted", self.problems("PasswordPassword1", blocklist=blocklist))

    def test_username_inside_password_is_rejected(self):
        self.assertIn("contains_username", self.problems("my-ANN-is-long-enough"))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.store = authsvc.SessionStore(self.clock, idle=100, absolute=1000)

    def test_session_ids_are_long_and_unique(self):
        ids = {self.store.create("ann") for _ in range(50)}
        self.assertEqual(len(ids), 50)
        self.assertTrue(all(len(sid) >= 43 for sid in ids))

    def test_server_does_not_keep_the_raw_id(self):
        sid = self.store.create("ann")
        self.assertNotIn(sid, self.store._records)
        self.assertIn(hashlib.sha256(sid.encode()).hexdigest(), self.store._records)

    def test_get_returns_user_and_unknown_is_none(self):
        sid = self.store.create("ann")
        self.assertEqual(self.store.get(sid), "ann")
        self.assertIsNone(self.store.get("unknown"))

    def test_idle_timeout(self):
        sid = self.store.create("ann")
        self.clock.advance(99)
        self.assertEqual(self.store.get(sid), "ann")
        self.clock.advance(100)
        self.assertIsNone(self.store.get(sid))

    def test_absolute_timeout_even_when_active(self):
        sid = self.store.create("ann")
        for _ in range(12):
            self.clock.advance(90)
            self.store.get(sid)
        self.assertIsNone(self.store.get(sid))

    def test_rotate_gives_new_id_and_kills_old_id(self):
        old = self.store.create("ann")
        new = self.store.rotate(old)
        self.assertNotEqual(old, new)
        self.assertIsNone(self.store.get(old))
        self.assertEqual(self.store.get(new), "ann")

    def test_rotate_keeps_the_absolute_deadline(self):
        store = authsvc.SessionStore(self.clock, idle=5000, absolute=1000)
        old = store.create("ann")
        self.clock.advance(900)
        new = store.rotate(old)
        self.assertEqual(store.get(new), "ann")
        self.clock.advance(100)
        self.assertIsNone(store.get(new))

    def test_rotate_of_unknown_id_is_none(self):
        self.assertIsNone(self.store.rotate("unknown"))

    def test_destroy_and_destroy_all(self):
        first = self.store.create("ann")
        second = self.store.create("ann")
        other = self.store.create("bob")
        self.store.destroy(first)
        self.assertIsNone(self.store.get(first))
        self.store.destroy_all("ann")
        self.assertIsNone(self.store.get(second))
        self.assertEqual(self.store.get(other), "bob")


class CookieTests(unittest.TestCase):
    def test_cookie_attributes(self):
        header = authsvc.session_cookie("abc", max_age=600)
        parts = [part.strip() for part in header.split(";")]
        self.assertEqual(parts[0], "__Host-sid=abc")
        for needed in ("Secure", "HttpOnly", "SameSite=Lax", "Path=/", "Max-Age=600"):
            self.assertIn(needed, parts)
        self.assertFalse(any(part.lower().startswith("domain") for part in parts))

    def test_clear_cookie_expires_it(self):
        header = authsvc.clear_cookie()
        self.assertIn("Max-Age=0", header)
        self.assertTrue(header.startswith("__Host-sid=;"))


class ThrottleTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.throttle = authsvc.LoginThrottle(self.clock, free=3, base=1.0, cap=8.0)

    def fail(self, name="ann"):
        self.throttle.failure(name)

    def test_first_failures_are_free(self):
        for _ in range(3):
            self.fail()
        self.assertEqual(self.throttle.retry_after("ann"), 0.0)

    def test_delay_doubles_and_is_capped(self):
        delays = []
        for _ in range(8):
            self.fail()
            delays.append(self.throttle.retry_after("ann"))
            self.clock.advance(self.throttle.retry_after("ann"))
        self.assertEqual(delays, [0.0, 0.0, 0.0, 1.0, 2.0, 4.0, 8.0, 8.0])

    def test_delay_ends_with_time(self):
        for _ in range(4):
            self.fail()
        self.clock.advance(1.0)
        self.assertEqual(self.throttle.retry_after("ann"), 0.0)

    def test_success_resets_and_users_are_separate(self):
        for _ in range(5):
            self.fail()
        self.assertEqual(self.throttle.retry_after("bob"), 0.0)
        self.throttle.success("ann")
        self.assertEqual(self.throttle.retry_after("ann"), 0.0)
        self.fail()
        self.assertEqual(self.throttle.retry_after("ann"), 0.0)

    def test_user_name_case_is_ignored(self):
        for _ in range(4):
            self.fail("ANN")
        self.assertGreater(self.throttle.retry_after("ann"), 0.0)


class TotpTests(unittest.TestCase):
    def test_rfc_6238_sha1_vectors(self):
        for unix_time, expected in RFC_VECTORS:
            self.assertEqual(authsvc.totp(RFC_SECRET, unix_time, digits=8), expected)

    def test_rfc_4226_counter_vectors(self):
        expected = ["755224", "287082", "359152", "969429", "338314"]
        got = [authsvc.hotp(RFC_SECRET, counter) for counter in range(5)]
        self.assertEqual(got, expected)

    def test_six_digit_code_keeps_leading_zeros(self):
        self.assertEqual(authsvc.totp(RFC_SECRET, 1111111109), "081804")

    def test_verify_accepts_current_and_adjacent_steps(self):
        now = 1234567890
        for shift in (-30, 0, 30):
            code = authsvc.totp(RFC_SECRET, now + shift)
            self.assertIsNotNone(authsvc.verify_totp(RFC_SECRET, code, now))

    def test_verify_rejects_outside_the_window(self):
        now = 1234567890
        old = authsvc.totp(RFC_SECRET, now - 90)
        self.assertIsNone(authsvc.verify_totp(RFC_SECRET, old, now))

    def test_verify_rejects_wrong_and_malformed_codes(self):
        for bad in ("", "12345", "abcdef", "0000000", "éééééé"):
            self.assertIsNone(authsvc.verify_totp(RFC_SECRET, bad, 1234567890))

    def test_verify_rejects_replay_of_a_used_step(self):
        now = 1234567890
        code = authsvc.totp(RFC_SECRET, now)
        step = authsvc.verify_totp(RFC_SECRET, code, now)
        self.assertEqual(step, now // 30)
        self.assertIsNone(authsvc.verify_totp(RFC_SECRET, code, now, last_step=step))
        newer = authsvc.totp(RFC_SECRET, now + 30)
        self.assertEqual(authsvc.verify_totp(RFC_SECRET, newer, now + 30, last_step=step), step + 1)


class LoginTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.service = authsvc.AuthService(self.clock, FAST)
        self.service.register("ann", GOOD)

    def test_good_login_sets_a_session_and_cookie(self):
        result = self.service.login("ann", GOOD)
        self.assertTrue(result.ok)
        self.assertEqual(self.service.sessions.get(result.sid), "ann")
        self.assertIn("HttpOnly", result.cookie)

    def test_unknown_user_and_wrong_password_look_the_same(self):
        unknown = self.service.login("nobody", "whatever password")
        wrong = self.service.login("ann", "whatever password")
        self.assertEqual((unknown.ok, unknown.error), (wrong.ok, wrong.error))
        self.assertEqual(wrong.error, "invalid_credentials")

    def test_unknown_user_still_costs_one_hash_verification(self):
        with mock.patch.object(authsvc, "verify_password", wraps=authsvc.verify_password) as spy:
            self.service.login("nobody", "whatever password")
        self.assertEqual(spy.call_count, 1)

    def test_login_rotates_a_presented_session_id(self):
        planted = self.service.sessions.create("anonymous")
        result = self.service.login("ann", GOOD, presented_sid=planted)
        self.assertNotEqual(result.sid, planted)
        self.assertIsNone(self.service.sessions.get(planted))

    def test_lockout_with_backoff_and_recovery(self):
        for _ in range(4):
            self.service.login("ann", "bad guess")
        locked = self.service.login("ann", GOOD)
        self.assertFalse(locked.ok)
        self.assertEqual(locked.error, "locked")
        self.assertGreater(locked.retry_after, 0)
        self.clock.advance(locked.retry_after)
        self.assertTrue(self.service.login("ann", GOOD).ok)

    def test_lockout_also_covers_unknown_names(self):
        for _ in range(4):
            self.service.login("nobody", "bad guess")
        self.assertEqual(self.service.login("nobody", "bad guess").error, "locked")

    def test_register_enforces_the_policy(self):
        with self.assertRaises(ValueError):
            self.service.register("bob", "short")

    def test_login_upgrades_an_old_hash(self):
        old = authsvc.hash_password(GOOD, authsvc.ScryptParams(n=2**9))
        self.service.users["ann"].password_hash = old
        self.assertTrue(self.service.login("ann", GOOD).ok)
        self.assertFalse(authsvc.needs_rehash(self.service.users["ann"].password_hash, FAST))


class MfaLoginTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.service = authsvc.AuthService(self.clock, FAST)
        self.service.register("ann", "eight888", totp_secret=RFC_SECRET)
        self.now = 1234567890

    def test_password_alone_is_not_enough(self):
        result = self.service.login("ann", "eight888", unix_time=self.now)
        self.assertEqual((result.ok, result.error), (False, "invalid_credentials"))

    def test_password_and_code_work_once(self):
        code = authsvc.totp(RFC_SECRET, self.now)
        first = self.service.login("ann", "eight888", code, unix_time=self.now)
        self.assertTrue(first.ok)
        again = self.service.login("ann", "eight888", code, unix_time=self.now)
        self.assertFalse(again.ok)

    def test_wrong_code_counts_as_a_failure(self):
        for _ in range(4):
            self.service.login("ann", "eight888", "000000", unix_time=self.now)
        self.assertEqual(self.service.login("ann", "eight888", "000000", unix_time=self.now).error, "locked")


if __name__ == "__main__":
    unittest.main()
