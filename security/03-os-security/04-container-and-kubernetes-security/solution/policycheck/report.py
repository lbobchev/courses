import json

from .finding import SEVERITIES, severity_rank


def build_report(findings):
    ordered = sorted(findings, key=lambda f: (-severity_rank(f.severity), f.rule_id, f.location))
    counts = {severity: 0 for severity in SEVERITIES}
    for finding in ordered:
        counts[finding.severity] += 1
    return {
        "total": len(ordered),
        "by_severity": counts,
        "findings": [finding.to_dict() for finding in ordered],
    }


def exit_code(findings, fail_on="high"):
    threshold = severity_rank(fail_on)
    return 1 if any(severity_rank(f.severity) >= threshold for f in findings) else 0


def render_json(report):
    return json.dumps(report, indent=2, sort_keys=True)
