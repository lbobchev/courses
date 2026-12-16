import json
import re
from dataclasses import dataclass

VOLATILE_PATTERNS = (
    ("timestamp", re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?")),
    ("uuid", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)),
    ("epoch", re.compile(r"\b1[5-9]\d{8}(\d{3})?\b")),
    ("request id", re.compile(r"\breq_[A-Za-z0-9]{10,}\b")),
)


@dataclass(frozen=True)
class Divergence:
    section: str
    detail: str


def canonical_json(obj) -> str:
    # TODO(5): Serialize with sorted keys, compact separators and ensure_ascii=False.
    raise NotImplementedError


def strip_cache_control(obj):
    # TODO(7): Return a deep copy without any cache_control key.
    raise NotImplementedError


def find_volatile(text: str) -> list[tuple[str, str]]:
    # TODO(8): Find all VOLATILE_PATTERNS matches. Return (kind, text) in order of position.
    raise NotImplementedError


def _tool_divergence(prev_tools: list, curr_tools: list) -> Divergence | None:
    # TODO(9): Report tool added, removed, changed, or reordered, in this order.
    raise NotImplementedError


def diff_requests(prev: dict, curr: dict) -> Divergence | None:
    # TODO(9): Strip markers. Compare model, settings, tools, system, then messages (the old messages must be a prefix). Return the first Divergence or None.
    raise NotImplementedError
