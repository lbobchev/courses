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
    if len(key) < MIN_KEY_BYTES:
        raise ValueError("key is too short")
    if not isinstance(token, str) or len(token) > MAX_TOKEN_CHARS:
        raise JwtError("malformed token")
    parts = token.split(".")
    if len(parts) != 3:
        raise JwtError("malformed token")
    header = decode_json_part(parts[0])
    if header.get("alg") != ALLOWED_ALG:
        raise JwtError("algorithm not allowed")
    if header.get("typ") != TOKEN_TYPE:
        raise JwtError("wrong token type")
    if FORBIDDEN_HEADERS & set(header):
        raise JwtError("header parameter not allowed")
    expected = hmac.new(key, f"{parts[0]}.{parts[1]}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(expected, b64url_decode(parts[2])):
        raise JwtError("bad signature")
    claims = decode_json_part(parts[1])
    if claims.get("iss") != issuer:
        raise JwtError("wrong issuer")
    aud = claims.get("aud")
    if not (aud == audience if isinstance(aud, str) else isinstance(aud, list) and audience in aud):
        raise JwtError("wrong audience")
    exp = claims.get("exp")
    if not is_number(exp) or now >= exp + leeway:
        raise JwtError("token expired")
    nbf = claims.get("nbf")
    if nbf is not None and (not is_number(nbf) or now + leeway < nbf):
        raise JwtError("token not yet valid")
    if not isinstance(claims.get("sub"), str) or not claims["sub"]:
        raise JwtError("missing subject")
    return claims


class TokenBucket:
    def __init__(self, capacity, refill_per_second, clock=time.monotonic, max_keys=10_000):
        self.capacity = capacity
        self.rate = refill_per_second
        self.clock = clock
        self.max_keys = max_keys
        self.buckets = OrderedDict()

    def allow(self, key, cost=1):
        if cost > self.capacity:
            raise ValueError("cost is above the capacity")
        now = self.clock()
        tokens, last = self.buckets.pop(key, (self.capacity, now))
        tokens = min(self.capacity, tokens + (now - last) * self.rate)
        allowed = tokens >= cost
        retry_after = 0.0
        if allowed:
            tokens -= cost
        else:
            retry_after = (cost - tokens) / self.rate if self.rate > 0 else math.inf
        self.buckets[key] = (tokens, now)
        while len(self.buckets) > self.max_keys:
            self.buckets.popitem(last=False)
        return allowed, retry_after


def parse_number(value, name, low, high):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}", value):
        raise ApiError(400, f"{name} must be a whole number")
    number = int(value)
    if not low <= number <= high:
        raise ApiError(400, f"{name} must be from {low} to {high}")
    return number


def parse_page(query, default=20, maximum=100, max_offset=100_000):
    limit = parse_number(query["limit"], "limit", 1, maximum) if "limit" in query else default
    offset = parse_number(query["offset"], "offset", 0, max_offset) if "offset" in query else 0
    return limit, offset


def apply_profile_update(body):
    if not isinstance(body, dict) or not body:
        raise ApiError(400, "body must be a non-empty object")
    if set(body) - PROFILE_FIELDS:
        raise ApiError(400, "property not allowed")
    changes = {}
    if "display_name" in body:
        name = body["display_name"]
        if not isinstance(name, str) or not 1 <= len(name) <= 80 or CONTROL_CHARS.search(name):
            raise ApiError(400, "display_name is not valid")
        changes["display_name"] = name
    if "email" in body:
        email = body["email"]
        if not isinstance(email, str) or len(email) > 120 or not EMAIL.fullmatch(email):
            raise ApiError(400, "email is not valid")
        changes["email"] = email
    return changes


def account_view(account, viewer_is_admin):
    view = {key: account[key] for key in ("id", "display_name", "email", "plan")}
    if viewer_is_admin:
        view["role"] = account["role"]
    return view


def authorize(accounts, sub, action, account_id=None):
    viewer = accounts.get(sub)
    if viewer is None:
        raise ApiError(401, "unauthorized")
    is_admin = viewer["role"] == "admin"
    if action in ("list", "delete") and not is_admin:
        raise ApiError(403, "forbidden")
    if account_id is not None:
        if account_id not in accounts or not (is_admin or account_id == sub):
            raise ApiError(404, "not found")
    return viewer


def normalize_route(route):
    method, path = route.split(" ", 1)
    path = re.sub(r"\{[^}]*\}", "{}", path.strip())
    return f"{method.upper()} {path}"


def inventory_diff(implemented, documented):
    have = {normalize_route(r) for r in implemented}
    docs = {normalize_route(r) for r in documented}
    return {"undocumented": sorted(have - docs), "unimplemented": sorted(docs - have)}
