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
    if name.endswith("."):
        name = name[:-1]
    if name == "":
        return b"\x00"
    out = bytearray()
    for label in name.split("."):
        raw = label.encode("ascii")
        if not 1 <= len(raw) <= MAX_LABEL:
            raise ValueError(f"bad label length in {name!r}")
        out.append(len(raw))
        out += raw
    out.append(0)
    if len(out) > MAX_NAME_WIRE:
        raise ValueError("name longer than 255 bytes on the wire")
    return bytes(out)


def decode_name(data, offset):
    labels = []
    end = None
    wire_length = 0
    while True:
        if offset >= len(data):
            raise ValueError("name runs past the end of the message")
        length = data[offset]
        if length == 0:
            offset += 1
            break
        if length & 0xC0 == 0xC0:
            if offset + 1 >= len(data):
                raise ValueError("truncated compression pointer")
            target = ((length & 0x3F) << 8) | data[offset + 1]
            if target >= offset:
                raise ValueError("compression pointer does not point backwards")
            if end is None:
                end = offset + 2
            offset = target
            continue
        if length & 0xC0:
            raise ValueError("reserved label type")
        start = offset + 1
        if start + length > len(data):
            raise ValueError("label runs past the end of the message")
        labels.append(data[start:start + length].decode("ascii"))
        wire_length += length + 1
        if wire_length > MAX_NAME_WIRE:
            raise ValueError("name longer than 255 bytes")
        offset = start + length
    return (".".join(labels) if labels else "."), (end if end is not None else offset)


def build_query(name, qtype, qid, rd=True, edns_size=None):
    flags = 0x0100 if rd else 0
    arcount = 1 if edns_size else 0
    query = HEADER.pack(qid, flags, 1, 0, 0, arcount)
    query += encode_name(name) + struct.pack("!HH", qtype, CLASS_IN)
    if edns_size:
        query += b"\x00" + struct.pack("!HHIH", OPT, edns_size, 0, 0)
    return query


def decode_rdata(data, offset, length, rtype):
    end = offset + length
    raw = data[offset:end]
    if rtype == A and length == 4:
        return socket.inet_ntop(socket.AF_INET, raw)
    if rtype == AAAA and length == 16:
        return socket.inet_ntop(socket.AF_INET6, raw)
    if rtype in (NS, CNAME, PTR):
        return decode_name(data, offset)[0]
    if rtype == MX:
        (preference,) = struct.unpack_from("!H", data, offset)
        return preference, decode_name(data, offset + 2)[0]
    if rtype == TXT:
        strings = []
        pos = offset
        while pos < end:
            size = data[pos]
            if pos + 1 + size > end:
                raise ValueError("TXT string runs past the record")
            strings.append(data[pos + 1:pos + 1 + size].decode("utf-8", "replace"))
            pos += 1 + size
        return tuple(strings)
    if rtype == SOA:
        mname, pos = decode_name(data, offset)
        rname, pos = decode_name(data, pos)
        return Soa(mname, rname, *struct.unpack_from("!IIIII", data, pos))
    if rtype == SRV:
        priority, weight, port = struct.unpack_from("!HHH", data, offset)
        return Srv(priority, weight, port, decode_name(data, offset + 6)[0])
    return bytes(raw)


def _parse_record(data, offset):
    name, offset = decode_name(data, offset)
    rtype, rclass, ttl, rdlength = struct.unpack_from("!HHIH", data, offset)
    offset += 10
    if offset + rdlength > len(data):
        raise ValueError("record data runs past the end of the message")
    rdata = decode_rdata(data, offset, rdlength, rtype)
    return Record(name, rtype, rclass, ttl, rdata), offset + rdlength


def parse_message(data):
    try:
        qid, flags, qdcount, ancount, nscount, arcount = HEADER.unpack_from(data)
        offset = HEADER.size
        questions = []
        for _ in range(qdcount):
            name, offset = decode_name(data, offset)
            qtype, qclass = struct.unpack_from("!HH", data, offset)
            offset += 4
            questions.append(Question(name, qtype, qclass))
        sections = []
        for count in (ancount, nscount, arcount):
            records = []
            for _ in range(count):
                record, offset = _parse_record(data, offset)
                records.append(record)
            sections.append(records)
    except struct.error as error:
        raise ValueError(f"truncated message: {error}") from error
    return Message(
        id=qid,
        qr=bool(flags & 0x8000),
        opcode=(flags >> 11) & 0xF,
        aa=bool(flags & 0x0400),
        tc=bool(flags & 0x0200),
        rd=bool(flags & 0x0100),
        ra=bool(flags & 0x0080),
        rcode=flags & 0xF,
        questions=questions,
        answers=sections[0],
        authority=sections[1],
        additional=sections[2],
    )


def cache_ttl(message, max_ttl=86400):
    if message.rcode not in (NOERROR, NXDOMAIN):
        return 0
    if message.answers:
        ttl = min(record.ttl for record in message.answers)
    else:
        soas = [record for record in message.authority if record.rtype == SOA]
        if not soas:
            return 0
        ttl = min(soas[0].ttl, soas[0].rdata.minimum)
    return min(ttl, max_ttl)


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
        key = (name.lower().rstrip("."), qtype)
        now = self.clock()
        entry = self.cache.get(key)
        if entry is not None and entry.expires_at > now:
            elapsed = int(now - entry.stored_at)
            records = [replace(r, ttl=max(r.ttl - elapsed, 0)) for r in entry.records]
            return Answer(entry.rcode, records, True)
        message = self._exchange(name, qtype)
        ttl = cache_ttl(message, self.max_ttl)
        if ttl > 0:
            self.cache[key] = _Entry(now, now + ttl, message.rcode, tuple(message.answers))
        return Answer(message.rcode, list(message.answers), False)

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
