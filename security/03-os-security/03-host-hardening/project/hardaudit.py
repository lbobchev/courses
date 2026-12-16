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
    # TODO(1): parse a number with an optional unit s, m, h, d, w; return seconds, or None when the text is not valid
    return None


def parse_sshd_config(text: str) -> dict[str, str]:
    # TODO(2): keywords are case insensitive; the first value wins; stop at a Match line; accept a space or = as separator; skip comments
    return {}


WEAK_KEX = ("diffie-hellman-group1-sha1", "diffie-hellman-group14-sha1", "diffie-hellman-group-exchange-sha1")
PQ_KEX = ("mlkem768x25519-sha256", "sntrup761x25519-sha512", "sntrup761x25519-sha512@openssh.com")


def _items(value: str) -> list[str]:
    return [item for item in value.split(",") if item]


def check_sshd(text: str, target: str = "sshd_config") -> list[Finding]:
    options = parse_sshd_config(text)
    found: list[Finding] = []

    def add(rule, severity, message, fix):
        found.append(Finding(rule, severity, target, message, fix))

    # TODO(3): SSH-001 to SSH-006 (root login, passwords, empty passwords, X11, MaxAuthTries, LoginGraceTime)
    # TODO(4): SSH-007 to SSH-009 (key exchange with post-quantum check, ciphers, MACs)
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
    # TODO(5): read key = value lines; skip comments and lines without =; write / in a key as a dot
    return {}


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
    # TODO(6): for each row of SYSCTL_POLICY report a missing key, a value that is not a number, or a value that fails the test
    return found


def parse_unit(text: str) -> dict[str, dict[str, str]]:
    # TODO(7): return {section: {key: value}}; an empty value resets the key; join repeated CapabilityBoundingSet, SystemCallFilter, RestrictAddressFamilies with a space
    return {}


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
    found = []
    # TODO(8): apply UNIT-001 to UNIT-020 to the [Service] section; see the table in the README
    return found


def render_report(findings: list[Finding]) -> str:
    # TODO(9): return JSON with the keys tool, summary and findings; sort the findings by severity, rule, target
    return "{}"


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
