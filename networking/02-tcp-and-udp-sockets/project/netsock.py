import selectors
import socket
import struct

HEADER = struct.Struct("!I")
DEFAULT_MAX_SIZE = 1 << 20
HIGH_WATER = 256 * 1024
READ_SIZE = 65536


class IncompleteRead(ConnectionError):
    def __init__(self, received, expected):
        super().__init__(f"connection closed after {received} of {expected} bytes")
        self.received = received
        self.expected = expected


def encode_msg(payload):
    return HEADER.pack(len(payload)) + payload


def make_listener(host="127.0.0.1", port=0, backlog=128):
    # TODO(1): create a TCP socket, set SO_REUSEADDR, bind (host, port), listen with the backlog, return it.
    return None


def tune_connection(sock, keepalive=None):
    # TODO(2): set TCP_NODELAY. If keepalive is (idle, interval, count), enable SO_KEEPALIVE and
    # set TCP_KEEPIDLE, TCP_KEEPINTVL and TCP_KEEPCNT.
    pass


def recv_exact(sock, size):
    # TODO(3): read exactly size bytes. recv can return fewer bytes, so loop.
    # If recv returns b"" first, raise IncompleteRead(received_so_far, size).
    return b""


def send_msg(sock, payload):
    # TODO(4): send encode_msg(payload) completely. Raise ValueError if the length does not fit in 4 bytes.
    pass


def recv_msg(sock, max_size=DEFAULT_MAX_SIZE):
    # TODO(5): read the 4-byte length, then the body. Return None if the stream ends before the first header byte.
    # Raise ValueError if the length is above max_size, before you read the body. Other early ends raise IncompleteRead.
    return b"?"


class FrameDecoder:
    def __init__(self, max_size=DEFAULT_MAX_SIZE):
        self.max_size = max_size
        self.buffer = bytearray()

    def feed(self, data):
        # TODO(6): append data to the buffer and return every complete message, in order.
        # Keep the unfinished tail. Raise ValueError as soon as a header shows a length above max_size.
        return None


class Connection:
    def __init__(self, sock, max_size):
        self.sock = sock
        self.decoder = FrameDecoder(max_size)
        self.out = bytearray()
        self.peer_closed = False


class EchoServer:
    def __init__(self, host="127.0.0.1", port=0, max_size=DEFAULT_MAX_SIZE):
        self.listener = make_listener(host, port)
        self.listener.setblocking(False)
        self.address = self.listener.getsockname()
        self.max_size = max_size
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.listener, selectors.EVENT_READ, None)
        self.stopping = False

    def serve_forever(self, poll_interval=0.02):
        while not self.stopping:
            for key, events in self.selector.select(timeout=poll_interval):
                conn = key.data
                if conn is None:
                    self._accept()
                    continue
                if events & selectors.EVENT_READ:
                    self._on_readable(conn)
                if events & selectors.EVENT_WRITE and self._is_open(conn):
                    self._on_writable(conn)

    def stop(self):
        self.stopping = True

    def close(self):
        for key in list(self.selector.get_map().values()):
            if key.data is not None:
                self._close(key.data)
        self.selector.unregister(self.listener)
        self.listener.close()
        self.selector.close()

    def _accept(self):
        try:
            sock, _ = self.listener.accept()
        except (BlockingIOError, ConnectionError):
            return
        sock.setblocking(False)
        tune_connection(sock)
        self.selector.register(sock, selectors.EVENT_READ, Connection(sock, self.max_size))

    def _is_open(self, conn):
        try:
            self.selector.get_key(conn.sock)
        except (KeyError, ValueError):
            return False
        return True

    def _close(self, conn):
        if self._is_open(conn):
            self.selector.unregister(conn.sock)
        conn.sock.close()

    def _refresh(self, conn):
        want_read = not conn.peer_closed and len(conn.out) < HIGH_WATER
        want_write = bool(conn.out)
        if not want_read and not want_write:
            self._close(conn)
            return
        events = (selectors.EVENT_READ if want_read else 0) | (selectors.EVENT_WRITE if want_write else 0)
        self.selector.modify(conn.sock, events, conn)

    def _on_readable(self, conn):
        # TODO(7): recv up to READ_SIZE bytes. BlockingIOError: return. ConnectionError: close the connection.
        # b"": set conn.peer_closed and refresh. Otherwise feed the decoder (ValueError: close the connection),
        # append encode_msg(message) for each message to conn.out, then refresh.
        pass

    def _on_writable(self, conn):
        # TODO(8): send as much of conn.out as the kernel takes. BlockingIOError: return. ConnectionError: close.
        # Remove the sent bytes from conn.out, then refresh.
        pass


def udp_request(address, payload, timeout=0.5, retries=3):
    # TODO(9): connect a UDP socket to address. Send the payload and wait for one reply.
    # Attempt n (from 0) waits timeout * 2**n seconds. After retries + 1 attempts, raise TimeoutError.
    return None
