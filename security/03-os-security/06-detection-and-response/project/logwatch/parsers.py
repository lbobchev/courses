import re
from datetime import datetime, timezone
from pathlib import Path

from .models import Event

AUTH_LINE = re.compile(r"^(?P<ts>\S+) (?P<host>\S+) (?P<proc>[\w.\-]+)(?:\[\d+\])?: (?P<msg>.*)$")
FAILED = re.compile(r"^Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+) port \d+")
ACCEPTED = re.compile(r"^Accepted (?P<method>\S+) for (?P<user>\S+) from (?P<ip>\S+) port \d+")
SUDO = re.compile(r"^(?P<user>\S+) : TTY=\S+ ; PWD=\S+ ; USER=(?P<target>\S+) ; COMMAND=(?P<command>.+)$")
GROUP_ADD = re.compile(r"^add '(?P<user>[^']+)' to group '(?P<group>[^']+)'$")
USER_ADD = re.compile(r"^new user: name=(?P<user>[^,\s]+)")
AUDIT_LINE = re.compile(r"^type=(?P<type>[A-Z_]+) msg=audit\((?P<epoch>\d+(?:\.\d+)?):\d+\): (?P<rest>.*)$")
AUDIT_FIELD = re.compile(r"(\w+)=(\"[^\"]*\"|[^\s'\"]+)")


def parse_auth_line(line, line_no):
    # TODO(1): split the line (timestamp, host, process, message) and return an Event for ssh_failed, ssh_accepted, command, group_add, user_added. Else None.
    return None


def parse_audit_line(line, line_no):
    # TODO(2): read type, epoch seconds and key=value fields. Return an Event for USER_CMD, USER_MGMT and ADD_USER. Else None.
    return None


def load_events(auth_path=None, audit_path=None):
    events = []
    for path, parse in ((auth_path, parse_auth_line), (audit_path, parse_audit_line)):
        if path is None:
            continue
        for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
            event = parse(line, number)
            if event is not None:
                events.append(event)
    return sorted(events, key=lambda e: (e.time, e.source, e.line_no))
