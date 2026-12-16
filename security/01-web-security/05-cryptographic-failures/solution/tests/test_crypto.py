import json
import ssl
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cryptolab as cl

KEY_A = bytes(range(32))
KEY_B = bytes(range(100, 132))
NOW = 1_800_000_000


def ring():
    return cl.Keyring({"k1": KEY_A}, "k1")


def reason_of(call):
    try:
        call()
    except cl.TokenError as error:
        return error.reason
    return None


class KeyringTests(unittest.TestCase):
    def test_short_key_is_rejected(self):
        with self.assertRaises(ValueError):
            cl.Keyring({"k1": b"short"}, "k1")

    def test_bad_key_id_is_rejected(self):
        for kid in ("", "a.b", "a b", "x" * 33):
            with self.assertRaises(ValueError):
                cl.Keyring({kid: KEY_A}, kid)

    def test_active_key_must_exist(self):
        with self.assertRaises(ValueError):
            cl.Keyring({"k1": KEY_A}, "k2")

    def test_rotate_sets_the_new_key_active(self):
        keyring = ring()
        keyring.rotate("k2", KEY_B)
        self.assertEqual(keyring.active, "k2")
        self.assertEqual(set(keyring.keys), {"k1", "k2"})

    def test_rotate_rejects_reuse_of_an_id_and_short_keys(self):
        keyring = ring()
        with self.assertRaises(ValueError):
            keyring.rotate("k1", KEY_B)
        with self.assertRaises(ValueError):
            keyring.rotate("k2", b"short")
        self.assertEqual(keyring.active, "k1")

    def test_retire_removes_old_keys_but_not_the_active_key(self):
        keyring = ring()
        keyring.rotate("k2", KEY_B)
        keyring.retire("k1")
        self.assertEqual(set(keyring.keys), {"k2"})
        with self.assertRaises(ValueError):
            keyring.retire("k2")

    def test_generate_key_is_32_random_bytes(self):
        first, second = cl.generate_key(), cl.generate_key()
        self.assertEqual(len(first), 32)
        self.assertNotEqual(first, second)


class TokenTests(unittest.TestCase):
    def test_round_trip(self):
        keyring = ring()
        token = cl.sign_token(keyring, {"sub": "ann", "role": "user"}, NOW)
        claims = cl.verify_token(keyring, token, NOW + 10)
        self.assertEqual(claims["sub"], "ann")
        self.assertEqual(claims["exp"], NOW + 900)
        self.assertEqual(claims["iat"], NOW)

    def test_token_layout(self):
        token = cl.sign_token(ring(), {"sub": "ann"}, NOW)
        version, kid, body, tag = token.split(".")
        self.assertEqual((version, kid), ("v1", "k1"))
        self.assertNotIn("=", token)
        self.assertEqual(json.loads(cl.b64url_decode(body))["sub"], "ann")
        self.assertEqual(len(cl.b64url_decode(tag)), 32)

    def test_payload_change_is_detected(self):
        keyring = ring()
        version, kid, body, tag = cl.sign_token(keyring, {"sub": "ann", "admin": False}, NOW).split(".")
        forged = json.loads(cl.b64url_decode(body))
        forged["admin"] = True
        new_body = cl.b64url_encode(json.dumps(forged, separators=(",", ":"), sort_keys=True).encode())
        token = ".".join((version, kid, new_body, tag))
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, token, NOW)), "signature")

    def test_key_id_is_covered_by_the_tag(self):
        keyring = ring()
        keyring.rotate("k2", KEY_B)
        version, _kid, body, tag = cl.sign_token(keyring, {"sub": "ann"}, NOW).split(".")
        token = ".".join((version, "k1", body, tag))
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, token, NOW)), "signature")

    def test_changed_tag_and_short_tag(self):
        keyring = ring()
        token = cl.sign_token(keyring, {"sub": "ann"}, NOW)
        flipped = token[:-2] + ("AA" if not token.endswith("AA") else "BB")
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, flipped, NOW)), "signature")
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, token[:-8], NOW)), "signature")

    def test_expiry_boundary_and_leeway(self):
        keyring = ring()
        token = cl.sign_token(keyring, {"sub": "ann"}, NOW, ttl=60)
        self.assertEqual(cl.verify_token(keyring, token, NOW + 59)["sub"], "ann")
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, token, NOW + 60)), "expired")
        self.assertEqual(cl.verify_token(keyring, token, NOW + 65, leeway=10)["sub"], "ann")

    def test_token_from_the_future_is_refused(self):
        keyring = ring()
        token = cl.sign_token(keyring, {"sub": "ann"}, NOW + 1000)
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, token, NOW)), "claims")

    def test_unknown_key_and_unknown_version(self):
        keyring = ring()
        version, _kid, body, tag = cl.sign_token(keyring, {}, NOW).split(".")
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, f"{version}.zz.{body}.{tag}", NOW)), "unknown_key")
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, f"v2.k1.{body}.{tag}", NOW)), "version")

    def test_malformed_input(self):
        keyring = ring()
        for bad in ("", "a.b.c", "v1.k1.x.y.z", "v1.k1.!!.!!", "v1.k1.e30.é", "none"):
            self.assertIn(reason_of(lambda: cl.verify_token(keyring, bad, NOW)), ("format", "version"), bad)

    def test_signed_non_object_payload_is_refused(self):
        keyring = ring()
        body = cl.b64url_encode(b"[1,2]")
        signing_input = f"v1.k1.{body}"
        tag = cl.b64url_encode(cl._mac(keyring.keys["k1"], signing_input))
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, f"{signing_input}.{tag}", NOW)), "claims")

    def test_rotation_keeps_old_tokens_valid_until_retired(self):
        keyring = ring()
        old = cl.sign_token(keyring, {"sub": "ann"}, NOW)
        keyring.rotate("k2", KEY_B)
        new = cl.sign_token(keyring, {"sub": "ann"}, NOW)
        self.assertTrue(new.startswith("v1.k2."))
        self.assertEqual(cl.verify_token(keyring, old, NOW)["sub"], "ann")
        self.assertEqual(cl.verify_token(keyring, new, NOW)["sub"], "ann")
        keyring.retire("k1")
        self.assertEqual(reason_of(lambda: cl.verify_token(keyring, old, NOW)), "unknown_key")

    def test_tag_check_uses_constant_time_compare(self):
        keyring = ring()
        token = cl.sign_token(keyring, {"sub": "ann"}, NOW)
        with mock.patch.object(cl.hmac, "compare_digest", wraps=cl.hmac.compare_digest) as spy:
            cl.verify_token(keyring, token, NOW)
        self.assertEqual(spy.call_count, 1)


class HkdfTests(unittest.TestCase):
    IKM = bytes([0x0B]) * 22

    def test_rfc_5869_case_1(self):
        salt = bytes(range(13))
        info = bytes(range(0xF0, 0xFA))
        prk = cl.hkdf_extract(salt, self.IKM)
        self.assertEqual(prk.hex(), "077709362c2e32df0ddc3f0dc47bba6390b6c73bb50f9c3122ec844ad7c2b3e5")
        okm = cl.hkdf_expand(prk, info, 42)
        self.assertEqual(
            okm.hex(),
            "3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865",
        )
        self.assertEqual(cl.hkdf(self.IKM, salt, info, 42), okm)

    def test_rfc_5869_case_3_empty_salt_and_info(self):
        prk = cl.hkdf_extract(b"", self.IKM)
        self.assertEqual(prk.hex(), "19ef24a32c717b167f33a91d6f648bdf96596776afdb6377ac434c1c293ccb04")
        okm = cl.hkdf_expand(prk, b"", 42)
        self.assertEqual(
            okm.hex(),
            "8da4e775a563c18f715f802a063c5a31b8a11f5c5ee1879ec3454e5f3c738d2d9d201395faa4b61a96c8",
        )

    def test_output_lengths(self):
        prk = cl.hkdf_extract(b"salt", self.IKM)
        self.assertEqual(cl.hkdf_expand(prk, b"x", 0), b"")
        self.assertEqual(len(cl.hkdf_expand(prk, b"x", 255 * 32)), 255 * 32)
        self.assertEqual(cl.hkdf_expand(prk, b"x", 70)[:32], cl.hkdf_expand(prk, b"x", 32))

    def test_output_too_long_or_negative(self):
        prk = cl.hkdf_extract(b"salt", self.IKM)
        for length in (255 * 32 + 1, -1):
            with self.assertRaises(ValueError):
                cl.hkdf_expand(prk, b"", length)

    def test_info_separates_keys(self):
        prk = cl.hkdf_extract(b"salt", self.IKM)
        self.assertNotEqual(cl.hkdf_expand(prk, b"enc", 32), cl.hkdf_expand(prk, b"mac", 32))


CLEAN = """
# sample service settings
[crypto]
tls_min_version = TLSv1.2
ciphers = ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-CHACHA20-POLY1305
password_hash = scrypt
cipher_mode = gcm
rsa_bits = 3072
aes_key_bits = 256
iv = random
verify_tls = true
signing_key = env:APP_SIGNING_KEY
public_key = file:/etc/app/public.pem
pbkdf2_iterations = 600000
rng = os.urandom
"""


def rules(text):
    return [(finding.rule, finding.line) for finding in cl.audit_config(text)]


class AuditTests(unittest.TestCase):
    def test_clean_file_has_no_findings(self):
        self.assertEqual(cl.audit_config(CLEAN), [])

    def test_comments_and_sections_are_ignored(self):
        self.assertEqual(cl.audit_config("# md5 = bad\n; hash = md5\n[hash = md5]\n"), [])

    def test_w001_old_tls_versions(self):
        for value in ("SSLv3", "TLSv1", "TLSv1.0", "TLSv1.1"):
            self.assertEqual(rules(f"tls_min_version = {value}"), [("W001", 1)], value)

    def test_w002_weak_ciphers(self):
        for value in ("RC4-SHA", "DES-CBC3-SHA", "TLS_RSA_WITH_3DES_EDE_CBC_SHA", "NULL-SHA", "EXP-EXPORT-RC4", "ADH-AES128-MD5"):
            self.assertEqual([r for r, _ in rules(f"ciphers = {value}")], ["W002"], value)

    def test_w003_weak_hash(self):
        self.assertEqual(rules("password_hash = md5\nhash = SHA-1\nhash = sha256"), [("W003", 1), ("W003", 2)])

    def test_w004_ecb(self):
        self.assertEqual(rules("cipher_mode = ECB"), [("W004", 1)])
        self.assertEqual(rules("cipher = aes-128-ecb"), [("W004", 1)])

    def test_w005_short_keys(self):
        self.assertEqual(rules("rsa_bits = 1024\naes_key_bits = 64\nrsa_bits = 2048"), [("W005", 1), ("W005", 2)])

    def test_w006_fixed_iv_or_nonce(self):
        self.assertEqual(rules("iv = 000000000000\nnonce = random\nnonce = 1234"), [("W006", 1), ("W006", 3)])

    def test_w007_certificate_check_off(self):
        for value in ("false", "off", "No", "0"):
            self.assertEqual(rules(f"verify_tls = {value}"), [("W007", 1)], value)

    def test_w008_key_in_file(self):
        text = "secret_key = demo-secret-value\nhmac_key = ${HMAC_KEY}\nkey = file:/run/key\napi_key = vault:app/api"
        self.assertEqual(rules(text), [("W008", 1)])

    def test_w009_pbkdf2_iterations(self):
        self.assertEqual(rules("pbkdf2_iterations = 10000"), [("W009", 1)])
        self.assertEqual(rules("pbkdf2_iterations = 600000"), [])

    def test_w010_random_source(self):
        self.assertEqual(rules("rng = Math.random\nprng = mt19937\nrng = os.urandom"), [("W010", 1), ("W010", 2)])

    def test_findings_are_sorted_and_carry_details(self):
        findings = cl.audit_config("verify_tls = false\ntls_min_version = tlsv1\n")
        self.assertEqual([f.line for f in findings], [1, 2])
        self.assertEqual(findings[0].key, "verify_tls")
        self.assertTrue(findings[0].message)

    def test_keys_are_case_insensitive(self):
        self.assertEqual(rules("TLS_MIN_VERSION = TLSv1.0"), [("W001", 1)])


class TlsContextTests(unittest.TestCase):
    def test_default_client_context_checks_certificates_and_names(self):
        context = cl.client_context()
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)

    def test_modern_profile_needs_tls_13(self):
        context = cl.client_context(modern=True)
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_compression_is_off(self):
        self.assertTrue(cl.client_context().options & ssl.OP_NO_COMPRESSION)


if __name__ == "__main__":
    unittest.main()
