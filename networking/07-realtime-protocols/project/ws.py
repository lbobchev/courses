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
    # TODO(1): Return base64(SHA-1(key + GUID)) as text.
    return ""


def parse_handshake(raw):
    # TODO(2): Check the upgrade request and return the Sec-WebSocket-Key. Raise HandshakeError(400) or HandshakeError(426).
    return ""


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
    # TODO(3): XOR the data with the 4-byte key, repeated. The same call masks and unmasks.
    return data


def encode_frame(opcode, payload, fin=True, mask_key=None):
    # TODO(4): Write the frame: FIN and opcode, the 7, 16, or 64-bit length, the mask key and masked payload if mask_key is set.
    return b""


def decode_frame(buf, require_mask, max_payload=1 << 20):
    # TODO(4): Return (Frame, bytes_used), or None if incomplete. Raise WsError for bad frames: reserved bits 1002, masking 1002, opcode 1002, control frame 1002, length not minimal 1002, too big 1009.
    return None


def valid_close_code(code):
    # TODO(5): Return True for the close codes that may appear on the wire.
    return False


def encode_close(code=None, reason=""):
    if code is None:
        return b""
    return struct.pack(">H", code) + reason.encode("utf-8")


def parse_close(payload):
    # TODO(5): Return (code, reason). An empty payload gives (1005, ''). Raise WsError 1002 or 1007 for bad payloads.
    return (1005, "")


class Assembler:
    def __init__(self, max_message=1 << 20):
        self.max_message = max_message
        self.opcode = None
        self.parts = []
        self.size = 0

    def feed(self, frame):
        # TODO(6): Join fragments into messages. Return an event tuple, or None while a message is incomplete. Control frames may come between fragments.
        return None


class EchoSession:
    def __init__(self, max_message=1 << 20):
        self.buf = b""
        self.upgraded = False
        self.closed = False
        self.assembler = Assembler(max_message)
        self.max_message = max_message

    def feed(self, data):
        # TODO(7): Do the handshake, decode client frames, echo messages, answer ping with pong, answer close with close, and close with the right code on WsError. Return the bytes to send.
        return b""

    def react(self, event):
        # TODO(7): Turn one event into the bytes of the answer.
        return b""
