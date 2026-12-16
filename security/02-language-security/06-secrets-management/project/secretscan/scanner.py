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

    # TODO(4): return True when a path glob matches (fnmatch.fnmatchcase), the rule id is listed,
    # or one of the texts is a substring of line_text.
    def allows(self, path, rule, line_text):
        return False


def mixes_letters_and_digits(token):
    return any(c.isdigit() for c in token) and any(c.isalpha() for c in token)


def preview(secret):
    return f"{secret[:2]}...({len(secret)} chars)"


# TODO(4): parse lines "path:<glob>", "rule:<id>", "text:<substring>". Skip blank lines and
# lines that start with "#". Raise ValueError for a bad line or an unknown kind.
def parse_allowlist(text):
    raise NotImplementedError("TODO(4)")


# TODO(2): for each line (numbers start at 1), skip lines with INLINE_IGNORE, apply every rule in RULES,
# ignore placeholders for "generic-assignment", skip allowed findings, and add Finding(path, number, rule.id, preview(secret)).
# TODO(3): then look at each TOKEN match that no rule covered. Report "high-entropy" when the token mixes
# letters and digits, is not a placeholder, and has an entropy of at least threshold.
def scan_text(text, path="<text>", allow=None, threshold=DEFAULT_THRESHOLD):
    return []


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


# TODO(5): scan every file of every root with iter_files and read_text_file. Skip files that return None.
# Return the findings in walk order.
def scan_paths(roots, allow=None, threshold=DEFAULT_THRESHOLD):
    raise NotImplementedError("TODO(5)")
