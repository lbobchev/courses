import base64
import binascii
import hashlib
import hmac
import json
import math
import re
import time
from collections import OrderedDict

ALLOWED_ALG = "HS256"
TOKEN_TYPE = "at+jwt"
MIN_KEY_BYTES = 32
MAX_TOKEN_CHARS = 4096
FORBIDDEN_HEADERS = {"jku", "jwk", "x5u", "x5c", "crit", "zip"}
PROFILE_FIELDS = {"display_name", "email"}
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


class ApiError(Exception):
    def __init__(self, status, message, headers=None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.headers = headers or {}


class JwtError(Exception):
    pass


def b64url_encode(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def b64url_decode(part):
    if not re.fullmatch(r"[A-Za-z0-9_-]*", part):
        raise JwtError("bad encoding")
    try:
        return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))
    except (binascii.Error, ValueError):
        raise JwtError("bad encoding") from None


def reject_constant(name):
    raise ValueError(name)


def decode_json_part(part):
    try:
        value = json.loads(b64url_decode(part).decode("utf-8"), parse_constant=reject_constant)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise JwtError("bad json") from None
    if not isinstance(value, dict):
        raise JwtError("bad json")
    return value


def issue_jwt(claims, key):
    header = {"alg": ALLOWED_ALG, "typ": TOKEN_TYPE}
    head = b64url_encode(json.dumps(header, separators=(",", ":")).encode())
    body = b64url_encode(json.dumps(claims, separators=(",", ":")).encode())
    signature = hmac.new(key, f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{b64url_encode(signature)}"


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def verify_jwt(token, key, issuer, audience, now, leeway=0):
    # TODO(1): allow only HS256 and typ at+jwt, reject risky headers, check the signature, then exp, nbf, iss, aud, sub
    parts = token.split(".")
    return decode_json_part(parts[1])


class TokenBucket:
    def __init__(self, capacity, refill_per_second, clock=time.monotonic, max_keys=10_000):
        self.capacity = capacity
        self.rate = refill_per_second
        self.clock = clock
        self.max_keys = max_keys
        self.buckets = OrderedDict()

    def allow(self, key, cost=1):
        # TODO(2): refill by elapsed time, spend cost tokens, return (allowed, seconds_to_wait), cap the number of keys
        return True, 0.0


def parse_number(value, name, low, high):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}", value):
        raise ApiError(400, f"{name} must be a whole number")
    number = int(value)
    if not low <= number <= high:
        raise ApiError(400, f"{name} must be from {low} to {high}")
    return number


def parse_page(query, default=20, maximum=100, max_offset=100_000):
    # TODO(3): validate limit (1 to maximum) and offset (0 to max_offset) with parse_number
    return int(query.get("limit", default)), int(query.get("offset", 0))


def apply_profile_update(body):
    # TODO(4): allow only the PROFILE_FIELDS, check the type and size of each value, reject the rest with ApiError(400)
    return dict(body)


def account_view(account, viewer_is_admin):
    # TODO(4): return only id, display_name, email, plan (and role for an admin)
    return dict(account)


def authorize(accounts, sub, action, account_id=None):
    # TODO(5): 401 for an unknown subject, 403 for list and delete without the admin role, 404 for an account that is not yours
    return accounts.get(sub)


def normalize_route(route):
    method, path = route.split(" ", 1)
    path = re.sub(r"\{[^}]*\}", "{}", path.strip())
    return f"{method.upper()} {path}"


def inventory_diff(implemented, documented):
    # TODO(6): compare the two route lists after normalize_route; report undocumented and unimplemented routes
    return {"undocumented": [], "unimplemented": []}
