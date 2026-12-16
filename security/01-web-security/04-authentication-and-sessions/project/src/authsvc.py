import base64
import hashlib
import hmac
import secrets
import struct
import time
import unicodedata
from dataclasses import dataclass, field

COOKIE_NAME = "__Host-sid"
MAX_PASSWORD_LENGTH = 256
SCRYPT_MAXMEM = 2**28


@dataclass(frozen=True)
class ScryptParams:
    n: int = 2**17
    r: int = 8
    p: int = 1
    salt_len: int = 16
    dklen: int = 32


DEFAULT_PARAMS = ScryptParams()


def normalize(password):
    return unicodedata.normalize("NFC", password)


def _derive(password, salt, params, dklen):
    return hashlib.scrypt(
        normalize(password).encode("utf-8"),
        salt=salt,
        n=params.n,
        r=params.r,
        p=params.p,
        maxmem=SCRYPT_MAXMEM,
        dklen=dklen,
    )


def parse_hash(stored):
    try:
        scheme, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if scheme != "scrypt":
            raise ValueError("unknown scheme")
        salt = base64.b64decode(salt_b64, validate=True)
        digest = base64.b64decode(digest_b64, validate=True)
        params = ScryptParams(int(n), int(r), int(p), len(salt), len(digest))
    except (ValueError, TypeError) as error:
        raise ValueError("malformed password hash") from error
    return params, salt, digest


def hash_password(password, params=DEFAULT_PARAMS, salt=None):
    # TODO(1): random salt, scrypt through _derive, and the format scrypt$n$r$p$salt$digest.
    return "sha256$" + hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(stored, password):
    # TODO(2): parse_hash, derive again, and compare with hmac.compare_digest.
    return stored == hash_password(password, DEFAULT_PARAMS)


def needs_rehash(stored, params=DEFAULT_PARAMS):
    try:
        current, _salt, _digest = parse_hash(stored)
    except ValueError:
        return True
    return (current.n, current.r, current.p) != (params.n, params.r, params.p)


def check_password(password, username, blocklist, mfa=False):
    # TODO(3): length rules for mfa and no mfa, blocklist, username, no composition rules.
    problems = []
    if len(password) < 8:
        problems.append("too_short")
    if password.lower() == password or not any(ch.isdigit() for ch in password):
        problems.append("needs_complexity")
    return problems


def _key(sid):
    return hashlib.sha256(sid.encode("ascii")).hexdigest()


class SessionStore:
    def __init__(self, clock=time.monotonic, idle=1800, absolute=43200):
        self.clock = clock
        self.idle = idle
        self.absolute = absolute
        self._records = {}

    def create(self, user, created=None):
        # TODO(4): a random id from secrets, stored under _key(sid), with created and last times.
        sid = str(len(self._records) + 1)
        now = self.clock()
        self._records[sid] = {"user": user, "created": now, "last": now}
        return sid

    def get(self, sid):
        # TODO(4): look up _key(sid), enforce the idle and the absolute timeout, refresh last.
        record = self._records.get(sid)
        return record["user"] if record else None

    def rotate(self, sid):
        # TODO(5): new id, old id destroyed, the created time kept.
        return sid

    def destroy(self, sid):
        self._records.pop(_key(sid), None)

    def destroy_all(self, user):
        for key in [k for k, v in self._records.items() if v["user"] == user]:
            del self._records[key]


def session_cookie(sid, max_age=None):
    # TODO(6): the __Host- name, Path=/, Secure, HttpOnly, SameSite=Lax, no Domain, optional Max-Age.
    return f"sid={sid}"


def clear_cookie():
    return session_cookie("", max_age=0)


class LoginThrottle:
    def __init__(self, clock=time.monotonic, free=3, base=1.0, cap=900.0):
        self.clock = clock
        self.free = free
        self.base = base
        self.cap = cap
        self._state = {}

    def retry_after(self, username):
        # TODO(7): seconds until the next try is allowed, never below 0.
        return 0.0

    def failure(self, username):
        # TODO(7): count failures per user name (ignore case). After `free` failures, double the delay up to `cap`.
        return None

    def success(self, username):
        self._state.pop(username.casefold(), None)


def hotp(secret, counter, digits=6, digestmod=hashlib.sha1):
    # TODO(8): HMAC of the 8-byte counter, dynamic truncation, modulo 10**digits, zero padding.
    return "0" * digits


def totp(secret, unix_time, step=30, digits=6, digestmod=hashlib.sha1):
    return hotp(secret, int(unix_time) // step, digits, digestmod)


def verify_totp(secret, code, unix_time, last_step=None, window=1, step=30, digits=6):
    # TODO(9): try steps current-window to current+window, constant-time compare, refuse step <= last_step.
    return None


@dataclass
class UserRecord:
    password_hash: str
    totp_secret: bytes | None = None
    last_totp_step: int | None = None


@dataclass
class LoginResult:
    ok: bool
    error: str | None = None
    sid: str | None = None
    retry_after: float = 0.0
    cookie: str | None = field(default=None, repr=False)


class AuthService:
    def __init__(self, clock=time.monotonic, params=DEFAULT_PARAMS, sessions=None):
        self.clock = clock
        self.params = params
        self.sessions = sessions or SessionStore(clock)
        self.throttle = LoginThrottle(clock)
        self.users = {}
        self._dummy_hash = hash_password("dummy-password-for-unknown-users", params)

    def register(self, username, password, blocklist=frozenset(), totp_secret=None):
        problems = check_password(password, username, blocklist, mfa=totp_secret is not None)
        if problems:
            raise ValueError(",".join(problems))
        self.users[username.casefold()] = UserRecord(
            hash_password(password, self.params), totp_secret
        )

    def login(self, username, password, totp_code=None, unix_time=None, presented_sid=None):
        # TODO(10): throttle first, one error for all failures, a dummy hash for unknown users,
        # TOTP with replay protection, destroy presented_sid, rehash old hashes, new session.
        user = self.users.get(username.casefold())
        if user is None:
            return LoginResult(False, "unknown_user")
        if not verify_password(user.password_hash, password):
            return LoginResult(False, "bad_password")
        sid = presented_sid or self.sessions.create(username.casefold())
        return LoginResult(True, sid=sid, cookie=session_cookie(sid))
