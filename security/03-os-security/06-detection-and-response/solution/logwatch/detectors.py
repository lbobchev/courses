import re
from collections import defaultdict
from datetime import timedelta

from .models import Config, Finding

LOG_CLEARING = re.compile(
    r"journalctl\s.*--vacuum-(time|size|files)|"
    r"\b(truncate|shred|rm)\b.*\s/var/log/|"
    r">\s*/var/log/"
)


def _evidence(events):
    return tuple((e.source, e.line_no) for e in events)


def detect_brute_force(events, config):
    failures = defaultdict(list)
    accepted = defaultdict(list)
    for event in events:
        if event.kind == "ssh_failed":
            failures[event.fields["ip"]].append(event)
        elif event.kind == "ssh_accepted":
            accepted[event.fields["ip"]].append(event)
    window = timedelta(seconds=config.window_seconds)
    findings = []
    for ip, items in failures.items():
        best = None
        start = 0
        for end in range(len(items)):
            while items[end].time - items[start].time > window:
                start += 1
            if end - start + 1 >= config.failed_threshold and (best is None or end - start + 1 > best[1] - best[0] + 1):
                best = (start, end)
        if best is None:
            continue
        group = items[best[0]:best[1] + 1]
        users = sorted({e.fields["user"] for e in group})
        succeeded = any(group[0].time <= a.time <= group[-1].time + window for a in accepted.get(ip, []))
        spraying = len(users) >= config.spray_users
        findings.append(Finding(
            rule="brute_force",
            severity="high" if succeeded else "medium",
            technique="T1110.003" if spraying else "T1110.001",
            title="Many failed logins from one address",
            time=group[0].time,
            host=group[0].host,
            subject=ip,
            details={"failures": len(group), "users": users, "succeeded": succeeded},
            evidence=_evidence(group),
        ))
    return findings


def detect_new_sudo_user(events, config):
    created = {e.fields["user"] for e in events if e.kind == "user_added"}
    grouped = defaultdict(list)
    for event in events:
        if event.kind == "group_add" and event.fields["group"] in config.sudo_groups:
            grouped[(event.fields["user"], event.fields["group"])].append(event)
    findings = []
    for (user, group), items in grouped.items():
        new_account = user in created
        findings.append(Finding(
            rule="new_sudo_user",
            severity="high",
            technique="T1136.001" if new_account else "T1098",
            title="User added to an administrator group",
            time=items[0].time,
            host=items[0].host,
            subject=user,
            details={"group": group, "new_account": new_account},
            evidence=_evidence(items),
        ))
    return findings


def detect_odd_hour_login(events, config):
    findings = []
    for event in events:
        if event.kind != "ssh_accepted":
            continue
        hour = event.time.hour
        if config.work_start_hour <= hour < config.work_end_hour:
            continue
        findings.append(Finding(
            rule="odd_hour_login",
            severity="medium",
            technique="T1078",
            title="Login outside working hours",
            time=event.time,
            host=event.host,
            subject=event.fields["user"],
            details={"ip": event.fields["ip"], "hour": hour},
            evidence=_evidence([event]),
        ))
    return findings


def detect_log_cleared(events, config):
    grouped = defaultdict(list)
    for event in events:
        if event.kind == "command" and LOG_CLEARING.search(event.fields["command"]):
            grouped[event.fields["user"]].append(event)
    return [
        Finding(
            rule="log_cleared",
            severity="critical",
            technique="T1070.002",
            title="A command removed or emptied a system log",
            time=items[0].time,
            host=items[0].host,
            subject=user,
            details={"commands": sorted({e.fields["command"] for e in items})},
            evidence=_evidence(items),
        )
        for user, items in grouped.items()
    ]


DETECTORS = (detect_brute_force, detect_new_sudo_user, detect_odd_hour_login, detect_log_cleared)


def run_all(events, config=None):
    config = config or Config()
    findings = []
    for detector in DETECTORS:
        findings.extend(detector(events, config))
    return sorted(findings, key=lambda f: (f.time, f.rule, f.subject))
