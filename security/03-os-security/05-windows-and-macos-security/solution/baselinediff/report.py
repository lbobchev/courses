import json

from .model import SEVERITY_RANK, STATUSES

GAPS = ("fail", "missing")
STATUS_ORDER = {"fail": 0, "missing": 0, "pass": 1, "unmanaged": 2}


def summarize(host, baseline_name, results):
    counts = {status: 0 for status in STATUSES}
    for result in results:
        counts[result.status] += 1
    checked = counts["pass"] + counts["fail"] + counts["missing"]
    score = round(100.0 * counts["pass"] / checked, 1) if checked else 100.0
    ordered = sorted(results, key=lambda r: (STATUS_ORDER[r.status], -SEVERITY_RANK[r.severity], r.id))
    return {
        "host": host,
        "baseline": baseline_name,
        "counts": counts,
        "score": score,
        "results": [r.to_dict() for r in ordered],
    }


def exit_code(results, fail_on="high"):
    threshold = SEVERITY_RANK[fail_on]
    return 1 if any(r.status in GAPS and SEVERITY_RANK[r.severity] >= threshold for r in results) else 0


def render_text(report):
    counts = report["counts"]
    lines = [
        f"Host: {report['host']}  Baseline: {report['baseline']}",
        f"Score: {report['score']}%  pass={counts['pass']} fail={counts['fail']} "
        f"missing={counts['missing']} unmanaged={counts['unmanaged']}",
    ]
    for result in report["results"]:
        if result["status"] == "pass":
            continue
        if result["status"] == "unmanaged":
            lines.append(f"UNMANAGED  {result['id']} = {result['actual']!r}")
        elif result["status"] == "missing":
            lines.append(f"MISSING    [{result['severity']}] {result['id']}: expected {result['operator']} {result['expected']!r}")
        else:
            lines.append(f"FAIL       [{result['severity']}] {result['id']}: expected {result['operator']} "
                         f"{result['expected']!r}, found {result['actual']!r}")
    return "\n".join(lines)


def render_json(report):
    return json.dumps(report, indent=2, sort_keys=True)
