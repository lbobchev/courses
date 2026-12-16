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
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def strip_cache_control(obj):
    if isinstance(obj, dict):
        return {k: strip_cache_control(v) for k, v in obj.items() if k != "cache_control"}
    if isinstance(obj, list):
        return [strip_cache_control(v) for v in obj]
    return obj


def find_volatile(text: str) -> list[tuple[str, str]]:
    found = []
    for kind, pattern in VOLATILE_PATTERNS:
        for match in pattern.finditer(text):
            found.append((match.start(), kind, match.group(0)))
    found.sort()
    return [(kind, value) for _, kind, value in found]


def _tool_divergence(prev_tools: list, curr_tools: list) -> Divergence | None:
    prev = {t["name"]: canonical_json(t) for t in prev_tools}
    curr = {t["name"]: canonical_json(t) for t in curr_tools}
    for name in curr:
        if name not in prev:
            return Divergence("tools", f"tool added: {name}")
    for name in prev:
        if name not in curr:
            return Divergence("tools", f"tool removed: {name}")
    for name in prev:
        if prev[name] != curr[name]:
            return Divergence("tools", f"tool changed: {name}")
    if list(prev) != list(curr):
        return Divergence("tools", "tools reordered")
    return None


def diff_requests(prev: dict, curr: dict) -> Divergence | None:
    prev = strip_cache_control(prev)
    curr = strip_cache_control(curr)
    if prev.get("model") != curr.get("model"):
        return Divergence("model", f"{prev.get('model')} -> {curr.get('model')}")
    for key in ("thinking", "output_config"):
        if canonical_json(prev.get(key)) != canonical_json(curr.get(key)):
            return Divergence("settings", f"{key} changed")
    tools = _tool_divergence(prev.get("tools", []), curr.get("tools", []))
    if tools:
        return tools
    if canonical_json(prev.get("system")) != canonical_json(curr.get("system")):
        return Divergence("system", "system prompt changed")
    prev_messages = prev.get("messages", [])
    curr_messages = curr.get("messages", [])
    if len(curr_messages) < len(prev_messages):
        return Divergence("messages", "history is shorter than before")
    for index, message in enumerate(prev_messages):
        if canonical_json(message) != canonical_json(curr_messages[index]):
            return Divergence("messages", f"message {index} changed")
    return None
