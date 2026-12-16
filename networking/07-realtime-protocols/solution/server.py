import socketserver
import threading

from ws import EchoSession


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        session = EchoSession(self.server.max_message)
        sock = self.request
        sock.settimeout(5)
        try:
            while not session.closed:
                data = sock.recv(4096)
                if not data:
                    return
                out = session.feed(data)
                if out:
                    sock.sendall(out)
        except OSError:
            return


class WsServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, host="127.0.0.1", port=0, max_message=1 << 20):
        super().__init__((host, port), Handler)
        self.max_message = max_message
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

    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = WsServer("127.0.0.1", port)
    print(f"listening on ws://127.0.0.1:{server.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
