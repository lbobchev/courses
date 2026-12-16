import random
import re
from dataclasses import dataclass, replace

HEX = frozenset("0123456789abcdef")
MAX_TRACESTATE_MEMBERS = 32
SIMPLE_KEY = r"[a-z][a-z0-9_\-*/]{0,255}"
TENANT_KEY = r"[a-z0-9][a-z0-9_\-*/]{0,240}@[a-z][a-z0-9_\-*/]{0,13}"
KEY_PATTERN = re.compile(rf"^(?:{SIMPLE_KEY}|{TENANT_KEY})$")
VALUE_PATTERN = re.compile(r"^[\x20-\x2b\x2d-\x3c\x3e-\x7e]{0,255}[\x21-\x2b\x2d-\x3c\x3e-\x7e]$")


@dataclass(frozen=True)
class TraceContext:
    trace_id: str
    span_id: str
    sampled: bool = False
    tracestate: str = ""


class IdGenerator:
    def __init__(self, rng=None):
        self._rng = rng or random.SystemRandom()

    def trace_id(self):
        value = 0
        while value == 0:
            value = self._rng.getrandbits(128)
        return f"{value:032x}"

    def span_id(self):
        value = 0
        while value == 0:
            value = self._rng.getrandbits(64)
        return f"{value:016x}"


def _is_hex(value, length):
    return len(value) == length and all(char in HEX for char in value)


def parse_traceparent(header):
    if not isinstance(header, str):
        return None
    parts = header.strip().split("-")
    if len(parts) < 4:
        return None
    version, trace_id, span_id, flags = parts[:4]
    if not _is_hex(version, 2) or version == "ff":
        return None
    if not (_is_hex(trace_id, 32) and _is_hex(span_id, 16) and _is_hex(flags, 2)):
        return None
    if trace_id == "0" * 32 or span_id == "0" * 16:
        return None
    if version == "00" and len(parts) != 4:
        return None
    return TraceContext(trace_id, span_id, bool(int(flags, 16) & 1))


def format_traceparent(context):
    return f"00-{context.trace_id}-{context.span_id}-{'01' if context.sampled else '00'}"


def new_root(ids, sampled=True):
    return TraceContext(ids.trace_id(), ids.span_id(), sampled)


def child_context(parent, ids):
    return replace(parent, span_id=ids.span_id())


def parse_tracestate(value):
    members = []
    for item in value.split(","):
        item = item.strip(" \t")
        if not item:
            continue
        key, separator, member_value = item.partition("=")
        if not separator or not KEY_PATTERN.match(key) or not VALUE_PATTERN.match(member_value):
            return []
        if any(existing == key for existing, _ in members):
            return []
        members.append((key, member_value))
    if len(members) > MAX_TRACESTATE_MEMBERS:
        return []
    return members


def format_tracestate(members):
    return ",".join(f"{key}={value}" for key, value in members)


def tracestate_set(members, key, value):
    updated = [(key, value)] + [(k, v) for k, v in members if k != key]
    return updated[:MAX_TRACESTATE_MEMBERS]
