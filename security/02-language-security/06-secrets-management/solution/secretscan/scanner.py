import fnmatch
import os
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from .entropy import shannon_entropy
from .rules import RULES, is_placeholder

TOKEN = re.compile(r"[A-Za-z0-9+/=_-]{20,}")
DEFAULT_THRESHOLD = 4.0
MAX_FILE_BYTES = 1_048_576
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv"}
INLINE_IGNORE = "secretscan:ignore"


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str
    preview: str

    def format(self):
        return f"{self.path}:{self.line}: {self.rule}: {self.preview}"


@dataclass(frozen=True)
class Allowlist:
    paths: tuple = field(default_factory=tuple)
    rules: frozenset = field(default_factory=frozenset)
    texts: tuple = field(default_factory=tuple)

    def allows(self, path, rule, line_text):
        if any(fnmatch.fnmatchcase(path, pattern) for pattern in self.paths):
            return True
        if rule in self.rules:
            return True
        return any(text in line_text for text in self.texts)


def mixes_letters_and_digits(token):
    return any(c.isdigit() for c in token) and any(c.isalpha() for c in token)


def preview(secret):
    return f"{secret[:2]}...({len(secret)} chars)"


def parse_allowlist(text):
    paths, rules, texts = [], set(), []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        kind, sep, value = line.partition(":")
        if not sep or not value:
            raise ValueError(f"bad allowlist line: {raw!r}")
        if kind == "path":
            paths.append(value)
        elif kind == "rule":
            rules.add(value)
        elif kind == "text":
            texts.append(value)
        else:
            raise ValueError(f"unknown allowlist kind: {kind!r}")
    return Allowlist(tuple(paths), frozenset(rules), tuple(texts))


def scan_text(text, path="<text>", allow=None, threshold=DEFAULT_THRESHOLD):
    allow = allow or Allowlist()
    findings = []
    for number, line in enumerate(text.splitlines(), start=1):
        if INLINE_IGNORE in line:
            continue
        spans = []
        for rule in RULES:
            for match in rule.pattern.finditer(line):
                secret = match.group(rule.group)
                if rule.id == "generic-assignment" and is_placeholder(secret):
                    continue
                spans.append(match.span())
                if not allow.allows(path, rule.id, line):
                    findings.append(Finding(path, number, rule.id, preview(secret)))
        for match in TOKEN.finditer(line):
            token = match.group(0)
            if any(start <= match.start() and match.end() <= end for start, end in spans):
                continue
            if not mixes_letters_and_digits(token) or is_placeholder(token) or shannon_entropy(token) < threshold:
                continue
            if not allow.allows(path, "high-entropy", line):
                findings.append(Finding(path, number, "high-entropy", preview(token)))
    return findings


def iter_files(root):
    if os.path.isfile(root):
        yield root, os.path.basename(root)
        return
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            full = os.path.join(current, name)
            yield full, PurePosixPath(*os.path.relpath(full, root).split(os.sep)).as_posix()


def read_text_file(full):
    if os.path.islink(full) or os.path.getsize(full) > MAX_FILE_BYTES:
        return None
    with open(full, "rb") as handle:
        data = handle.read()
    if b"\0" in data[:1024]:
        return None
    return data.decode("utf-8", errors="replace")


def scan_paths(roots, allow=None, threshold=DEFAULT_THRESHOLD):
    allow = allow or Allowlist()
    findings = []
    for root in roots:
        for full, rel in iter_files(root):
            text = read_text_file(full)
            if text is not None:
                findings.extend(scan_text(text, rel, allow, threshold))
    return findings
