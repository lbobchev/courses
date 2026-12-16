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
    # TODO(1): split on "-"; check version (not "ff"), trace-id (32 hex), parent-id (16 hex), flags (2 hex)
    # TODO(1): lower-case hex only; all-zero ids are invalid; version "00" has exactly 4 fields
    # TODO(1): return TraceContext with sampled = lowest bit of flags, or None for bad input
    return None


def format_traceparent(context):
    # TODO(2): return "00-<trace_id>-<span_id>-<flags>" with flags 01 when sampled, else 00
    return ""


def new_root(ids, sampled=True):
    return TraceContext(ids.trace_id(), ids.span_id(), sampled)


def child_context(parent, ids):
    # TODO(2): same trace_id, sampled and tracestate as parent; a new span_id from ids
    return parent


def parse_tracestate(value):
    # TODO(3): split on ",", trim spaces and tabs, skip empty members
    # TODO(3): validate each key with KEY_PATTERN and each value with VALUE_PATTERN
    # TODO(3): discard the whole header (return []) on an invalid member, a duplicate key, or more than 32 members
    return []


def format_tracestate(members):
    return ",".join(f"{key}={value}" for key, value in members)


def tracestate_set(members, key, value):
    # TODO(3): return a new list with (key, value) first and the old entry for key removed; keep at most 32 members
    return list(members)
