import json
from collections import Counter

from .attack import attack_entry
from .models import SEVERITY_RANK


def build_report(findings):
    entries = []
    for finding in findings:
        entry = finding.to_dict()
        entry["attack"] = attack_entry(finding.technique)
        entries.append(entry)
    return {
        "total": len(entries),
        "by_rule": dict(sorted(Counter(f.rule for f in findings).items())),
        "by_technique": dict(sorted(Counter(f.technique for f in findings).items())),
        "findings": entries,
    }


def exit_code(findings, fail_on="medium"):
    threshold = SEVERITY_RANK[fail_on]
    return 1 if any(SEVERITY_RANK[f.severity] >= threshold for f in findings) else 0


def render_text(report):
    lines = [f"{report['total']} finding(s)"]
    for entry in report["findings"]:
        attack = entry["attack"]
        lines.append(f"[{entry['severity']}] {entry['time']} {entry['rule']} subject={entry['subject']} "
                     f"{attack['id']} {attack['name']}")
    return "\n".join(lines)


def render_json(report):
    return json.dumps(report, indent=2, sort_keys=True)
