import json
import math
import re
import time
from urllib.parse import parse_qs, urlsplit

from guards import (
    ApiError,
    JwtError,
    TokenBucket,
    account_view,
    apply_profile_update,
    authorize,
    parse_page,
    verify_jwt,
)

MAX_BODY_BYTES = 8192
ROUTES = [
    ("GET", "/accounts", "list_accounts"),
    ("GET", "/accounts/{id}", "get_account"),
    ("PATCH", "/accounts/{id}", "update_account"),
    ("DELETE", "/accounts/{id}", "delete_account"),
]


def make_accounts():
    return {
        "u1": {"id": "u1", "display_name": "Alice", "email": "alice@example.test", "role": "user", "plan": "free",
               "password_hash": "scrypt$example", "internal_notes": "renewal due"},
        "u2": {"id": "u2", "display_name": "Bob", "email": "bob@example.test", "role": "user", "plan": "pro",
               "password_hash": "scrypt$example", "internal_notes": "fraud review"},
        "a1": {"id": "a1", "display_name": "Root", "email": "root@example.test", "role": "admin", "plan": "staff",
               "password_hash": "scrypt$example", "internal_notes": ""},
    }


def compile_route(pattern):
    return re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[A-Za-z0-9_-]{1,40})", pattern) + "$")


class Api:
    def __init__(self, key, issuer="https://id.example.test", audience="accounts-api", accounts=None, limiter=None):
        self.key = key
        self.issuer = issuer
        self.audience = audience
        self.accounts = accounts if accounts is not None else make_accounts()
        self.limiter = limiter or TokenBucket(capacity=30, refill_per_second=1.0)
        self.table = [(method, compile_route(path), name) for method, path, name in ROUTES]

    def routes(self):
        return [f"{method} {path}" for method, path, _ in ROUTES]

    def handle(self, method, target, headers=None, body=b"", client="-", now=None):
        now = time.time() if now is None else now
        headers = {k.lower(): v for k, v in (headers or {}).items()}
        try:
            allowed, retry_after = self.limiter.allow(client)
            if not allowed:
                raise ApiError(429, "too many requests", {"Retry-After": str(max(1, math.ceil(retry_after)))})
            parts = urlsplit(target)
            query = self.parse_query(parts.query)
            handler, params, allowed_methods = self.match(method, parts.path)
            if handler is None:
                if allowed_methods:
                    raise ApiError(405, "method not allowed", {"Allow": ", ".join(sorted(allowed_methods))})
                raise ApiError(404, "not found")
            claims = self.authenticate(headers.get("authorization", ""), now)
            payload = getattr(self, handler)(claims, params, query, headers, body)
            return 200, {}, payload
        except ApiError as error:
            return error.status, error.headers, {"error": error.message}
        except Exception:
            return 500, {}, {"error": "internal error"}

    def parse_query(self, raw):
        parsed = parse_qs(raw, keep_blank_values=True, max_num_fields=20)
        if any(len(values) != 1 for values in parsed.values()):
            raise ApiError(400, "repeated query parameter")
        return {name: values[0] for name, values in parsed.items()}

    def match(self, method, path):
        methods = set()
        for route_method, regex, name in self.table:
            found = regex.match(path)
            if not found:
                continue
            methods.add(route_method)
            if route_method == method:
                return name, found.groupdict(), methods
        return None, None, methods

    def authenticate(self, header, now):
        scheme, _, token = header.partition(" ")
        if scheme != "Bearer" or not token:
            raise ApiError(401, "unauthorized", {"WWW-Authenticate": "Bearer"})
        try:
            return verify_jwt(token, self.key, self.issuer, self.audience, now)
        except JwtError:
            raise ApiError(401, "unauthorized", {"WWW-Authenticate": "Bearer"}) from None

    def read_json(self, headers, body):
        if headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            raise ApiError(415, "content type must be application/json")
        if len(body) > MAX_BODY_BYTES:
            raise ApiError(413, "body too large")
        try:
            return json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            raise ApiError(400, "body is not valid JSON") from None

    def list_accounts(self, claims, params, query, headers, body):
        authorize(self.accounts, claims["sub"], "list")
        limit, offset = parse_page(query)
        rows = sorted(self.accounts.values(), key=lambda a: a["id"])
        return {
            "items": [account_view(a, True) for a in rows[offset:offset + limit]],
            "limit": limit,
            "offset": offset,
            "total": len(rows),
        }

    def get_account(self, claims, params, query, headers, body):
        viewer = authorize(self.accounts, claims["sub"], "read", params["id"])
        return account_view(self.accounts[params["id"]], viewer["role"] == "admin")

    def update_account(self, claims, params, query, headers, body):
        viewer = authorize(self.accounts, claims["sub"], "update", params["id"])
        changes = apply_profile_update(self.read_json(headers, body))
        account = self.accounts[params["id"]]
        account.update(changes)
        return account_view(account, viewer["role"] == "admin")

    def delete_account(self, claims, params, query, headers, body):
        authorize(self.accounts, claims["sub"], "delete", params["id"])
        del self.accounts[params["id"]]
        return {"deleted": params["id"]}
