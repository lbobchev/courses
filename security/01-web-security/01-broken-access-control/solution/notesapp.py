import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import sqlite3
import ssl
import urllib.parse
from collections import namedtuple
from contextlib import closing, contextmanager
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

UNSAFE_METHODS = ("POST", "PUT", "PATCH", "DELETE")
MAX_BODY = 65536
DEMO_USERS = (
    (1, "alice", "user", "alice-demo-pass"),
    (2, "bob", "user", "bob-demo-pass"),
    (3, "carol", "admin", "carol-demo-pass"),
)
DEMO_NOTES = (
    (1, 1, "Alice plan", "Alice private plan"),
    (2, 2, "Bob secret", "Bob private text"),
    (3, 3, "Carol memo", "Carol admin memo"),
)

Target = namedtuple("Target", "scheme host port path ip")


class UrlRejected(ValueError):
    pass


def require_owner(note, user):
    return note["owner_id"] == user["id"]


def has_role(user, role):
    return user["role"] == role


def csrf_token_for(secret, session_token):
    return hmac.new(secret, session_token.encode("utf-8"), hashlib.sha256).hexdigest()


def csrf_ok(secret, session_token, supplied):
    expected = csrf_token_for(secret, session_token).encode("utf-8")
    return bool(supplied) and hmac.compare_digest(expected, supplied.encode("utf-8"))


def cross_site_blocked(headers):
    site = headers.get("Sec-Fetch-Site")
    return site is not None and site not in ("same-origin", "none")


def session_cookie(token, secure):
    value = f"session={token}; Path=/; HttpOnly; SameSite=Lax"
    if secure:
        value += "; Secure"
    return value


def safe_join(root, name):
    if not name or "\x00" in name:
        return None
    root_real = os.path.realpath(root)
    candidate = os.path.realpath(os.path.join(root_real, name))
    if os.path.commonpath([root_real, candidate]) != root_real:
        return None
    return Path(candidate)


def _embedded_ipv4(address):
    if address.version == 6:
        if address.ipv4_mapped is not None:
            return address.ipv4_mapped
        if address in ipaddress.ip_network("64:ff9b::/96"):
            return ipaddress.IPv4Address(address.packed[-4:])
        if address in ipaddress.ip_network("2002::/16"):
            return ipaddress.IPv4Address(address.packed[2:6])
    return None


def validate_url(url, allowlist, resolver):
    if any(ord(char) <= 0x20 or ord(char) == 0x7F or char == "\\" for char in url):
        raise UrlRejected("the URL has a forbidden character")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise UrlRejected("only http and https are allowed")
    if "@" in parts.netloc:
        raise UrlRejected("user information is not allowed")
    host = (parts.hostname or "").lower()
    if host not in allowlist:
        raise UrlRejected("the host is not in the allowlist")
    default_port = 443 if parts.scheme == "https" else 80
    try:
        port = parts.port or default_port
    except ValueError as error:
        raise UrlRejected("the port is not valid") from error
    if port != default_port:
        raise UrlRejected("only the default port is allowed")
    addresses = resolver(host, port)
    if not addresses:
        raise UrlRejected("the host does not resolve")
    for text in addresses:
        address = ipaddress.ip_address(text)
        embedded = _embedded_ipv4(address)
        for candidate in (address, embedded):
            if candidate is not None and not candidate.is_global:
                raise UrlRejected("the host resolves to a non-public address")
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    return Target(parts.scheme, host, port, path, str(ipaddress.ip_address(addresses[0])))


def system_resolver(host, port):
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return sorted({info[4][0] for info in infos})


def raw_fetch(target, limit=65536):
    sock = socket.create_connection((target.ip, target.port), timeout=3)
    try:
        if target.scheme == "https":
            sock = ssl.create_default_context().wrap_socket(sock, server_hostname=target.host)
        request = f"GET {target.path} HTTP/1.1\r\nHost: {target.host}\r\nConnection: close\r\n\r\n"
        sock.sendall(request.encode("ascii"))
        chunks = []
        size = 0
        while size < limit:
            chunk = sock.recv(4096)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
    finally:
        sock.close()
    head, _, body = b"".join(chunks).partition(b"\r\n\r\n")
    status = int(head.split(b" ", 2)[1])
    return status, body[:limit].decode("utf-8", "replace")


def _hash_password(name, password):
    return hashlib.scrypt(password.encode("utf-8"), salt=b"demo-salt-" + name.encode("utf-8"), n=2**14, r=8, p=1).hex()


def init_db(db_path):
    with closing(sqlite3.connect(db_path)) as db:
        db.executescript(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT UNIQUE, role TEXT, pw_hash TEXT);"
            "CREATE TABLE notes (id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT, body TEXT);"
            "CREATE TABLE sessions (token TEXT PRIMARY KEY, user_id INTEGER);"
        )
        for user_id, name, role, password in DEMO_USERS:
            db.execute("INSERT INTO users VALUES (?, ?, ?, ?)", (user_id, name, role, _hash_password(name, password)))
        db.executemany("INSERT INTO notes VALUES (?, ?, ?, ?)", DEMO_NOTES)
        db.commit()


class App:
    def __init__(self, db_path, attachments_dir, allowlist=(), resolver=system_resolver, fetcher=raw_fetch, secure_cookies=False):
        self.db_path = db_path
        self.attachments_dir = attachments_dir
        self.allowlist = frozenset(allowlist)
        self.resolver = resolver
        self.fetcher = fetcher
        self.secure_cookies = secure_cookies
        self.csrf_secret = secrets.token_bytes(32)

    @contextmanager
    def session(self):
        db = sqlite3.connect(self.db_path)
        db.row_factory = sqlite3.Row
        try:
            yield db
            db.commit()
        finally:
            db.close()


def make_server(app, host="127.0.0.1", port=0):
    server = ThreadingHTTPServer((host, port), Handler)
    server.app = app
    return server


class Handler(BaseHTTPRequestHandler):
    server_version = "NotesLab"
    sys_version = ""

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def do_DELETE(self):
        self.dispatch("DELETE")

    def do_PUT(self):
        self.dispatch("PUT")

    def do_PATCH(self):
        self.dispatch("PATCH")

    def send_json(self, status, payload, extra_headers=()):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for name, value in extra_headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ValueError("body too large")
        data = json.loads(self.rfile.read(length) or b"{}")
        if not isinstance(data, dict):
            raise ValueError("body must be an object")
        return data

    def session_token(self):
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except Exception:
            return None
        morsel = jar.get("session")
        return morsel.value if morsel else None

    def current_user(self, db, token):
        if not token:
            return None
        return db.execute(
            "SELECT users.id, users.name, users.role FROM sessions JOIN users ON users.id = sessions.user_id WHERE sessions.token = ?",
            (token,),
        ).fetchone()

    def dispatch(self, method):
        try:
            self.route(method)
        except (ValueError, json.JSONDecodeError):
            self.send_json(400, {"error": "bad request"})
        except Exception:
            self.send_json(500, {"error": "internal error"})

    def route(self, method):
        app = self.server.app
        path = urllib.parse.urlsplit(self.path).path
        if method == "POST" and path == "/login":
            return self.login(app)
        if method == "GET" and path.startswith("/attachments/"):
            return self.attachment(app, urllib.parse.unquote(path[len("/attachments/"):]))
        with app.session() as db:
            token = self.session_token()
            user = self.current_user(db, token)
            if user is None:
                return self.send_json(401, {"error": "login required"})
            if method in UNSAFE_METHODS:
                if cross_site_blocked(self.headers):
                    return self.send_json(403, {"error": "cross-site request blocked"})
                if not csrf_ok(app.csrf_secret, token, self.headers.get("X-CSRF-Token", "")):
                    return self.send_json(403, {"error": "bad CSRF token"})
            self.authenticated_route(app, db, user, token, method, path)

    def login(self, app):
        data = self.read_json()
        name = str(data.get("user", ""))
        password = str(data.get("password", ""))
        with app.session() as db:
            row = db.execute("SELECT id, pw_hash FROM users WHERE name = ?", (name,)).fetchone()
            supplied = _hash_password(name, password)
            stored = row["pw_hash"] if row else "0" * len(supplied)
            if row is None or not hmac.compare_digest(stored, supplied):
                return self.send_json(401, {"error": "invalid credentials"})
            token = secrets.token_urlsafe(32)
            db.execute("INSERT INTO sessions VALUES (?, ?)", (token, row["id"]))
        self.send_json(200, {"ok": True}, [("Set-Cookie", session_cookie(token, app.secure_cookies))])

    def attachment(self, app, name):
        target = safe_join(app.attachments_dir, name)
        if target is None or not target.is_file():
            return self.send_json(404, {"error": "not found"})
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def authenticated_route(self, app, db, user, token, method, path):
        if method == "GET" and path == "/csrf":
            return self.send_json(200, {"token": csrf_token_for(app.csrf_secret, token)})
        if method == "GET" and path == "/notes":
            rows = db.execute("SELECT id, title FROM notes WHERE owner_id = ? ORDER BY id", (user["id"],)).fetchall()
            return self.send_json(200, [dict(row) for row in rows])
        if method == "POST" and path == "/notes":
            data = self.read_json()
            cursor = db.execute(
                "INSERT INTO notes (owner_id, title, body) VALUES (?, ?, ?)",
                (user["id"], str(data.get("title", ""))[:200], str(data.get("body", ""))[:5000]),
            )
            return self.send_json(201, {"id": cursor.lastrowid})
        match = re.fullmatch(r"/notes/(\d+)", path)
        if match and method in ("GET", "DELETE"):
            note = db.execute("SELECT * FROM notes WHERE id = ?", (int(match.group(1)),)).fetchone()
            if note is None or not require_owner(note, user):
                return self.send_json(404, {"error": "not found"})
            if method == "DELETE":
                db.execute("DELETE FROM notes WHERE id = ?", (note["id"],))
                return self.send_json(200, {"deleted": note["id"]})
            return self.send_json(200, dict(note))
        if method == "GET" and path == "/admin/notes":
            if not has_role(user, "admin"):
                return self.send_json(403, {"error": "forbidden"})
            rows = db.execute("SELECT id, owner_id, title FROM notes ORDER BY id").fetchall()
            return self.send_json(200, [dict(row) for row in rows])
        if method == "POST" and path == "/fetch":
            data = self.read_json()
            try:
                target = validate_url(str(data.get("url", "")), app.allowlist, app.resolver)
            except UrlRejected as error:
                return self.send_json(400, {"error": str(error)})
            status, body = app.fetcher(target)
            return self.send_json(200, {"status": status, "preview": body[:200]})
        return self.send_json(404, {"error": "not found"})
