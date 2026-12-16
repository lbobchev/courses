import socket
import ssl
import threading
import time
from dataclasses import dataclass

SERVER_ALPN = ["http/1.1", "echo/1"]
CLIENT_ALPN = ["h2", "echo/1"]


def server_context(cert, key, ca, require_client_cert=True):
    # TODO(1): Build a server context: TLS 1.3 minimum, load the certificate and key, set ALPN. If require_client_cert is true, require a client certificate that the CA signed.
    return ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)


def client_context(ca, cert=None, key=None):
    # TODO(2): Build a client context that trusts only the given CA, has TLS 1.3 as the minimum, and offers CLIENT_ALPN. Load the client certificate if one is given.
    return ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def peer_common_name(cert):
    # TODO(3): Return the commonName from the subject in the dictionary of getpeercert(), or None.
    return None


def cert_days_left(cert, now=None):
    # TODO(4): Return the whole days from now to the notAfter date. Use ssl.cert_time_to_seconds. Round down.
    return 0


def describe(tls):
    # TODO(5): Return a dictionary with the keys version, cipher, alpn, peer_cn, and days_left (None if the peer has no certificate).
    return {}


@dataclass
class Result:
    reply: bytes
    info: dict
    session: object
    reused: bool


def fetch(host, port, context, server_hostname, message, session=None):
    # TODO(6): Connect, wrap the socket (pass server_hostname and session), send the message and a newline, read one line, and return a Result with tls.session and tls.session_reused.
    return Result(b"", {}, None, False)


class EchoServer:
    def __init__(self, context, host="127.0.0.1", port=0):
        self.context = context
        self.errors = []
        self.listener = socket.create_server((host, port))
        self.listener.settimeout(0.2)
        self.port = self.listener.getsockname()[1]
        self.running = True
        self.thread = threading.Thread(target=self.loop, daemon=True)

    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self.running = False
        self.thread.join()
        self.listener.close()

    def loop(self):
        while self.running:
            try:
                conn, _ = self.listener.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            threading.Thread(target=self.handle, args=(conn,), daemon=True).start()

    def handle(self, conn):
        conn.settimeout(5)
        try:
            with self.context.wrap_socket(conn, server_side=True) as tls:
                line = b""
                while not line.endswith(b"\n"):
                    data = tls.recv(4096)
                    if not data:
                        return
                    line += data
                name = peer_common_name(tls.getpeercert()) or "anonymous"
                tls.sendall(f"hello {name}: ".encode() + line)
        except (ssl.SSLError, OSError) as error:
            self.errors.append(error)
        finally:
            conn.close()
