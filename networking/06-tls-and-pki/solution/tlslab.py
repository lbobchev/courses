import socket
import ssl
import threading
import time
from dataclasses import dataclass

SERVER_ALPN = ["http/1.1", "echo/1"]
CLIENT_ALPN = ["h2", "echo/1"]


def server_context(cert, key, ca, require_client_cert=True):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_cert_chain(cert, key)
    context.set_alpn_protocols(SERVER_ALPN)
    if require_client_cert:
        context.verify_mode = ssl.CERT_REQUIRED
        context.load_verify_locations(ca)
    return context


def client_context(ca, cert=None, key=None):
    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=ca)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.set_alpn_protocols(CLIENT_ALPN)
    if cert:
        context.load_cert_chain(cert, key)
    return context


def peer_common_name(cert):
    for rdn in (cert or {}).get("subject", ()):
        for key, value in rdn:
            if key == "commonName":
                return value
    return None


def cert_days_left(cert, now=None):
    end = ssl.cert_time_to_seconds(cert["notAfter"])
    now = time.time() if now is None else now
    return int((end - now) // 86400)


def describe(tls):
    cert = tls.getpeercert()
    return {
        "version": tls.version(),
        "cipher": tls.cipher()[0],
        "alpn": tls.selected_alpn_protocol(),
        "peer_cn": peer_common_name(cert),
        "days_left": cert_days_left(cert) if cert else None,
    }


@dataclass
class Result:
    reply: bytes
    info: dict
    session: object
    reused: bool


def fetch(host, port, context, server_hostname, message, session=None):
    with socket.create_connection((host, port), timeout=5) as raw:
        with context.wrap_socket(raw, server_hostname=server_hostname, session=session) as tls:
            tls.sendall(message + b"\n")
            reply = b""
            while not reply.endswith(b"\n"):
                data = tls.recv(4096)
                if not data:
                    break
                reply += data
            return Result(reply, describe(tls), tls.session, tls.session_reused)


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
