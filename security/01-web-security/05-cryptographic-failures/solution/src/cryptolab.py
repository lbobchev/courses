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
        self.keys = {}
        for kid, key in keys.items():
            check_key(kid, key)
            self.keys[kid] = key
        if active not in self.keys:
            raise ValueError("active key id is not in the keyring")
        self.active = active

    def rotate(self, kid, key):
        check_key(kid, key)
        if kid in self.keys:
            raise ValueError("key id already exists")
        self.keys[kid] = key
        self.active = kid

    def retire(self, kid):
        if kid == self.active:
            raise ValueError("cannot retire the active key")
        self.keys.pop(kid, None)


def _mac(key, signing_input):
    return hmac.new(key, signing_input.encode("ascii"), hashlib.sha256).digest()


def sign_token(keyring, claims, now, ttl=900):
    payload = dict(claims)
    payload["iat"] = int(now)
    payload["exp"] = int(now) + int(ttl)
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    signing_input = f"v1.{keyring.active}.{b64url_encode(raw)}"
    tag = _mac(keyring.keys[keyring.active], signing_input)
    return f"{signing_input}.{b64url_encode(tag)}"


def verify_token(keyring, token, now, leeway=0):
    if not token.isascii():
        raise TokenError("format")
    parts = token.split(".")
    if len(parts) != 4:
        raise TokenError("format")
    version, kid, body, tag_text = parts
    if version != "v1":
        raise TokenError("version")
    key = keyring.keys.get(kid)
    if key is None:
        raise TokenError("unknown_key")
    try:
        tag = b64url_decode(tag_text)
    except ValueError:
        raise TokenError("format") from None
    if not hmac.compare_digest(tag, _mac(key, f"{version}.{kid}.{body}")):
        raise TokenError("signature")
    try:
        claims = json.loads(b64url_decode(body))
    except ValueError:
        raise TokenError("format") from None
    if not isinstance(claims, dict):
        raise TokenError("claims")
    exp, iat = claims.get("exp"), claims.get("iat")
    if type(exp) is not int or type(iat) is not int:
        raise TokenError("claims")
    if now - leeway >= exp:
        raise TokenError("expired")
    if iat - leeway > now:
        raise TokenError("claims")
    return claims


def hkdf_extract(salt, ikm):
    if not salt:
        salt = bytes(HASH_LEN)
    return hmac.new(salt, ikm, hashlib.sha256).digest()


def hkdf_expand(prk, info, length):
    if length < 0 or length > 255 * HASH_LEN:
        raise ValueError("bad output length")
    output = b""
    block = b""
    counter = 1
    while len(output) < length:
        block = hmac.new(prk, block + info + bytes([counter]), hashlib.sha256).digest()
        output += block
        counter += 1
    return output[:length]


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
    found = []
    if key in ("tls_min_version", "min_tls_version") and value.lower() in WEAK_TLS:
        found.append(Finding("W001", line, key, "TLS version is too old"))
    if key in ("cipher", "ciphers", "cipher_suites"):
        if WEAK_CIPHER_WORDS & {word.upper() for word in _words(value)}:
            found.append(Finding("W002", line, key, "weak cipher in the list"))
    if key in ("hash", "password_hash", "digest", "signature_hash", "mac"):
        if value.lower() in WEAK_HASHES:
            found.append(Finding("W003", line, key, "weak hash function"))
    if key in ("cipher", "cipher_mode", "mode", "algorithm"):
        if "ecb" in {word.lower() for word in _words(value)}:
            found.append(Finding("W004", line, key, "ECB mode shows patterns"))
    return found


def _key_rules(line, key, value):
    found = []
    if key in ("rsa_bits", "rsa_key_size", "rsa_key_bits") and value.isdigit():
        if int(value) < 2048:
            found.append(Finding("W005", line, key, "RSA key is shorter than 2048 bits"))
    if key == "aes_key_bits" and value.isdigit() and int(value) < 128:
        found.append(Finding("W005", line, key, "AES key is shorter than 128 bits"))
    if key in ("iv", "nonce", "static_iv", "static_nonce"):
        if value and value.lower() not in RANDOM_WORDS:
            found.append(Finding("W006", line, key, "fixed IV or nonce"))
    if key in ("verify_tls", "tls_verify", "verify_certificates", "ssl_verify", "verify_ssl"):
        if value.lower() in FALSE_WORDS:
            found.append(Finding("W007", line, key, "certificate check is off"))
    is_key_name = key in ("key", "secret", "secret_key") or key.endswith("_key")
    if is_key_name and not key.startswith("public") and value:
        if not value.startswith(SECRET_REFERENCES):
            found.append(Finding("W008", line, key, "key value is in the file"))
    if key == "pbkdf2_iterations" and value.isdigit():
        if int(value) < MIN_PBKDF2_ITERATIONS:
            found.append(Finding("W009", line, key, "too few PBKDF2 iterations"))
    if key in ("rng", "random_source", "prng") and value.lower() in BAD_RNG:
        found.append(Finding("W010", line, key, "random source is not secure"))
    return found


def audit_config(text):
    findings = []
    for line, key, value in parse_config(text):
        findings.extend(_tls_rules(line, key, value))
        findings.extend(_key_rules(line, key, value))
    return sorted(findings, key=lambda finding: (finding.line, finding.rule))


def client_context(modern=False):
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_3 if modern else ssl.TLSVersion.TLSv1_2
    return context
