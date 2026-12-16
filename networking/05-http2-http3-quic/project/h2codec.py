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
    # TODO(1): Write the 9-byte frame header (24-bit length, type, flags, 31-bit stream id) and the payload.
    return b""


def decode_frame(buf, max_frame_size=DEFAULT_MAX_FRAME_SIZE):
    # TODO(1): Return (Frame, bytes_used), or None if the data is incomplete. Raise FRAME_SIZE_ERROR if the length is above max_frame_size.
    return None


def encode_settings(pairs, ack=False):
    # TODO(2): Build a SETTINGS frame from (identifier, value) pairs. Set the ACK flag if ack is true.
    return b""


def parse_settings(frame):
    # TODO(2): Return the (identifier, value) pairs. Check the stream id, the length, and the value ranges.
    return []


def encode_window_update(stream_id, increment):
    # TODO(3): Build a WINDOW_UPDATE frame.
    return b""


def parse_window_update(frame):
    # TODO(3): Return the increment. A zero increment is a PROTOCOL_ERROR. Ignore the reserved bit.
    return 0


class FlowWindow:
    def __init__(self, size=65535):
        self.available = size

    def consume(self, count):
        # TODO(3): Reduce the window. Raise FLOW_CONTROL_ERROR if count is more than the available space.
        pass

    def credit(self, increment):
        # TODO(3): Increase the window. Raise FLOW_CONTROL_ERROR if the result is above 2**31 - 1.
        pass


def _strip_padding(frame, payload):
    # TODO(4): Remove the pad length byte and the padding if the PADDED flag is set. Check the pad length.
    return payload


def data_payload(frame):
    # TODO(4): Return the data of a DATA frame, with no padding. DATA on stream 0 is a PROTOCOL_ERROR.
    return b""


def headers_fragment(frame):
    # TODO(4): Return the header block fragment of a HEADERS frame. Skip the padding and the 5 priority bytes.
    return b""


def encode_integer(value, prefix_bits, flags=0):
    # TODO(5): Encode an integer with a prefix of prefix_bits bits (RFC 7541, section 5.1). Keep the high bits from flags.
    return b""


def decode_integer(buf, pos, prefix_bits):
    # TODO(5): Return (value, new_position). Raise COMPRESSION_ERROR for truncated or endless data.
    return 0, pos + 1


class HpackDecoder:
    def __init__(self, max_table_size=4096):
        self.limit = max_table_size
        self.capacity = max_table_size
        self.entries = []
        self.table_size = 0

    def lookup(self, index):
        # TODO(6): Return the (name, value) for an index. The static table has 61 entries. The dynamic table follows, newest first.
        return ("", "")

    def set_capacity(self, capacity):
        self.capacity = capacity
        self._evict(0)

    def _evict(self, room):
        # TODO(6): Remove the oldest entries until room more bytes fit in the capacity.
        pass

    def add(self, name, value):
        # TODO(6): Add an entry to the front of the dynamic table. An entry larger than the capacity empties the table.
        pass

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
        # TODO(6): Decode a header block: indexed fields, literal fields (three kinds), and table size updates.
        return []


def encode_varint(value):
    # TODO(7): Encode a QUIC variable-length integer (RFC 9000, section 16), in the shortest form.
    return b""


def decode_varint(buf, pos=0):
    # TODO(7): Return (value, new_position), or None if the data is incomplete.
    return None
