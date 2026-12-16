import json

from .model import SEVERITY_RANK, STATUSES

GAPS = ("fail", "missing")
STATUS_ORDER = {"fail": 0, "missing": 0, "pass": 1, "unmanaged": 2}


def summarize(host, baseline_name, results):
    # TODO(4): count the statuses, compute the score, and order the results: gaps by severity, then pass, then unmanaged.
    return {"host": host, "baseline": baseline_name, "counts": {}, "score": 0.0, "results": []}


def exit_code(results, fail_on="high"):
    # TODO(4): return 1 when a fail or missing result has at least the fail_on severity.
    return 0


def render_text(report):
    # TODO(5): header line, score line, then one line for each fail, missing and unmanaged result.
    return ""


def render_json(report):
    return json.dumps(report, indent=2, sort_keys=True)
