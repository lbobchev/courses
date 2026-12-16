import json
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = "example-token-123"
attempts = {}


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, code, payload):
        data = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/auth":
            if self.headers.get("Authorization") == "Bearer " + TOKEN:
                self.send_json(200, {"status": "ok"})
            else:
                self.send_json(401, {"error": "unauthorized"})
        elif url.path == "/flaky":
            key = parse_qs(url.query).get("key", ["default"])[0]
            attempts[key] = attempts.get(key, 0) + 1
            if attempts[key] < 3:
                self.send_json(503, {"error": "try again"})
            else:
                self.send_json(200, {"attempt": attempts[key]})
        elif url.path == "/slow":
            time.sleep(3)
            self.send_json(200, {"status": "late"})
        elif url.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/users.json")
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            super().do_GET()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        path = urlparse(self.path).path
        if path == "/echo":
            self.send_json(
                200,
                {
                    "method": "POST",
                    "content_type": self.headers.get("Content-Type", ""),
                    "body": body.decode(),
                },
            )
        elif path == "/upload":
            self.send_json(
                200,
                {
                    "has_filename": b'filename="' in body,
                    "has_literal_at": b"@secret.txt" in body,
                },
            )
        else:
            self.send_json(404, {"error": "not found"})


root, port_file = sys.argv[1], sys.argv[2]
handler = lambda *a, **k: Handler(*a, directory=root, **k)
server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
server.daemon_threads = True
with open(port_file, "w") as f:
    f.write(str(server.server_address[1]))
server.serve_forever()
