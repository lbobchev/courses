import json
import secrets
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = b"<!doctype html><html><head><title>Sample</title></head><body><h1>Sample</h1></body></html>"
TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".txt": "text/plain; charset=utf-8"}


def server_banner():
    # TODO(6): return a banner without a name or a version.
    return BaseHTTPRequestHandler.server_version + " Python/" + sys.version.split()[0]


def security_headers(https):
    # TODO(7): return CSP, nosniff, Referrer-Policy, Permissions-Policy, COOP, and Cache-Control: no-store.
    #          Add Strict-Transport-Security only when https is true.
    return {}


def cors_headers(origin, allowed):
    # TODO(8): reflect the origin only when it is in allowed. Always send Vary: Origin. Never send credentials.
    return {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Credentials": "true"}


def session_cookie(token, https):
    # TODO(9): add Path=/, HttpOnly, and SameSite=Lax. Add Secure when https is true.
    return f"sid={token}"


def error_body(error_id, error):
    # TODO(10): return a generic JSON body with the error id. The detail stays in the server log.
    text = "".join(traceback.format_exception(error))
    return "text/plain", text.encode("utf-8")


def directory_response(path, rel):
    # TODO(11): a directory must not show its content. Return a 404 response.
    names = sorted(item.name for item in path.iterdir())
    listing = "<title>Index of /static/" + rel + "</title>" + "".join(f"<a href='{n}'>{n}</a>" for n in names)
    return 200, "text/html; charset=utf-8", listing.encode("utf-8")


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
