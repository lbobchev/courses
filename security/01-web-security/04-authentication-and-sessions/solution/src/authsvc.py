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
    if salt is None:
        salt = secrets.token_bytes(params.salt_len)
    digest = _derive(password, salt, params, params.dklen)
    salt_b64 = base64.b64encode(salt).decode("ascii")
    digest_b64 = base64.b64encode(digest).decode("ascii")
    return f"scrypt${params.n}${params.r}${params.p}${salt_b64}${digest_b64}"


def verify_password(stored, password):
    try:
        params, salt, expected = parse_hash(stored)
    except ValueError:
        return False
    actual = _derive(password, salt, params, len(expected))
    return hmac.compare_digest(actual, expected)


def needs_rehash(stored, params=DEFAULT_PARAMS):
    try:
        current, _salt, _digest = parse_hash(stored)
    except ValueError:
        return True
    return (current.n, current.r, current.p) != (params.n, params.r, params.p)


def check_password(password, username, blocklist, mfa=False):
    text = normalize(password)
    problems = []
    if len(text) < (8 if mfa else 15):
        problems.append("too_short")
    if len(text) > MAX_PASSWORD_LENGTH:
        problems.append("too_long")
    if text.casefold() in blocklist:
        problems.append("blocklisted")
    if username and username.casefold() in text.casefold():
        problems.append("contains_username")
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
        sid = secrets.token_urlsafe(32)
        now = self.clock()
        self._records[_key(sid)] = {
            "user": user,
            "created": now if created is None else created,
            "last": now,
        }
        return sid

    def get(self, sid):
        record = self._records.get(_key(sid))
        if record is None:
            return None
        now = self.clock()
        if now - record["created"] >= self.absolute or now - record["last"] >= self.idle:
            del self._records[_key(sid)]
            return None
        record["last"] = now
        return record["user"]

    def rotate(self, sid):
        record = self._records.get(_key(sid))
        if record is None or self.get(sid) is None:
            return None
        self.destroy(sid)
        return self.create(record["user"], created=record["created"])

    def destroy(self, sid):
        self._records.pop(_key(sid), None)

    def destroy_all(self, user):
        for key in [k for k, v in self._records.items() if v["user"] == user]:
            del self._records[key]


def session_cookie(sid, max_age=None):
    parts = [f"{COOKIE_NAME}={sid}", "Path=/", "Secure", "HttpOnly", "SameSite=Lax"]
    if max_age is not None:
        parts.append(f"Max-Age={int(max_age)}")
    return "; ".join(parts)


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
        record = self._state.get(username.casefold())
        if record is None:
            return 0.0
        return max(0.0, record["until"] - self.clock())

    def failure(self, username):
        record = self._state.setdefault(username.casefold(), {"count": 0, "until": 0.0})
        record["count"] += 1
        if record["count"] > self.free:
            delay = min(self.cap, self.base * 2 ** (record["count"] - self.free - 1))
            record["until"] = self.clock() + delay

    def success(self, username):
        self._state.pop(username.casefold(), None)


def hotp(secret, counter, digits=6, digestmod=hashlib.sha1):
    mac = hmac.new(secret, struct.pack(">Q", counter), digestmod).digest()
    offset = mac[-1] & 0x0F
    number = int.from_bytes(mac[offset : offset + 4], "big") & 0x7FFFFFFF
    return str(number % 10**digits).zfill(digits)


def totp(secret, unix_time, step=30, digits=6, digestmod=hashlib.sha1):
    return hotp(secret, int(unix_time) // step, digits, digestmod)


def verify_totp(secret, code, unix_time, last_step=None, window=1, step=30, digits=6):
    current = int(unix_time) // step
    accepted = None
    for candidate in range(current - window, current + window + 1):
        expected = hotp(secret, candidate, digits)
        if hmac.compare_digest(expected.encode("ascii"), code.encode("ascii", "replace")):
            accepted = candidate
    if accepted is None or (last_step is not None and accepted <= last_step):
        return None
    return accepted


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
        wait = self.throttle.retry_after(username)
        if wait > 0:
            return LoginResult(False, "locked", retry_after=wait)
        user = self.users.get(username.casefold())
        stored = user.password_hash if user else self._dummy_hash
        password_ok = verify_password(stored, password)
        if user is None or not password_ok:
            self.throttle.failure(username)
            return LoginResult(False, "invalid_credentials")
        if user.totp_secret is not None:
            now = time.time() if unix_time is None else unix_time
            step = verify_totp(
                user.totp_secret, totp_code or "", now, last_step=user.last_totp_step
            )
            if step is None:
                self.throttle.failure(username)
                return LoginResult(False, "invalid_credentials")
            user.last_totp_step = step
        self.throttle.success(username)
        if presented_sid is not None:
            self.sessions.destroy(presented_sid)
        if needs_rehash(user.password_hash, self.params):
            user.password_hash = hash_password(password, self.params)
        sid = self.sessions.create(username.casefold())
        return LoginResult(True, sid=sid, cookie=session_cookie(sid))
