import socket
import socketserver
import threading

from httpcore import (
    HttpError,
    Limits,
    Response,
    body_framing,
    decode_chunked,
    keep_alive,
    parse_head,
    respond,
    serialize_response,
)

IDLE_TIMEOUT = 2.0


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        sock = self.request
        sock.settimeout(IDLE_TIMEOUT)
        limits = self.server.limits
        buf = b""
        while True:
            try:
                parsed = None
                while parsed is None:
                    parsed = parse_head(buf, limits)
                    if parsed is None:
                        data = sock.recv(4096)
                        if not data:
                            return
                        buf += data
                request, used = parsed
                buf = buf[used:]
                kind, size = body_framing(request, limits)
                body, buf = self.read_body(sock, kind, size, buf, limits)
                request.body = body
                keep = keep_alive(request.version, request.headers)
                response = respond(request, self.server.resources)
                sock.sendall(serialize_response(response, request.method == "HEAD", keep))
                if not keep:
                    return
            except HttpError as error:
                text = f"{error}\n".encode("utf-8")
                response = Response(error.status, [("Content-Type", "text/plain; charset=utf-8")], text)
                sock.sendall(serialize_response(response, False, False))
                return
            except (TimeoutError, ConnectionError, OSError):
                return

    @staticmethod
    def read_body(sock, kind, size, buf, limits):
        if kind == "none":
            return b"", buf
        if kind == "length":
            while len(buf) < size:
                data = sock.recv(4096)
                if not data:
                    raise ConnectionError("closed")
                buf += data
            return buf[:size], buf[size:]
        while True:
            result = decode_chunked(buf, limits.max_body)
            if result is not None:
                body, used = result
                return body, buf[used:]
            data = sock.recv(4096)
            if not data:
                raise ConnectionError("closed")
            buf += data


class HttpServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, resources, host="127.0.0.1", port=0, limits=Limits()):
        super().__init__((host, port), Handler)
        self.resources = resources
        self.limits = limits
        self.thread = None

    @property
    def port(self):
        return self.server_address[1]

    def start(self):
        self.thread = threading.Thread(target=self.serve_forever, daemon=True)
        self.thread.start()
        return self

    def stop(self):
        self.shutdown()
        self.server_close()
        self.thread.join()


def main():
    import sys
    from httpcore import Resource

    resources = {
        "/": Resource("text/plain; charset=utf-8", b"hello\n"),
        "/stream": Resource("text/plain; charset=utf-8", b"a long body sent in chunks\n" * 4, chunked=True),
    }
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    server = HttpServer(resources, "127.0.0.1", port)
    print(f"listening on http://127.0.0.1:{server.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
