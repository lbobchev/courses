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
    kinds = {
        stat.S_IFDIR: "d",
        stat.S_IFLNK: "l",
        stat.S_IFREG: "-",
        stat.S_IFCHR: "c",
        stat.S_IFBLK: "b",
        stat.S_IFIFO: "p",
        stat.S_IFSOCK: "s",
    }
    out = [kinds.get(stat.S_IFMT(mode), "?")]
    classes = (
        (stat.S_IRUSR, stat.S_IWUSR, stat.S_IXUSR, stat.S_ISUID, "s", "S"),
        (stat.S_IRGRP, stat.S_IWGRP, stat.S_IXGRP, stat.S_ISGID, "s", "S"),
        (stat.S_IROTH, stat.S_IWOTH, stat.S_IXOTH, stat.S_ISVTX, "t", "T"),
    )
    for r, w, x, special, on, off in classes:
        out.append("r" if mode & r else "-")
        out.append("w" if mode & w else "-")
        if mode & special:
            out.append(on if mode & x else off)
        else:
            out.append("x" if mode & x else "-")
    return "".join(out)


def apply_umask(requested: int, umask: int) -> int:
    return requested & ~umask & 0o7777


def umask_findings(umask: int) -> list[Finding]:
    found = []
    if umask & 0o022 != 0o022:
        found.append(Finding("PERM-006", "medium", "umask", f"umask {umask:04o} lets new files be writable by group or others"))
    if umask & 0o007 != 0o007:
        found.append(Finding("PERM-007", "low", "umask", f"umask {umask:04o} lets others read new files"))
    return found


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
    mode = st.st_mode
    if stat.S_ISLNK(mode) or not mode & stat.S_IWOTH:
        return []
    if stat.S_ISDIR(mode):
        if mode & stat.S_ISVTX:
            return []
        return [Finding("PERM-002", "high", rel, f"world-writable directory without sticky bit ({mode_string(mode)})")]
    if stat.S_ISREG(mode):
        return [Finding("PERM-001", "high", rel, f"world-writable file ({mode_string(mode)})")]
    return []


def check_special_bits(rel: str, st: os.stat_result, setuid_allowlist: frozenset[str]) -> list[Finding]:
    mode = st.st_mode
    if not stat.S_ISREG(mode):
        return []
    found = []
    if mode & stat.S_ISUID and rel not in setuid_allowlist:
        found.append(Finding("PERM-003", "high", rel, f"setuid file ({mode_string(mode)})"))
    if mode & stat.S_ISGID and mode & stat.S_IXGRP and rel not in setuid_allowlist:
        found.append(Finding("PERM-004", "medium", rel, f"setgid file ({mode_string(mode)})"))
    return found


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
    if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o077 == 0:
        return []
    if not looks_like_private_key(path.name, path):
        return []
    return [Finding("PERM-005", "critical", rel, f"private key readable by group or others ({mode_string(st.st_mode)})")]


def audit_tree(root, setuid_allowlist=frozenset()) -> list[Finding]:
    found: list[Finding] = []
    for rel, st, path in walk_entries(Path(root)):
        found += check_world_writable(rel, st)
        found += check_special_bits(rel, st, frozenset(setuid_allowlist))
        found += check_private_key(rel, st, path)
    return found


SUDO_LINE = re.compile(r"^\s*(?P<who>\S+)\s+(?P<host>\S+)\s*=\s*(?P<rest>.+)$")


def lint_sudoers(text: str) -> list[Finding]:
    found = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith(("Defaults", "User_Alias", "Cmnd_Alias", "Host_Alias", "Runas_Alias")):
            continue
        match = SUDO_LINE.match(line)
        if not match:
            continue
        where = f"line {number}"
        nopasswd = False
        for spec in match.group("rest").split(","):
            spec = re.sub(r"^\s*\([^)]*\)\s*", "", spec)
            tags = re.match(r"^\s*(?:[A-Z_]+:\s*)+", spec)
            if tags:
                names = re.findall(r"([A-Z_]+):", tags.group(0))
                if "NOPASSWD" in names:
                    nopasswd = True
                if "PASSWD" in names:
                    nopasswd = False
                spec = spec[tags.end():]
            command = spec.strip()
            if nopasswd and command == "ALL":
                found.append(Finding("SUDO-001", "high", where, "NOPASSWD rule for ALL commands"))
            elif "*" in command:
                found.append(Finding("SUDO-002", "medium", where, f"wildcard in command: {command}"))
    return found


SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def render_report(findings: list[Finding]) -> str:
    ordered = sorted(findings, key=lambda f: (SEVERITY_RANK[f.severity], f.rule, f.path))
    summary = {name: 0 for name in SEVERITY_RANK}
    for finding in ordered:
        summary[finding.severity] += 1
    summary["total"] = len(ordered)
    return json.dumps({"summary": summary, "findings": [asdict(f) for f in ordered]}, indent=2, sort_keys=True)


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
