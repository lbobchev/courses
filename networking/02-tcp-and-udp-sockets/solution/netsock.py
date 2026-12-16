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
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))
    sock.listen(backlog)
    return sock


def tune_connection(sock, keepalive=None):
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    if keepalive is not None:
        idle, interval, count = keepalive
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, idle)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, interval)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, count)


def recv_exact(sock, size):
    chunks = []
    received = 0
    while received < size:
        chunk = sock.recv(size - received)
        if not chunk:
            raise IncompleteRead(received, size)
        chunks.append(chunk)
        received += len(chunk)
    return b"".join(chunks)


def send_msg(sock, payload):
    if len(payload) > 0xFFFFFFFF:
        raise ValueError("message too large for a 4-byte length")
    sock.sendall(encode_msg(payload))


def recv_msg(sock, max_size=DEFAULT_MAX_SIZE):
    try:
        header = recv_exact(sock, HEADER.size)
    except IncompleteRead as error:
        if error.received == 0:
            return None
        raise
    (length,) = HEADER.unpack(header)
    if length > max_size:
        raise ValueError(f"message of {length} bytes exceeds the limit of {max_size}")
    return recv_exact(sock, length)


class FrameDecoder:
    def __init__(self, max_size=DEFAULT_MAX_SIZE):
        self.max_size = max_size
        self.buffer = bytearray()

    def feed(self, data):
        self.buffer += data
        messages = []
        while len(self.buffer) >= HEADER.size:
            (length,) = HEADER.unpack_from(self.buffer)
            if length > self.max_size:
                raise ValueError(f"message of {length} bytes exceeds the limit of {self.max_size}")
            end = HEADER.size + length
            if len(self.buffer) < end:
                break
            messages.append(bytes(self.buffer[HEADER.size:end]))
            del self.buffer[:end]
        return messages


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
        try:
            data = conn.sock.recv(READ_SIZE)
        except BlockingIOError:
            return
        except ConnectionError:
            self._close(conn)
            return
        if not data:
            conn.peer_closed = True
            self._refresh(conn)
            return
        try:
            messages = conn.decoder.feed(data)
        except ValueError:
            self._close(conn)
            return
        for message in messages:
            conn.out += encode_msg(message)
        self._refresh(conn)

    def _on_writable(self, conn):
        try:
            sent = conn.sock.send(conn.out)
        except BlockingIOError:
            return
        except ConnectionError:
            self._close(conn)
            return
        del conn.out[:sent]
        self._refresh(conn)


def udp_request(address, payload, timeout=0.5, retries=3):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect(address)
        for attempt in range(retries + 1):
            sock.settimeout(timeout * 2**attempt)
            sock.send(payload)
            try:
                return sock.recv(65535)
            except TimeoutError:
                continue
    raise TimeoutError(f"no reply after {retries + 1} attempts")
