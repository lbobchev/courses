import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from api import MAX_BODY_BYTES, Api


def make_server(api, host="127.0.0.1", port=0):
    class Handler(BaseHTTPRequestHandler):
        def respond(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            body = self.rfile.read(max(0, min(length, MAX_BODY_BYTES + 1)))
            status, headers, payload = api.handle(
                self.command, self.path, dict(self.headers.items()), body, client=self.client_address[0]
            )
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PATCH = do_DELETE = do_PUT = respond

        def log_message(self, format, *args):
            pass

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    httpd = make_server(Api(os.urandom(32)))
    print(f"listening on 127.0.0.1:{httpd.server_address[1]}", file=sys.stderr)
    httpd.serve_forever()
