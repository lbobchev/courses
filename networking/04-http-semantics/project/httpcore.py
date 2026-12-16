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
    # TODO(1): Parse the request line and headers. Return (Request, bytes_used), or None if the head is incomplete. Raise HttpError for bad input (400, 414, 431, 505).
    return None


def body_framing(request, limits=Limits()):
    # TODO(2): Return ("none", 0), ("length", n) or ("chunked", None). Reject the shapes that cause request smuggling.
    return ("none", 0)


def decode_chunked(buf, max_body=65536):
    # TODO(3): Decode a chunked body. Return (body, bytes_used), or None if the data is incomplete.
    return None


def encode_chunked(parts):
    # TODO(4): Encode the parts as chunks. Skip empty parts and end with the last chunk.
    return b""


def etag_for(body):
    # TODO(5): Return a strong entity tag: a quoted, 16 character prefix of the SHA-256 hex digest.
    return ""


def if_none_match_hit(header_value, etag):
    # TODO(5): Compare an If-None-Match value with an entity tag. Use the weak comparison.
    return False


def keep_alive(version, headers):
    # TODO(6): Decide if the connection stays open, from the version and the Connection header.
    return False


def respond(request, resources):
    # TODO(7): Build the Response: 404, 405 with Allow, 304 with ETag, 200 (fixed or chunked).
    return Response(500)


def serialize_response(response, head_only, keep):
    # TODO(8): Turn a Response into bytes. Handle HEAD, 304, chunked, and the Connection: close header.
    return b""
