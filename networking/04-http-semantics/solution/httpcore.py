import hashlib
import re
from dataclasses import dataclass, field
from http import HTTPStatus

TOKEN = re.compile(rb"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
VERSION = re.compile(rb"^HTTP/(\d)\.(\d)$")


class HttpError(Exception):
    def __init__(self, status, message=""):
        super().__init__(message or HTTPStatus(status).phrase)
        self.status = status


@dataclass(frozen=True)
class Limits:
    max_target: int = 2048
    max_head: int = 8192
    max_headers: int = 50
    max_body: int = 65536


@dataclass
class Request:
    method: str
    target: str
    version: str
    headers: list = field(default_factory=list)
    body: bytes = b""

    def header(self, name):
        name = name.lower()
        for key, value in self.headers:
            if key == name:
                return value
        return None

    def header_all(self, name):
        name = name.lower()
        return [value for key, value in self.headers if key == name]


@dataclass
class Response:
    status: int
    headers: list = field(default_factory=list)
    body: bytes = b""
    chunks: list | None = None


@dataclass
class Resource:
    content_type: str
    body: bytes
    chunked: bool = False


def parse_head(buf, limits=Limits()):
    end = buf.find(b"\r\n\r\n")
    if end < 0:
        if len(buf) > limits.max_head:
            raise HttpError(431)
        return None
    if end + 4 > limits.max_head:
        raise HttpError(431)
    head = buf[:end]
    if b"\n" in head.replace(b"\r\n", b"") or b"\r" in head.replace(b"\r\n", b""):
        raise HttpError(400, "bare CR or LF")
    lines = head.split(b"\r\n")
    parts = lines[0].split(b" ")
    if len(parts) != 3:
        raise HttpError(400, "bad request line")
    method, target, version = parts
    if not TOKEN.match(method):
        raise HttpError(400, "bad method")
    match = VERSION.match(version)
    if not match:
        raise HttpError(400, "bad version")
    if (match.group(1), match.group(2)) not in ((b"1", b"1"), (b"1", b"0")):
        raise HttpError(505)
    if len(target) > limits.max_target:
        raise HttpError(414)
    if not (target.startswith(b"/") or target == b"*"):
        raise HttpError(400, "bad target")
    if any(c <= 0x20 or c == 0x7F for c in target):
        raise HttpError(400, "bad target")
    headers = []
    for line in lines[1:]:
        if line[:1] in (b" ", b"\t"):
            raise HttpError(400, "obsolete line folding")
        name, sep, value = line.partition(b":")
        if not sep or not TOKEN.match(name):
            raise HttpError(400, "bad header line")
        if any((c < 0x20 and c != 0x09) or c == 0x7F for c in value):
            raise HttpError(400, "control byte in value")
        headers.append((name.decode("ascii").lower(), value.strip(b" \t").decode("latin-1")))
        if len(headers) > limits.max_headers:
            raise HttpError(431)
    request = Request(
        method.decode("ascii"),
        target.decode("ascii"),
        version.decode("ascii"),
        headers,
    )
    if request.version == "HTTP/1.1" and len(request.header_all("host")) != 1:
        raise HttpError(400, "Host header required exactly once")
    return request, end + 4


def body_framing(request, limits=Limits()):
    codings = request.header_all("transfer-encoding")
    lengths = request.header_all("content-length")
    if codings and lengths:
        raise HttpError(400, "both Transfer-Encoding and Content-Length")
    if codings:
        if len(codings) != 1 or codings[0].lower() != "chunked":
            raise HttpError(501, "unsupported transfer coding")
        if request.version != "HTTP/1.1":
            raise HttpError(400, "chunked needs HTTP/1.1")
        return ("chunked", None)
    if lengths:
        if len(set(lengths)) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
            raise HttpError(400, "bad Content-Length")
        size = int(lengths[0])
        if size > limits.max_body:
            raise HttpError(413)
        return ("length", size) if size else ("none", 0)
    return ("none", 0)


def decode_chunked(buf, max_body=65536):
    pos = 0
    body = bytearray()
    while True:
        eol = buf.find(b"\r\n", pos)
        if eol < 0:
            if len(buf) - pos > 1024:
                raise HttpError(400, "chunk size line too long")
            return None
        size_text = buf[pos:eol].split(b";", 1)[0].strip()
        if not size_text or not re.fullmatch(rb"[0-9A-Fa-f]{1,8}", size_text):
            raise HttpError(400, "bad chunk size")
        size = int(size_text, 16)
        pos = eol + 2
        if size == 0:
            while True:
                eol = buf.find(b"\r\n", pos)
                if eol < 0:
                    return None
                if eol == pos:
                    return bytes(body), eol + 2
                pos = eol + 2
        if len(body) + size > max_body:
            raise HttpError(413)
        if len(buf) < pos + size + 2:
            return None
        if buf[pos + size:pos + size + 2] != b"\r\n":
            raise HttpError(400, "chunk not closed by CRLF")
        body += buf[pos:pos + size]
        pos += size + 2


def encode_chunked(parts):
    out = bytearray()
    for part in parts:
        if part:
            out += f"{len(part):x}".encode("ascii") + b"\r\n" + part + b"\r\n"
    out += b"0\r\n\r\n"
    return bytes(out)


def etag_for(body):
    return '"' + hashlib.sha256(body).hexdigest()[:16] + '"'


def if_none_match_hit(header_value, etag):
    if header_value is None:
        return False
    value = header_value.strip()
    if value == "*":
        return True
    target = etag.removeprefix("W/")
    for item in value.split(","):
        if item.strip().removeprefix("W/") == target:
            return True
    return False


def keep_alive(version, headers):
    tokens = set()
    for name, value in headers:
        if name == "connection":
            tokens.update(t.strip().lower() for t in value.split(","))
    if version == "HTTP/1.1":
        return "close" not in tokens
    return "keep-alive" in tokens


def respond(request, resources):
    resource = resources.get(request.target.split("?", 1)[0])
    if resource is None:
        return Response(404, [("Content-Type", "text/plain; charset=utf-8")], b"not found\n")
    if request.method not in ("GET", "HEAD"):
        return Response(
            405,
            [("Allow", "GET, HEAD"), ("Content-Type", "text/plain; charset=utf-8")],
            b"method not allowed\n",
        )
    etag = etag_for(resource.body)
    if if_none_match_hit(request.header("if-none-match"), etag):
        return Response(304, [("ETag", etag)])
    headers = [("Content-Type", resource.content_type), ("ETag", etag)]
    if resource.chunked:
        size = max(1, len(resource.body) // 3)
        parts = [resource.body[i:i + size] for i in range(0, len(resource.body), size)]
        return Response(200, headers, b"", parts)
    return Response(200, headers, resource.body)


def serialize_response(response, head_only, keep):
    reason = HTTPStatus(response.status).phrase
    lines = [f"HTTP/1.1 {response.status} {reason}"]
    lines += [f"{name}: {value}" for name, value in response.headers]
    no_body = response.status in (204, 304)
    body = b""
    if response.chunks is not None:
        lines.append("Transfer-Encoding: chunked")
        if not head_only:
            body = encode_chunked(response.chunks)
    elif not no_body:
        lines.append(f"Content-Length: {len(response.body)}")
        if not head_only:
            body = response.body
    if not keep:
        lines.append("Connection: close")
    return ("\r\n".join(lines) + "\r\n\r\n").encode("latin-1") + body
