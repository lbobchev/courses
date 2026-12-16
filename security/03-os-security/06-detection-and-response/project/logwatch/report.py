import json
from collections import Counter

from .attack import attack_entry
from .models import SEVERITY_RANK


def build_report(findings):
    # TODO(6): add the ATT&CK entry to each finding dict; count findings by rule and by technique.
    return {"total": 0, "by_rule": {}, "by_technique": {}, "findings": []}


def exit_code(findings, fail_on="medium"):
    # TODO(6): return 1 when a finding has at least the fail_on severity.
    return 0


def render_text(report):
    lines = [f"{report['total']} finding(s)"]
    for entry in report["findings"]:
        attack = entry["attack"]
        lines.append(f"[{entry['severity']}] {entry['time']} {entry['rule']} subject={entry['subject']} "
                     f"{attack['id']} {attack['name']}")
    return "\n".join(lines)


def render_json(report):
    return json.dumps(report, indent=2, sort_keys=True)
