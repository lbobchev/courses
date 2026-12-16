import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from orderservice import MAX_BODY_BYTES, handle_request


def make_server(service, host="127.0.0.1", port=0):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            body = self.rfile.read(max(0, min(length, MAX_BODY_BYTES + 1)))
            actor = self.headers.get("X-Actor", "-")
            request_id = self.headers.get("X-Request-Id", "-")
            status, payload = handle_request(service, "POST", self.path, body, actor, request_id)
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format, *args):
            pass

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    from orderservice import Inventory, OrderService, SecurityLogger

    class AlwaysApprove:
        def charge(self, customer_id, amount_cents):
            return True

    service = OrderService(Inventory({"WIDGET-1": 50}), AlwaysApprove(), SecurityLogger(sys.stdout))
    httpd = make_server(service)
    print(f"listening on 127.0.0.1:{httpd.server_address[1]}", file=sys.stderr)
    httpd.serve_forever()
