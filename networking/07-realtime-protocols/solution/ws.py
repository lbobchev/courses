import base64
import hashlib
import struct
from dataclasses import dataclass

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

OP_CONTINUATION = 0x0
OP_TEXT = 0x1
OP_BINARY = 0x2
OP_CLOSE = 0x8
OP_PING = 0x9
OP_PONG = 0xA

PROTOCOL_ERROR = 1002
INVALID_DATA = 1007
TOO_BIG = 1009
DATA_OPCODES = (OP_TEXT, OP_BINARY)
CONTROL_OPCODES = (OP_CLOSE, OP_PING, OP_PONG)


class WsError(Exception):
    def __init__(self, code, message=""):
        super().__init__(message or f"close code {code}")
        self.code = code


class HandshakeError(Exception):
    def __init__(self, status, message=""):
        super().__init__(message)
        self.status = status


@dataclass
class Frame:
    fin: bool
    opcode: int
    payload: bytes


def accept_key(key):
    digest = hashlib.sha1((key + GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")


def parse_handshake(raw):
    lines = raw.decode("latin-1").split("\r\n")
    parts = lines[0].split(" ")
    if len(parts) != 3 or parts[0] != "GET" or parts[2] != "HTTP/1.1":
        raise HandshakeError(400, "not a GET request of HTTP/1.1")
    headers = {}
    for line in lines[1:]:
        name, sep, value = line.partition(":")
        if sep:
            headers.setdefault(name.strip().lower(), []).append(value.strip())
    upgrade = [t.strip().lower() for v in headers.get("upgrade", []) for t in v.split(",")]
    connection = [t.strip().lower() for v in headers.get("connection", []) for t in v.split(",")]
    if "websocket" not in upgrade or "upgrade" not in connection:
        raise HandshakeError(400, "missing Upgrade or Connection")
    if headers.get("sec-websocket-version") != ["13"]:
        raise HandshakeError(426, "unsupported version")
    keys = headers.get("sec-websocket-key", [])
    if len(keys) != 1:
        raise HandshakeError(400, "need one Sec-WebSocket-Key")
    try:
        if len(base64.b64decode(keys[0], validate=True)) != 16:
            raise ValueError
    except ValueError:
        raise HandshakeError(400, "bad Sec-WebSocket-Key") from None
    return keys[0]


def handshake_response(key):
    return (
        "HTTP/1.1 101 Switching Protocols\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Accept: {accept_key(key)}\r\n\r\n"
    ).encode("ascii")


def error_response(error):
    reason = {400: "Bad Request", 426: "Upgrade Required"}.get(error.status, "Error")
    extra = "Sec-WebSocket-Version: 13\r\n" if error.status == 426 else ""
    return f"HTTP/1.1 {error.status} {reason}\r\n{extra}Content-Length: 0\r\nConnection: close\r\n\r\n".encode("ascii")


def apply_mask(data, key):
    if not data:
        return b""
    stream = (key * (len(data) // 4 + 1))[:len(data)]
    return (int.from_bytes(data, "big") ^ int.from_bytes(stream, "big")).to_bytes(len(data), "big")


def encode_frame(opcode, payload, fin=True, mask_key=None):
    if opcode in CONTROL_OPCODES and (len(payload) > 125 or not fin):
        raise ValueError("control frames are short and not fragmented")
    first = (0x80 if fin else 0) | opcode
    mask_bit = 0x80 if mask_key else 0
    size = len(payload)
    if size < 126:
        head = struct.pack(">BB", first, mask_bit | size)
    elif size < 1 << 16:
        head = struct.pack(">BBH", first, mask_bit | 126, size)
    else:
        head = struct.pack(">BBQ", first, mask_bit | 127, size)
    if mask_key:
        return head + mask_key + apply_mask(payload, mask_key)
    return head + payload


def decode_frame(buf, require_mask, max_payload=1 << 20):
    if len(buf) < 2:
        return None
    first, second = buf[0], buf[1]
    if first & 0x70:
        raise WsError(PROTOCOL_ERROR, "reserved bits")
    fin = bool(first & 0x80)
    opcode = first & 0x0F
    if opcode not in (OP_CONTINUATION, *DATA_OPCODES, *CONTROL_OPCODES):
        raise WsError(PROTOCOL_ERROR, "unknown opcode")
    masked = bool(second & 0x80)
    if masked != require_mask:
        raise WsError(PROTOCOL_ERROR, "wrong masking")
    length = second & 0x7F
    pos = 2
    if length == 126:
        if len(buf) < 4:
            return None
        length = struct.unpack(">H", buf[2:4])[0]
        pos = 4
        if length < 126:
            raise WsError(PROTOCOL_ERROR, "length not minimal")
    elif length == 127:
        if len(buf) < 10:
            return None
        length = struct.unpack(">Q", buf[2:10])[0]
        pos = 10
        if length < 1 << 16 or length >> 63:
            raise WsError(PROTOCOL_ERROR, "bad 64-bit length")
    if opcode in CONTROL_OPCODES and (length > 125 or not fin):
        raise WsError(PROTOCOL_ERROR, "bad control frame")
    if length > max_payload:
        raise WsError(TOO_BIG, "frame too big")
    key = b""
    if masked:
        if len(buf) < pos + 4:
            return None
        key = bytes(buf[pos:pos + 4])
        pos += 4
    if len(buf) < pos + length:
        return None
    payload = bytes(buf[pos:pos + length])
    if masked:
        payload = apply_mask(payload, key)
    return Frame(fin, opcode, payload), pos + length


def valid_close_code(code):
    return 1000 <= code <= 1003 or 1007 <= code <= 1011 or 3000 <= code <= 4999


def encode_close(code=None, reason=""):
    if code is None:
        return b""
    return struct.pack(">H", code) + reason.encode("utf-8")


def parse_close(payload):
    if not payload:
        return 1005, ""
    if len(payload) == 1:
        raise WsError(PROTOCOL_ERROR, "close payload of 1 byte")
    code = struct.unpack(">H", payload[:2])[0]
    if not valid_close_code(code):
        raise WsError(PROTOCOL_ERROR, "bad close code")
    try:
        reason = payload[2:].decode("utf-8")
    except UnicodeDecodeError:
        raise WsError(INVALID_DATA, "close reason is not UTF-8") from None
    return code, reason


class Assembler:
    def __init__(self, max_message=1 << 20):
        self.max_message = max_message
        self.opcode = None
        self.parts = []
        self.size = 0

    def feed(self, frame):
        if frame.opcode == OP_PING:
            return ("ping", frame.payload)
        if frame.opcode == OP_PONG:
            return ("pong", frame.payload)
        if frame.opcode == OP_CLOSE:
            code, reason = parse_close(frame.payload)
            return ("close", code, reason)
        if frame.opcode in DATA_OPCODES:
            if self.opcode is not None:
                raise WsError(PROTOCOL_ERROR, "new message inside a fragmented message")
            self.opcode = frame.opcode
        elif self.opcode is None:
            raise WsError(PROTOCOL_ERROR, "continuation with no message")
        self.size += len(frame.payload)
        if self.size > self.max_message:
            raise WsError(TOO_BIG, "message too big")
        self.parts.append(frame.payload)
        if not frame.fin:
            return None
        data = b"".join(self.parts)
        opcode = self.opcode
        self.opcode, self.parts, self.size = None, [], 0
        if opcode == OP_TEXT:
            try:
                return ("message", opcode, data.decode("utf-8"))
            except UnicodeDecodeError:
                raise WsError(INVALID_DATA, "text is not UTF-8") from None
        return ("message", opcode, data)


class EchoSession:
    def __init__(self, max_message=1 << 20):
        self.buf = b""
        self.upgraded = False
        self.closed = False
        self.assembler = Assembler(max_message)
        self.max_message = max_message

    def feed(self, data):
        if self.closed:
            return b""
        self.buf += data
        out = b""
        if not self.upgraded:
            end = self.buf.find(b"\r\n\r\n")
            if end < 0:
                if len(self.buf) > 8192:
                    self.closed = True
                    return error_response(HandshakeError(400))
                return b""
            raw, self.buf = self.buf[:end], self.buf[end + 4:]
            try:
                out = handshake_response(parse_handshake(raw))
            except HandshakeError as error:
                self.closed = True
                return error_response(error)
            self.upgraded = True
        try:
            while not self.closed:
                result = decode_frame(self.buf, True, self.max_message)
                if result is None:
                    break
                frame, used = result
                self.buf = self.buf[used:]
                out += self.react(self.assembler.feed(frame))
        except WsError as error:
            self.closed = True
            out += encode_frame(OP_CLOSE, encode_close(error.code))
        return out

    def react(self, event):
        if event is None or event[0] == "pong":
            return b""
        if event[0] == "ping":
            return encode_frame(OP_PONG, event[1])
        if event[0] == "close":
            self.closed = True
            code = None if event[1] == 1005 else event[1]
            return encode_frame(OP_CLOSE, encode_close(code))
        _, opcode, data = event
        payload = data.encode("utf-8") if opcode == OP_TEXT else data
        return encode_frame(opcode, payload)
