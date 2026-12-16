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
    match = AUTH_LINE.match(line.strip())
    if not match:
        return None
    try:
        when = datetime.fromisoformat(match["ts"])
    except ValueError:
        return None
    host, message = match["host"], match["msg"]
    for kind, pattern in (("ssh_failed", FAILED), ("ssh_accepted", ACCEPTED), ("command", SUDO),
                          ("group_add", GROUP_ADD), ("user_added", USER_ADD)):
        found = pattern.match(message)
        if found:
            return Event(when, host, "auth", kind, line_no, found.groupdict())
    return None


def parse_audit_line(line, line_no):
    match = AUDIT_LINE.match(line.strip())
    if not match:
        return None
    when = datetime.fromtimestamp(float(match["epoch"]), tz=timezone.utc)
    values = {key: value.strip('"') for key, value in AUDIT_FIELD.findall(match["rest"])}
    host = values.get("hostname", "")
    if match["type"] == "USER_CMD" and "cmd" in values:
        fields = {"user": values.get("acct", ""), "target": "root", "command": values["cmd"]}
        return Event(when, host, "audit", "command", line_no, fields)
    if match["type"] == "USER_MGMT" and values.get("op") == "add-user-to-group":
        return Event(when, host, "audit", "group_add", line_no,
                     {"user": values.get("acct", ""), "group": values.get("grp", "")})
    if match["type"] == "ADD_USER":
        return Event(when, host, "audit", "user_added", line_no, {"user": values.get("acct", "")})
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
