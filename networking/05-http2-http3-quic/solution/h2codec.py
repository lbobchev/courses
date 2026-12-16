import struct
from dataclasses import dataclass

DATA = 0x0
HEADERS = 0x1
PRIORITY = 0x2
RST_STREAM = 0x3
SETTINGS = 0x4
PUSH_PROMISE = 0x5
PING = 0x6
GOAWAY = 0x7
WINDOW_UPDATE = 0x8
CONTINUATION = 0x9

END_STREAM = 0x1
ACK = 0x1
END_HEADERS = 0x4
PADDED = 0x8
PRIORITY_FLAG = 0x20

NO_ERROR = 0x0
PROTOCOL_ERROR = 0x1
FLOW_CONTROL_ERROR = 0x3
FRAME_SIZE_ERROR = 0x6
COMPRESSION_ERROR = 0x9

SETTINGS_HEADER_TABLE_SIZE = 0x1
SETTINGS_ENABLE_PUSH = 0x2
SETTINGS_MAX_CONCURRENT_STREAMS = 0x3
SETTINGS_INITIAL_WINDOW_SIZE = 0x4
SETTINGS_MAX_FRAME_SIZE = 0x5
SETTINGS_MAX_HEADER_LIST_SIZE = 0x6

CLIENT_PREFACE = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"
DEFAULT_MAX_FRAME_SIZE = 16384
MAX_WINDOW = 2**31 - 1

STATIC_TABLE = [
    (":authority", ""),
    (":method", "GET"),
    (":method", "POST"),
    (":path", "/"),
    (":path", "/index.html"),
    (":scheme", "http"),
    (":scheme", "https"),
    (":status", "200"),
    (":status", "204"),
    (":status", "206"),
    (":status", "304"),
    (":status", "400"),
    (":status", "404"),
    (":status", "500"),
    ("accept-charset", ""),
    ("accept-encoding", "gzip, deflate"),
    ("accept-language", ""),
    ("accept-ranges", ""),
    ("accept", ""),
    ("access-control-allow-origin", ""),
    ("age", ""),
    ("allow", ""),
    ("authorization", ""),
    ("cache-control", ""),
    ("content-disposition", ""),
    ("content-encoding", ""),
    ("content-language", ""),
    ("content-length", ""),
    ("content-location", ""),
    ("content-range", ""),
    ("content-type", ""),
    ("cookie", ""),
    ("date", ""),
    ("etag", ""),
    ("expect", ""),
    ("expires", ""),
    ("from", ""),
    ("host", ""),
    ("if-match", ""),
    ("if-modified-since", ""),
    ("if-none-match", ""),
    ("if-range", ""),
    ("if-unmodified-since", ""),
    ("last-modified", ""),
    ("link", ""),
    ("location", ""),
    ("max-forwards", ""),
    ("proxy-authenticate", ""),
    ("proxy-authorization", ""),
    ("range", ""),
    ("referer", ""),
    ("refresh", ""),
    ("retry-after", ""),
    ("server", ""),
    ("set-cookie", ""),
    ("strict-transport-security", ""),
    ("transfer-encoding", ""),
    ("user-agent", ""),
    ("vary", ""),
    ("via", ""),
    ("www-authenticate", ""),
]


class H2Error(Exception):
    def __init__(self, code, message=""):
        super().__init__(message or f"error code {code:#x}")
        self.code = code


@dataclass
class Frame:
    type: int
    flags: int
    stream_id: int
    payload: bytes = b""


def encode_frame(frame_type, flags, stream_id, payload=b""):
    if len(payload) >= 1 << 24:
        raise H2Error(FRAME_SIZE_ERROR, "payload too large")
    if not 0 <= stream_id <= MAX_WINDOW:
        raise H2Error(PROTOCOL_ERROR, "bad stream id")
    return len(payload).to_bytes(3, "big") + struct.pack(">BBI", frame_type, flags, stream_id) + payload


def decode_frame(buf, max_frame_size=DEFAULT_MAX_FRAME_SIZE):
    if len(buf) < 9:
        return None
    length = int.from_bytes(buf[:3], "big")
    if length > max_frame_size:
        raise H2Error(FRAME_SIZE_ERROR, "frame larger than the limit")
    if len(buf) < 9 + length:
        return None
    frame_type, flags, word = struct.unpack(">BBI", buf[3:9])
    frame = Frame(frame_type, flags, word & MAX_WINDOW, bytes(buf[9:9 + length]))
    return frame, 9 + length


def encode_settings(pairs, ack=False):
    payload = b"".join(struct.pack(">HI", ident, value) for ident, value in pairs)
    return encode_frame(SETTINGS, ACK if ack else 0, 0, payload)


def parse_settings(frame):
    if frame.stream_id != 0:
        raise H2Error(PROTOCOL_ERROR, "SETTINGS on a stream")
    if frame.flags & ACK:
        if frame.payload:
            raise H2Error(FRAME_SIZE_ERROR, "SETTINGS ack with payload")
        return []
    if len(frame.payload) % 6:
        raise H2Error(FRAME_SIZE_ERROR, "SETTINGS length")
    pairs = []
    for offset in range(0, len(frame.payload), 6):
        ident, value = struct.unpack(">HI", frame.payload[offset:offset + 6])
        if ident == SETTINGS_ENABLE_PUSH and value not in (0, 1):
            raise H2Error(PROTOCOL_ERROR, "ENABLE_PUSH")
        if ident == SETTINGS_INITIAL_WINDOW_SIZE and value > MAX_WINDOW:
            raise H2Error(FLOW_CONTROL_ERROR, "INITIAL_WINDOW_SIZE")
        if ident == SETTINGS_MAX_FRAME_SIZE and not 16384 <= value <= 2**24 - 1:
            raise H2Error(PROTOCOL_ERROR, "MAX_FRAME_SIZE")
        pairs.append((ident, value))
    return pairs


def encode_window_update(stream_id, increment):
    return encode_frame(WINDOW_UPDATE, 0, stream_id, struct.pack(">I", increment))


def parse_window_update(frame):
    if len(frame.payload) != 4:
        raise H2Error(FRAME_SIZE_ERROR, "WINDOW_UPDATE length")
    increment = struct.unpack(">I", frame.payload)[0] & MAX_WINDOW
    if increment == 0:
        raise H2Error(PROTOCOL_ERROR, "zero increment")
    return increment


class FlowWindow:
    def __init__(self, size=65535):
        self.available = size

    def consume(self, count):
        if count > self.available:
            raise H2Error(FLOW_CONTROL_ERROR, "window exceeded")
        self.available -= count

    def credit(self, increment):
        if self.available + increment > MAX_WINDOW:
            raise H2Error(FLOW_CONTROL_ERROR, "window overflow")
        self.available += increment


def _strip_padding(frame, payload):
    if not frame.flags & PADDED:
        return payload
    if not payload:
        raise H2Error(FRAME_SIZE_ERROR, "missing pad length")
    pad = payload[0]
    if pad >= len(payload):
        raise H2Error(PROTOCOL_ERROR, "padding larger than the frame")
    return payload[1:len(payload) - pad]


def data_payload(frame):
    if frame.stream_id == 0:
        raise H2Error(PROTOCOL_ERROR, "DATA on stream 0")
    return _strip_padding(frame, frame.payload)


def headers_fragment(frame):
    if frame.stream_id == 0:
        raise H2Error(PROTOCOL_ERROR, "HEADERS on stream 0")
    body = _strip_padding(frame, frame.payload)
    if frame.flags & PRIORITY_FLAG:
        if len(body) < 5:
            raise H2Error(FRAME_SIZE_ERROR, "short priority fields")
        body = body[5:]
    return body


def encode_integer(value, prefix_bits, flags=0):
    limit = (1 << prefix_bits) - 1
    if value < limit:
        return bytes([flags | value])
    out = bytearray([flags | limit])
    value -= limit
    while value >= 128:
        out.append(value % 128 + 128)
        value //= 128
    out.append(value)
    return bytes(out)


def decode_integer(buf, pos, prefix_bits):
    if pos >= len(buf):
        raise H2Error(COMPRESSION_ERROR, "truncated integer")
    limit = (1 << prefix_bits) - 1
    value = buf[pos] & limit
    pos += 1
    if value < limit:
        return value, pos
    shift = 0
    while True:
        if pos >= len(buf) or shift > 28:
            raise H2Error(COMPRESSION_ERROR, "bad integer")
        byte = buf[pos]
        pos += 1
        value += (byte & 0x7F) << shift
        shift += 7
        if not byte & 0x80:
            return value, pos


class HpackDecoder:
    def __init__(self, max_table_size=4096):
        self.limit = max_table_size
        self.capacity = max_table_size
        self.entries = []
        self.table_size = 0

    def lookup(self, index):
        if 1 <= index <= len(STATIC_TABLE):
            return STATIC_TABLE[index - 1]
        dynamic = index - len(STATIC_TABLE) - 1
        if 0 <= dynamic < len(self.entries):
            return self.entries[dynamic]
        raise H2Error(COMPRESSION_ERROR, "bad table index")

    def set_capacity(self, capacity):
        self.capacity = capacity
        self._evict(0)

    def _evict(self, room):
        while self.entries and self.table_size + room > self.capacity:
            name, value = self.entries.pop()
            self.table_size -= len(name) + len(value) + 32

    def add(self, name, value):
        size = len(name) + len(value) + 32
        self._evict(size)
        if size <= self.capacity:
            self.entries.insert(0, (name, value))
            self.table_size += size

    def read_string(self, buf, pos):
        if pos >= len(buf):
            raise H2Error(COMPRESSION_ERROR, "truncated string")
        if buf[pos] & 0x80:
            raise H2Error(COMPRESSION_ERROR, "Huffman coding is not supported")
        length, pos = decode_integer(buf, pos, 7)
        if pos + length > len(buf):
            raise H2Error(COMPRESSION_ERROR, "truncated string")
        return buf[pos:pos + length].decode("latin-1"), pos + length

    def decode(self, block):
        headers = []
        pos = 0
        while pos < len(block):
            byte = block[pos]
            if byte & 0x80:
                index, pos = decode_integer(block, pos, 7)
                if index == 0:
                    raise H2Error(COMPRESSION_ERROR, "index 0")
                headers.append(self.lookup(index))
            elif byte & 0xE0 == 0x20:
                if headers:
                    raise H2Error(COMPRESSION_ERROR, "size update after a header")
                size, pos = decode_integer(block, pos, 5)
                if size > self.limit:
                    raise H2Error(COMPRESSION_ERROR, "table size above the limit")
                self.set_capacity(size)
            else:
                indexed = bool(byte & 0x40)
                index, pos = decode_integer(block, pos, 6 if indexed else 4)
                if index:
                    name = self.lookup(index)[0]
                else:
                    name, pos = self.read_string(block, pos)
                value, pos = self.read_string(block, pos)
                headers.append((name, value))
                if indexed:
                    self.add(name, value)
        return headers


def encode_varint(value):
    if value < 0 or value >= 1 << 62:
        raise ValueError("value out of range")
    for length, prefix in ((1, 0), (2, 1), (4, 2), (8, 3)):
        if value < 1 << (8 * length - 2):
            return (value | prefix << (8 * length - 2)).to_bytes(length, "big")
    raise ValueError("value out of range")


def decode_varint(buf, pos=0):
    if pos >= len(buf):
        return None
    length = 1 << (buf[pos] >> 6)
    if pos + length > len(buf):
        return None
    value = int.from_bytes(buf[pos:pos + length], "big") & ((1 << (8 * length - 2)) - 1)
    return value, pos + length
