import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    description: str
    pattern: re.Pattern
    group: int = 0


RULES = (
    Rule("aws-access-key-id", "AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    Rule("github-token", "GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36}\b")),
    Rule("slack-token", "Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    Rule("private-key-header", "Private key header", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
    Rule(
        "url-credentials",
        "Password inside a URL",
        re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s:/@]+:([^\s/@]+)@"),
        group=1,
    ),
    Rule(
        "bearer-token",
        "Bearer token",
        re.compile(r"(?i)\bbearer\s+([A-Za-z0-9._~+/-]{16,}=*)"),
        group=1,
    ),
    Rule(
        "generic-assignment",
        "Secret assigned to a name",
        re.compile(
            r"""(?i)\b(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?key|token)\b["']?\s*[:=]\s*["']([^"'\s]{8,})["']"""
        ),
        group=1,
    ),
)

PLACEHOLDER_PREFIXES = ("$", "<", "{", "%")


def is_placeholder(value):
    lowered = value.lower()
    if value.startswith(PLACEHOLDER_PREFIXES):
        return True
    if "example" in lowered or "changeme" in lowered or "placeholder" in lowered:
        return True
    return len(set(value)) == 1
