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
    # TODO(3): sliding window per address; T1110.001 or T1110.003; high severity when a login from that address follows.
    return []


def detect_new_sudo_user(events, config):
    # TODO(4): one finding for each (user, group) in config.sudo_groups; T1136.001 for an account that the logs show as new, else T1098.
    return []


def detect_odd_hour_login(events, config):
    # TODO(5): accepted logins whose hour is outside the working hours; T1078.
    return []


def detect_log_cleared(events, config):
    # TODO(4): one finding for each user whose command matches LOG_CLEARING; T1070.002; critical.
    return []


DETECTORS = (detect_brute_force, detect_new_sudo_user, detect_odd_hour_login, detect_log_cleared)


def run_all(events, config=None):
    config = config or Config()
    findings = []
    for detector in DETECTORS:
        findings.extend(detector(events, config))
    return sorted(findings, key=lambda f: (f.time, f.rule, f.subject))
