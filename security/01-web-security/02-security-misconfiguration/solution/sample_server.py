import json
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = b"<!doctype html><html><head><title>Sample</title></head><body><h1>Sample</h1></body></html>"
TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".txt": "text/plain; charset=utf-8"}


def server_banner():
    return "webserver"


def security_headers(https):
    headers = {
        "Content-Security-Policy": "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
        "Cross-Origin-Opener-Policy": "same-origin",
        "Cache-Control": "no-store",
    }
    if https:
        headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return headers


def cors_headers(origin, allowed):
    headers = {"Vary": "Origin"}
    if origin is not None and origin in allowed:
        headers["Access-Control-Allow-Origin"] = origin
    return headers


def session_cookie(token, https):
    value = f"sid={token}; Path=/; HttpOnly; SameSite=Lax"
    if https:
        value += "; Secure"
    return value


def error_body(error_id, error):
    payload = {"error": "internal error", "id": error_id}
    return "application/json", json.dumps(payload).encode("utf-8")


def directory_response(path, rel):
    return 404, "application/json", b'{"error": "not found"}'


def static_response(root, rel):
    root_real = Path(root).resolve()
    target = (root_real / rel).resolve()
    if target != root_real and root_real not in target.parents:
        return 404, "application/json", b'{"error": "not found"}'
    if target.is_dir():
        return directory_response(target, rel)
    if not target.is_file():
        return 404, "application/json", b'{"error": "not found"}'
    return 200, TYPES.get(target.suffix, "application/octet-stream"), target.read_bytes()


class Handler(BaseHTTPRequestHandler):
    sys_version = ""

    def version_string(self):
        return server_banner()

    def log_message(self, format, *args):
        pass

    def reply(self, status, content_type, body, extra=None):
        config = self.server.config
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in {**security_headers(config["https"]), **(extra or {})}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        config = self.server.config
        try:
            path = self.path.split("?", 1)[0]
            if path == "/":
                cookie = session_cookie(secrets.token_urlsafe(16), config["https"])
                self.reply(200, "text/html; charset=utf-8", PAGE, {"Set-Cookie": cookie})
            elif path == "/api/data":
                extra = cors_headers(self.headers.get("Origin"), config["origins"])
                self.reply(200, "application/json", b'{"items": [1, 2, 3]}', extra)
            elif path == "/boom":
                raise RuntimeError("database password rejected for user admin")
            elif path.startswith("/static/"):
                status, content_type, body = static_response(config["static_dir"], path[len("/static/"):])
                self.reply(status, content_type, body)
            else:
                self.reply(404, "application/json", b'{"error": "not found"}')
        except Exception as error:
            error_id = secrets.token_hex(4)
            self.server.error_log.append((error_id, repr(error)))
            content_type, body = error_body(error_id, error)
            self.reply(500, content_type, body)


def make_server(static_dir, origins=(), https=False, host="127.0.0.1", port=0):
    server = ThreadingHTTPServer((host, port), Handler)
    server.config = {"static_dir": str(static_dir), "origins": frozenset(origins), "https": https}
    server.error_log = []
    return server


def main(argv):
    folder = argv[1] if len(argv) > 1 else "."
    server = make_server(folder)
    print("listening on http://127.0.0.1:" + str(server.server_address[1]))
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        thread.join()
    except KeyboardInterrupt:
        server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
