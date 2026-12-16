import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

CAP_NAMES = (
    "CAP_CHOWN", "CAP_DAC_OVERRIDE", "CAP_DAC_READ_SEARCH", "CAP_FOWNER", "CAP_FSETID", "CAP_KILL",
    "CAP_SETGID", "CAP_SETUID", "CAP_SETPCAP", "CAP_LINUX_IMMUTABLE", "CAP_NET_BIND_SERVICE",
    "CAP_NET_BROADCAST", "CAP_NET_ADMIN", "CAP_NET_RAW", "CAP_IPC_LOCK", "CAP_IPC_OWNER",
    "CAP_SYS_MODULE", "CAP_SYS_RAWIO", "CAP_SYS_CHROOT", "CAP_SYS_PTRACE", "CAP_SYS_PACCT",
    "CAP_SYS_ADMIN", "CAP_SYS_BOOT", "CAP_SYS_NICE", "CAP_SYS_RESOURCE", "CAP_SYS_TIME",
    "CAP_SYS_TTY_CONFIG", "CAP_MKNOD", "CAP_LEASE", "CAP_AUDIT_WRITE", "CAP_AUDIT_CONTROL",
    "CAP_SETFCAP", "CAP_MAC_OVERRIDE", "CAP_MAC_ADMIN", "CAP_SYSLOG", "CAP_WAKE_ALARM",
    "CAP_BLOCK_SUSPEND", "CAP_AUDIT_READ", "CAP_PERFMON", "CAP_BPF", "CAP_CHECKPOINT_RESTORE",
)

ALLOW_ACTIONS = frozenset({"SCMP_ACT_ALLOW", "SCMP_ACT_LOG"})
KNOWN_ACTIONS = frozenset({
    "SCMP_ACT_KILL", "SCMP_ACT_KILL_PROCESS", "SCMP_ACT_KILL_THREAD", "SCMP_ACT_TRAP", "SCMP_ACT_ERRNO",
    "SCMP_ACT_TRACE", "SCMP_ACT_ALLOW", "SCMP_ACT_LOG", "SCMP_ACT_NOTIFY",
})

DANGEROUS = {
    "init_module": "high", "finit_module": "high", "delete_module": "high",
    "kexec_load": "high", "kexec_file_load": "high", "bpf": "high",
    "mount": "high", "umount2": "high", "pivot_root": "high", "chroot": "high",
    "setns": "high", "unshare": "high", "open_by_handle_at": "high", "reboot": "high",
    "swapon": "high", "swapoff": "high", "ptrace": "high", "process_vm_readv": "high",
    "process_vm_writev": "high", "userfaultfd": "high", "perf_event_open": "high",
    "keyctl": "high", "add_key": "high", "request_key": "high", "iopl": "high", "ioperm": "high",
    "personality": "medium", "acct": "medium", "settimeofday": "medium", "clock_settime": "medium",
    "clock_adjtime": "medium", "quotactl": "medium", "move_pages": "medium", "mbind": "medium",
}

SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    subject: str
    detail: str


def decode_caps(mask: str) -> list[str]:
    value = int(mask, 16)
    return [name for bit, name in enumerate(CAP_NAMES) if value >> bit & 1]


def parse_proc_status(text: str) -> dict[str, str]:
    fields = {}
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    return fields


def describe_status(text: str) -> dict:
    fields = parse_proc_status(text)
    return {
        "no_new_privs": fields.get("NoNewPrivs") == "1",
        "seccomp": int(fields["Seccomp"]) if "Seccomp" in fields else None,
        "caps_effective": decode_caps(fields.get("CapEff", "0")),
        "caps_bounding": decode_caps(fields.get("CapBnd", "0")),
    }


def kernel_features(proc_root: str = "/proc", lsm_path: str = "/sys/kernel/security/lsm") -> dict[str, bool]:
    root = Path(proc_root)
    status = parse_proc_status((root / "self" / "status").read_text(encoding="utf-8"))
    try:
        cgroup = (root / "self" / "cgroup").read_text(encoding="utf-8")
    except OSError:
        cgroup = ""
    try:
        lsm = Path(lsm_path).read_text(encoding="utf-8").strip().split(",")
    except OSError:
        lsm = []
    return {
        "seccomp": "Seccomp" in status,
        "no_new_privs": "NoNewPrivs" in status,
        "cgroup2": any(line.startswith("0::") for line in cgroup.splitlines()),
        "landlock": "landlock" in lsm,
    }


def validate_profile(profile) -> list[Finding]:
    if not isinstance(profile, dict) or not isinstance(profile.get("defaultAction"), str):
        return [Finding("SEC-000", "high", "profile", "defaultAction is missing or is not a string")]
    problems = []
    if profile["defaultAction"] not in KNOWN_ACTIONS:
        problems.append(Finding("SEC-000", "high", "defaultAction", f"unknown action {profile['defaultAction']}"))
    for index, rule in enumerate(profile.get("syscalls", [])):
        where = f"syscalls[{index}]"
        if not isinstance(rule, dict) or not rule.get("names") or not isinstance(rule.get("names"), list):
            problems.append(Finding("SEC-000", "high", where, "names must be a non-empty list"))
        elif rule.get("action") not in KNOWN_ACTIONS:
            problems.append(Finding("SEC-000", "high", where, f"unknown action {rule.get('action')}"))
    return problems


def check_default_action(profile: dict) -> list[Finding]:
    found = []
    action = profile["defaultAction"]
    if action in ALLOW_ACTIONS:
        found.append(Finding("SEC-001", "high", "defaultAction", f"{action} makes the profile a deny list"))
    if not profile.get("architectures"):
        found.append(Finding("SEC-003", "medium", "architectures", "no architectures are listed"))
    return found


def check_dangerous_syscalls(profile: dict) -> list[Finding]:
    found = []
    denied = set()
    for index, rule in enumerate(profile.get("syscalls", [])):
        allowed = rule["action"] in ALLOW_ACTIONS
        for name in rule["names"]:
            if not allowed and not rule.get("args"):
                denied.add(name)
            if name in DANGEROUS and allowed:
                if rule.get("args"):
                    found.append(Finding("SEC-006", "low", f"syscalls[{index}]", f"{name} is allowed with an argument filter"))
                else:
                    found.append(Finding("SEC-002", DANGEROUS[name], f"syscalls[{index}]", f"{name} is allowed"))
    if profile["defaultAction"] in ALLOW_ACTIONS:
        open_names = sorted(name for name in DANGEROUS if name not in denied)
        if open_names:
            found.append(Finding("SEC-004", "high", "syscalls", "dangerous calls not denied: " + ", ".join(open_names)))
    return found


def check_duplicates(profile: dict) -> list[Finding]:
    seen: dict[str, int] = {}
    found = []
    for index, rule in enumerate(profile.get("syscalls", [])):
        for name in rule["names"]:
            if name in seen and seen[name] != index:
                found.append(Finding("SEC-005", "medium", f"syscalls[{index}]", f"{name} is already in syscalls[{seen[name]}]"))
            seen.setdefault(name, index)
    return found


def check_profile(profile) -> list[Finding]:
    invalid = validate_profile(profile)
    if invalid:
        return invalid
    return check_default_action(profile) + check_dangerous_syscalls(profile) + check_duplicates(profile)


def render_report(findings: list[Finding]) -> str:
    ordered = sorted(findings, key=lambda f: (SEVERITY_RANK[f.severity], f.rule, f.subject))
    summary = {name: 0 for name in SEVERITY_RANK}
    for finding in ordered:
        summary[finding.severity] += 1
    summary["total"] = len(ordered)
    return json.dumps({"summary": summary, "findings": [asdict(f) for f in ordered]}, indent=2, sort_keys=True)


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--status":
        print(json.dumps(describe_status(Path("/proc/self/status").read_text(encoding="utf-8")), indent=2))
        return 0
    if len(argv) != 2:
        print("usage: isolation.py PROFILE.json | --status", file=sys.stderr)
        return 2
    try:
        profile = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"cannot read profile: {error}", file=sys.stderr)
        return 2
    findings = check_profile(profile)
    print(render_report(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
