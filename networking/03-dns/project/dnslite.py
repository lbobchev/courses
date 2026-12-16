import secrets
import socket
import struct
import time
from dataclasses import dataclass, replace
from typing import NamedTuple

A, NS, CNAME, SOA, PTR, MX, TXT, AAAA, SRV, OPT = 1, 2, 5, 6, 12, 15, 16, 28, 33, 41
CLASS_IN = 1
NOERROR, SERVFAIL, NXDOMAIN = 0, 2, 3
HEADER = struct.Struct("!HHHHHH")
EDNS_PAYLOAD_SIZE = 1232
MAX_NAME_WIRE = 255
MAX_LABEL = 63


class Soa(NamedTuple):
    mname: str
    rname: str
    serial: int
    refresh: int
    retry: int
    expire: int
    minimum: int


class Srv(NamedTuple):
    priority: int
    weight: int
    port: int
    target: str


@dataclass(frozen=True)
class Question:
    name: str
    qtype: int
    qclass: int


@dataclass(frozen=True)
class Record:
    name: str
    rtype: int
    rclass: int
    ttl: int
    rdata: object


@dataclass
class Message:
    id: int
    qr: bool
    opcode: int
    aa: bool
    tc: bool
    rd: bool
    ra: bool
    rcode: int
    questions: list
    answers: list
    authority: list
    additional: list


@dataclass(frozen=True)
class Answer:
    rcode: int
    records: list
    cached: bool


def encode_name(name):
    # TODO(1): turn "www.example.com" into length-prefixed labels that end with a zero byte.
    # A trailing dot is allowed. "." and "" give b"\x00". Raise ValueError for an empty label, a label over 63 bytes,
    # a non-ASCII label, or a name over 255 bytes on the wire.
    return b""


def decode_name(data, offset):
    # TODO(2): read a name at offset. Return (name, next_offset). The name has no trailing dot, and the root is ".".
    # Follow compression pointers (top two bits 11). next_offset is the byte after the first pointer.
    # Raise ValueError for a truncated name, a reserved label type, a name over 255 bytes,
    # and a pointer that does not point to an earlier offset.
    return "", 0


def build_query(name, qtype, qid, rd=True, edns_size=None):
    # TODO(3): build a query with one question (class IN). Set the RD bit when rd is true.
    # When edns_size is set, add an OPT record to the additional section: root name, type 41,
    # class = edns_size, TTL 0, empty data, and ARCOUNT 1.
    return b""


def decode_rdata(data, offset, length, rtype):
    # TODO(4): decode the record data that starts at offset and has length bytes.
    # A and AAAA: text address. NS, CNAME, PTR: name. MX: (preference, name). TXT: tuple of strings.
    # SOA: Soa(...). SRV: Srv(...). Any other type: the raw bytes. Names inside the data can use compression.
    return None


def _parse_record(data, offset):
    name, offset = decode_name(data, offset)
    rtype, rclass, ttl, rdlength = struct.unpack_from("!HHIH", data, offset)
    offset += 10
    if offset + rdlength > len(data):
        raise ValueError("record data runs past the end of the message")
    rdata = decode_rdata(data, offset, rdlength, rtype)
    return Record(name, rtype, rclass, ttl, rdata), offset + rdlength


def parse_message(data):
    # TODO(5): parse the header, the questions and the answer, authority and additional records.
    # Use _parse_record for each record. Raise ValueError (never struct.error or IndexError) for bad data.
    return None


def cache_ttl(message, max_ttl=86400):
    # TODO(6): how many seconds may a resolver keep this message? Only NOERROR and NXDOMAIN are cached.
    # With answers: the smallest TTL. Without answers: the smaller of the SOA record TTL and the SOA minimum
    # field in the authority section (RFC 2308). No SOA: 0. Never more than max_ttl.
    return 0


class _Entry(NamedTuple):
    stored_at: float
    expires_at: float
    rcode: int
    records: tuple


class StubResolver:
    def __init__(self, server, timeout=1.0, retries=2, clock=time.monotonic, id_source=None, max_ttl=86400):
        self.server = server
        self.timeout = timeout
        self.retries = retries
        self.clock = clock
        self.id_source = id_source or (lambda: secrets.randbelow(65536))
        self.max_ttl = max_ttl
        self.cache = {}

    def resolve(self, name, qtype):
        # TODO(7): return an Answer. Look in self.cache first. The key is (name in lower case without the final dot, qtype).
        # A live entry gives Answer(rcode, records, True) with every TTL reduced by the whole seconds that passed.
        # Otherwise call self._exchange, store the result for cache_ttl seconds (store nothing for 0), return cached=False.
        return None

    def _exchange(self, name, qtype):
        qid = self.id_source()
        query = build_query(name, qtype, qid, edns_size=EDNS_PAYLOAD_SIZE)
        wanted = name.lower().rstrip(".") or "."
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(self.server)
            sock.settimeout(self.timeout)
            for _ in range(self.retries + 1):
                sock.send(query)
                try:
                    while True:
                        try:
                            message = parse_message(sock.recv(65535))
                        except ValueError:
                            continue
                        if message.id == qid and message.qr and message.questions \
                                and message.questions[0].name.lower() == wanted:
                            break
                except TimeoutError:
                    continue
                if message.tc:
                    return self._exchange_tcp(query, qid)
                return message
        raise TimeoutError(f"no answer for {name} after {self.retries + 1} attempts")

    def _exchange_tcp(self, query, qid):
        with socket.create_connection(self.server, timeout=self.timeout) as sock:
            sock.sendall(struct.pack("!H", len(query)) + query)
            (length,) = struct.unpack("!H", _read_exact(sock, 2))
            message = parse_message(_read_exact(sock, length))
        if message.id != qid:
            raise ValueError("TCP answer has a different id")
        return message


def _read_exact(sock, size):
    chunks = []
    while size:
        chunk = sock.recv(size)
        if not chunk:
            raise ConnectionError("connection closed early")
        chunks.append(chunk)
        size -= len(chunk)
    return b"".join(chunks)
