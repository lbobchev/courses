import json
import os
import re
import stat
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

PRIVATE_KEY_NAMES = frozenset({"id_rsa", "id_ecdsa", "id_ed25519"})
KEY_HEADER = re.compile(rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    path: str
    detail: str


def mode_string(mode: int) -> str:
    # TODO(1): build the ls style string: type letter, then rwx for owner, group, others; use s/S, s/S, t/T for the special bits
    return ""


def apply_umask(requested: int, umask: int) -> int:
    # TODO(2): clear the bits of the umask from the requested mode
    return requested


def umask_findings(umask: int) -> list[Finding]:
    # TODO(3): PERM-006 (medium) if group or others can write, PERM-007 (low) if others can read
    return []


def walk_entries(root: Path):
    root = Path(root)
    yield ".", os.lstat(root), root
    stack = [(root, "")]
    while stack:
        directory, prefix = stack.pop()
        with os.scandir(directory) as it:
            entries = sorted(it, key=lambda e: e.name)
        subdirs = []
        for entry in entries:
            rel = f"{prefix}{entry.name}"
            st = entry.stat(follow_symlinks=False)
            yield rel, st, Path(entry.path)
            if stat.S_ISDIR(st.st_mode):
                subdirs.append((Path(entry.path), rel + "/"))
        stack.extend(reversed(subdirs))


def check_world_writable(rel: str, st: os.stat_result) -> list[Finding]:
    # TODO(4): PERM-001 for a world-writable regular file, PERM-002 for a world-writable directory without the sticky bit
    return []


def check_special_bits(rel: str, st: os.stat_result, setuid_allowlist: frozenset[str]) -> list[Finding]:
    # TODO(5): PERM-003 for setuid and PERM-004 for setgid executable files; skip paths in the allowlist
    return []


def looks_like_private_key(name: str, path: Path) -> bool:
    if name in PRIVATE_KEY_NAMES:
        return True
    try:
        with open(path, "rb") as handle:
            head = handle.read(4096)
    except OSError:
        return False
    return KEY_HEADER.search(head) is not None


def check_private_key(rel: str, st: os.stat_result, path: Path) -> list[Finding]:
    # TODO(6): PERM-005 (critical) for a private key that group or others can access
    return []


def audit_tree(root, setuid_allowlist=frozenset()) -> list[Finding]:
    found: list[Finding] = []
    for rel, st, path in walk_entries(Path(root)):
        found += check_world_writable(rel, st)
        found += check_special_bits(rel, st, frozenset(setuid_allowlist))
        found += check_private_key(rel, st, path)
    return found


SUDO_LINE = re.compile(r"^\s*(?P<who>\S+)\s+(?P<host>\S+)\s*=\s*(?P<rest>.+)$")


def lint_sudoers(text: str) -> list[Finding]:
    # TODO(7): SUDO-001 for NOPASSWD with ALL, SUDO-002 for a wildcard in a command; skip comments and Defaults
    return []


SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def render_report(findings: list[Finding]) -> str:
    # TODO(8): return JSON text with summary counts and findings sorted by severity, rule, path
    return "{}"


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: permaudit.py ROOT [--allow-setuid PATH]... [--sudoers FILE]", file=sys.stderr)
        return 2
    allow = set()
    sudoers = None
    args = argv[2:]
    while args:
        flag = args.pop(0)
        if flag == "--allow-setuid" and args:
            allow.add(args.pop(0))
        elif flag == "--sudoers" and args:
            sudoers = args.pop(0)
        else:
            print(f"unknown argument: {flag}", file=sys.stderr)
            return 2
    findings = audit_tree(argv[1], allow)
    if sudoers:
        findings += lint_sudoers(Path(sudoers).read_text(encoding="utf-8"))
    print(render_report(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
