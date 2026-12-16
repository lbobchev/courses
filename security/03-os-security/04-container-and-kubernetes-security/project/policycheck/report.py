import json

from .finding import SEVERITIES, severity_rank


def build_report(findings):
    # TODO(7): sort by severity (high first), then rule id, then location; count by severity.
    return {"total": 0, "by_severity": {}, "findings": []}


def exit_code(findings, fail_on="high"):
    # TODO(7): return 1 when a finding has at least the fail_on severity, else 0.
    return 0


def render_json(report):
    return json.dumps(report, indent=2, sort_keys=True)
