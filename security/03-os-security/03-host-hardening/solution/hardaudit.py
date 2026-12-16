import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    target: str
    message: str
    fix: str


def parse_seconds(value: str) -> int | None:
    match = re.fullmatch(r"(\d+)([smhdw]?)", value.strip().lower())
    if not match:
        return None
    units = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
    return int(match.group(1)) * units[match.group(2)]


def parse_sshd_config(text: str) -> dict[str, str]:
    options: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = re.split(r"[\s=]+", line, maxsplit=1)
        key = parts[0].lower()
        if key == "match":
            break
        value = parts[1].strip() if len(parts) > 1 else ""
        options.setdefault(key, value)
    return options


WEAK_KEX = ("diffie-hellman-group1-sha1", "diffie-hellman-group14-sha1", "diffie-hellman-group-exchange-sha1")
PQ_KEX = ("mlkem768x25519-sha256", "sntrup761x25519-sha512", "sntrup761x25519-sha512@openssh.com")


def _items(value: str) -> list[str]:
    return [item for item in value.split(",") if item]


def check_sshd(text: str, target: str = "sshd_config") -> list[Finding]:
    options = parse_sshd_config(text)
    found: list[Finding] = []

    def add(rule, severity, message, fix):
        found.append(Finding(rule, severity, target, message, fix))

    if options.get("permitrootlogin", "prohibit-password").lower() == "yes":
        add("SSH-001", "high", "root can log in with a password", "PermitRootLogin no")
    if options.get("passwordauthentication", "yes").lower() != "no":
        add("SSH-002", "high", "password authentication is on", "PasswordAuthentication no")
    if options.get("permitemptypasswords", "no").lower() == "yes":
        add("SSH-003", "critical", "empty passwords are allowed", "PermitEmptyPasswords no")
    if options.get("x11forwarding", "no").lower() == "yes":
        add("SSH-004", "low", "X11 forwarding is on", "X11Forwarding no")
    tries = options.get("maxauthtries", "6")
    if not tries.isdigit() or int(tries) > 4:
        add("SSH-005", "medium", f"MaxAuthTries is {tries}", "MaxAuthTries 4")
    grace = parse_seconds(options.get("logingracetime", "120"))
    if grace is None or grace > 60 or grace == 0:
        add("SSH-006", "low", "LoginGraceTime is above 60 seconds or off", "LoginGraceTime 30")
    kex = options.get("kexalgorithms")
    if kex is not None:
        listed = _items(kex.lstrip("+-^"))
        weak = [name for name in listed if name in WEAK_KEX]
        if weak and not kex.startswith("-"):
            add("SSH-007", "high", "weak key exchange: " + ", ".join(weak), "remove the SHA-1 key exchange methods")
        elif kex and kex[0] not in "+-^" and not any(name in PQ_KEX for name in listed):
            add("SSH-007", "medium", "no post-quantum key exchange in the list", "add mlkem768x25519-sha256")
    cipher_weak = [c for c in _items(options.get("ciphers", "").lstrip("+-^")) if c.endswith("-cbc") or "3des" in c or "arcfour" in c]
    if cipher_weak:
        add("SSH-008", "medium", "weak ciphers: " + ", ".join(cipher_weak), "use chacha20-poly1305 or AES-GCM")
    mac_weak = [m for m in _items(options.get("macs", "").lstrip("+-^")) if "md5" in m or m.endswith("-96") or "umac-64" in m]
    if mac_weak:
        add("SSH-009", "medium", "weak MACs: " + ", ".join(mac_weak), "use the -etm SHA-2 MACs")
    if "allowusers" not in options and "allowgroups" not in options:
        add("SSH-010", "low", "no AllowUsers or AllowGroups list", "AllowGroups ssh-users")
    if options.get("permituserenvironment", "no").lower() == "yes":
        add("SSH-011", "high", "users can set the environment", "PermitUserEnvironment no")
    if options.get("persourcepenalties", "yes").lower() == "no":
        add("SSH-012", "medium", "penalties for abusive clients are off", "remove the PerSourcePenalties line")
    if options.get("strictmodes", "yes").lower() == "no":
        add("SSH-013", "medium", "StrictModes is off", "StrictModes yes")
    interval = options.get("clientaliveinterval", "0")
    count = options.get("clientalivecountmax", "3")
    if not interval.isdigit() or int(interval) == 0 or not count.isdigit() or int(count) > 3:
        add("SSH-014", "low", "idle sessions are not closed", "ClientAliveInterval 300 and ClientAliveCountMax 2")
    return found


def parse_sysctl(text: str) -> dict[str, str]:
    values = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")) or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip().replace("/", ".")] = value.strip()
    return values


SYSCTL_POLICY = (
    ("SYS-001", "kernel.kptr_restrict", ">=", 1, "medium", "kernel addresses are visible to users"),
    ("SYS-002", "kernel.dmesg_restrict", "==", 1, "low", "users can read the kernel log"),
    ("SYS-003", "kernel.randomize_va_space", "==", 2, "high", "address space randomization is not full"),
    ("SYS-004", "kernel.unprivileged_bpf_disabled", ">=", 1, "medium", "unprivileged users can use bpf()"),
    ("SYS-005", "fs.protected_symlinks", "==", 1, "medium", "symlink following in sticky directories is not limited"),
    ("SYS-006", "fs.protected_hardlinks", "==", 1, "medium", "hard link creation is not limited"),
    ("SYS-007", "fs.suid_dumpable", "==", 0, "medium", "privileged processes can dump core"),
    ("SYS-008", "net.ipv4.conf.all.rp_filter", ">=", 1, "medium", "reverse path filtering is off"),
    ("SYS-009", "net.ipv4.conf.all.accept_redirects", "==", 0, "medium", "ICMP redirects are accepted"),
    ("SYS-010", "net.ipv4.conf.all.send_redirects", "==", 0, "low", "this host sends ICMP redirects"),
    ("SYS-011", "net.ipv4.conf.all.accept_source_route", "==", 0, "medium", "source routed packets are accepted"),
    ("SYS-012", "net.ipv4.tcp_syncookies", ">=", 1, "medium", "SYN cookies are off"),
    ("SYS-013", "net.ipv4.conf.all.log_martians", "==", 1, "low", "impossible source addresses are not logged"),
    ("SYS-014", "net.ipv4.ip_forward", "==", 0, "medium", "IP forwarding is on"),
    ("SYS-015", "fs.protected_regular", ">=", 1, "low", "writes to foreign files in sticky directories are not limited"),
    ("SYS-016", "kernel.perf_event_paranoid", ">=", 2, "low", "users can use wide perf events"),
)


def check_sysctl(text: str, target: str = "sysctl") -> list[Finding]:
    values = parse_sysctl(text)
    found = []
    for rule, key, op, expected, severity, message in SYSCTL_POLICY:
        raw = values.get(key)
        fix = f"{key} = {expected}"
        if raw is None:
            found.append(Finding(rule, severity, target, f"{key} is not set", fix))
            continue
        try:
            number = int(raw)
        except ValueError:
            found.append(Finding(rule, severity, target, f"{key} has the value {raw!r}", fix))
            continue
        ok = number == expected if op == "==" else number >= expected
        if not ok:
            found.append(Finding(rule, severity, target, f"{message} ({key} = {number})", fix))
    return found


def parse_unit(text: str) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = sections.setdefault(line[1:-1], {})
            continue
        if current is None or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if value == "":
            current.pop(key, None)
        elif key in ("CapabilityBoundingSet", "SystemCallFilter", "RestrictAddressFamilies") and key in current:
            current[key] += " " + value
        else:
            current[key] = value
    return sections


YES = frozenset({"yes", "true", "1", "on"})
MUST_BE_YES = (
    ("UNIT-001", "NoNewPrivileges", "high"),
    ("UNIT-004", "PrivateTmp", "medium"),
    ("UNIT-005", "PrivateDevices", "medium"),
    ("UNIT-010", "ProtectKernelTunables", "medium"),
    ("UNIT-011", "ProtectKernelModules", "medium"),
    ("UNIT-012", "ProtectKernelLogs", "medium"),
    ("UNIT-013", "ProtectControlGroups", "medium"),
    ("UNIT-014", "LockPersonality", "low"),
    ("UNIT-015", "RestrictRealtime", "low"),
    ("UNIT-016", "RestrictSUIDSGID", "medium"),
    ("UNIT-017", "MemoryDenyWriteExecute", "medium"),
)


def check_unit(text: str, target: str = "unit") -> list[Finding]:
    service = parse_unit(text).get("Service", {})
    found = []

    def add(rule, severity, message, fix):
        found.append(Finding(rule, severity, target, message, fix))

    for rule, key, severity in MUST_BE_YES:
        if service.get(key, "no").lower() not in YES:
            add(rule, severity, f"{key} is not enabled", f"{key}=yes")
    if service.get("ProtectSystem", "no").lower() != "strict":
        add("UNIT-002", "medium", "ProtectSystem is not strict", "ProtectSystem=strict")
    if service.get("ProtectHome", "no").lower() not in YES | {"read-only", "tmpfs"}:
        add("UNIT-003", "medium", "home directories are visible", "ProtectHome=yes")
    user = service.get("User", "root")
    if user in ("root", "0") and service.get("DynamicUser", "no").lower() not in YES:
        add("UNIT-006", "high", "the service runs as root", "User=svc-name or DynamicUser=yes")
    bounding = service.get("CapabilityBoundingSet")
    if bounding is None or bounding.startswith("~") or "CAP_SYS_ADMIN" in bounding.split():
        add("UNIT-007", "high", "the capability bounding set is not a short allow list", "CapabilityBoundingSet=")
    if "RestrictAddressFamilies" not in service:
        add("UNIT-008", "medium", "socket address families are not restricted", "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6")
    if "@system-service" not in service.get("SystemCallFilter", "").split():
        add("UNIT-009", "medium", "no system call allow list", "SystemCallFilter=@system-service")
    if "RestrictNamespaces" not in service:
        add("UNIT-018", "medium", "namespace creation is not restricted", "RestrictNamespaces=yes")
    if service.get("SystemCallArchitectures") != "native":
        add("UNIT-019", "low", "non-native system call ABIs are allowed", "SystemCallArchitectures=native")
    if service.get("UMask") not in ("0027", "027", "0077", "077"):
        add("UNIT-020", "low", "the UMask is not 0027 or stricter", "UMask=0077")
    return found


def render_report(findings: list[Finding]) -> str:
    ordered = sorted(findings, key=lambda f: (SEVERITY_RANK[f.severity], f.rule, f.target))
    summary = {name: 0 for name in SEVERITY_RANK}
    for finding in ordered:
        summary[finding.severity] += 1
    summary["total"] = len(ordered)
    return json.dumps(
        {"tool": "hardaudit", "summary": summary, "findings": [asdict(f) for f in ordered]},
        indent=2,
        sort_keys=True,
    )


def audit_files(sshd: Path | None, sysctl: Path | None, unit: Path | None) -> list[Finding]:
    found: list[Finding] = []
    if sshd:
        found += check_sshd(sshd.read_text(encoding="utf-8"), sshd.name)
    if sysctl:
        found += check_sysctl(sysctl.read_text(encoding="utf-8"), sysctl.name)
    if unit:
        found += check_unit(unit.read_text(encoding="utf-8"), unit.name)
    return found


def main(argv: list[str]) -> int:
    paths = {"--sshd": None, "--sysctl": None, "--unit": None}
    fail_on = "low"
    args = argv[1:]
    while args:
        flag = args.pop(0)
        if flag in paths and args:
            paths[flag] = Path(args.pop(0))
        elif flag == "--fail-on" and args and args[0] in SEVERITY_RANK:
            fail_on = args.pop(0)
        else:
            print("usage: hardaudit.py [--sshd F] [--sysctl F] [--unit F] [--fail-on SEVERITY]", file=sys.stderr)
            return 2
    try:
        findings = audit_files(paths["--sshd"], paths["--sysctl"], paths["--unit"])
    except OSError as error:
        print(f"cannot read file: {error}", file=sys.stderr)
        return 2
    print(render_report(findings))
    limit = SEVERITY_RANK[fail_on]
    return 1 if any(SEVERITY_RANK[f.severity] <= limit for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
