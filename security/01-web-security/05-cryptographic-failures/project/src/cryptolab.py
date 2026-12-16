import base64
import hashlib
import hmac
import json
import re
import secrets
import ssl
from dataclasses import dataclass

KEY_MIN_BYTES = 32
KID_RE = re.compile(r"[A-Za-z0-9_-]{1,32}")
B64URL_RE = re.compile(r"[A-Za-z0-9_-]*")
HASH_LEN = 32


class TokenError(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def b64url_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(text):
    if not B64URL_RE.fullmatch(text):
        raise ValueError("not base64url")
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def generate_key():
    return secrets.token_bytes(KEY_MIN_BYTES)


def check_key(kid, key):
    if not KID_RE.fullmatch(kid):
        raise ValueError("bad key id")
    if len(key) < KEY_MIN_BYTES:
        raise ValueError("key is too short")


class Keyring:
    def __init__(self, keys, active):
        # TODO(3): check every key with check_key, and make sure that active is in keys.
        self.keys = dict(keys)
        self.active = active

    def rotate(self, kid, key):
        # TODO(3): check the key, refuse an id that exists, keep the old keys, make kid active.
        self.keys = {kid: key}
        self.active = kid

    def retire(self, kid):
        # TODO(3): refuse to retire the active key, otherwise remove the key.
        self.keys.pop(kid, None)


def _mac(key, signing_input):
    return hmac.new(key, signing_input.encode("ascii"), hashlib.sha256).digest()


def sign_token(keyring, claims, now, ttl=900):
    # TODO(1): add iat and exp, encode as compact JSON, and sign "v1.<kid>.<body>" with _mac.
    raw = json.dumps(claims, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return f"v1.{keyring.active}.{b64url_encode(raw)}.{b64url_encode(hashlib.md5(raw).digest())}"


def verify_token(keyring, token, now, leeway=0):
    # TODO(2): split in 4 parts, find the key, compare the tag with hmac.compare_digest,
    # parse the claims, and check exp and iat. Raise TokenError with a short reason.
    body = token.split(".")[2]
    return json.loads(b64url_decode(body))


def hkdf_extract(salt, ikm):
    # TODO(4): PRK = HMAC-SHA-256(salt, ikm). An empty salt means HASH_LEN zero bytes.
    return hashlib.sha256(ikm).digest()


def hkdf_expand(prk, info, length):
    # TODO(5): T(i) = HMAC(prk, T(i-1) + info + counter byte). Limit the length to 255 * HASH_LEN.
    return prk[:length]


def hkdf(ikm, salt, info, length):
    return hkdf_expand(hkdf_extract(salt, ikm), info, length)


@dataclass(frozen=True)
class Finding:
    rule: str
    line: int
    key: str
    message: str


WEAK_TLS = {"ssl2", "ssl3", "sslv2", "sslv3", "tls1", "tls1.0", "tls1.1", "tlsv1", "tlsv1.0", "tlsv1.1"}
WEAK_CIPHER_WORDS = {"RC4", "3DES", "DES", "NULL", "EXPORT", "MD5", "ANON"}
WEAK_HASHES = {"md4", "md5", "sha1", "sha-1"}
FALSE_WORDS = {"false", "off", "no", "0", "none", "disabled"}
BAD_RNG = {"random", "math.random", "rand", "mt19937", "mersenne"}
SECRET_REFERENCES = ("env:", "file:", "vault:", "${")
RANDOM_WORDS = {"random", "generate", "auto"}
MIN_PBKDF2_ITERATIONS = 600_000


def parse_config(text):
    entries = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line[0] in "#;[" or "=" not in line:
            continue
        key, _, value = line.partition("=")
        entries.append((number, key.strip().lower(), value.strip().strip("\"'")))
    return entries


def _words(value):
    return [word for word in re.split(r"[^A-Za-z0-9]+", value) if word]


def _tls_rules(line, key, value):
    # TODO(6): W001 old TLS version, W002 weak cipher words, W003 weak hash, W004 ECB mode.
    found = []
    if key in ("tls_min_version", "min_tls_version") and value.lower() in WEAK_TLS:
        found.append(Finding("W001", line, key, "TLS version is too old"))
    return found


def _key_rules(line, key, value):
    # TODO(7): W005 short key, W006 fixed IV or nonce, W007 certificate check off,
    # W008 key in the file, W009 few PBKDF2 iterations, W010 insecure random source.
    return []


def audit_config(text):
    findings = []
    for line, key, value in parse_config(text):
        findings.extend(_tls_rules(line, key, value))
        findings.extend(_key_rules(line, key, value))
    return sorted(findings, key=lambda finding: (finding.line, finding.rule))


def client_context(modern=False):
    # TODO(8): start from ssl.create_default_context and set minimum_version (TLS 1.2, or 1.3 if modern).
    return ssl._create_unverified_context()
