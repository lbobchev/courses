import re
import sys
from dataclasses import dataclass

import yaml

SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3}
SHA_REF = re.compile(r"^[0-9a-f]{40}$")
DIGEST_REF = re.compile(r"^sha256:[0-9a-f]{64}$")
EXPRESSION = re.compile(r"\$\{\{(.*?)\}\}", re.DOTALL)
LONG_LIVED_SECRET = re.compile(
    r"secrets\.([A-Za-z0-9_]*(?:ACCESS_KEY|CLIENT_SECRET|SERVICE_ACCOUNT|CREDENTIALS)[A-Za-z0-9_]*)",
    re.IGNORECASE,
)
UNTRUSTED = re.compile(
    r"github\.(?:head_ref"
    r"|event\.(?:issue\.(?:title|body)"
    r"|pull_request\.(?:title|body|head\.(?:ref|label))"
    r"|comment\.body|review\.body|review_comment\.body"
    r"|head_commit\.(?:message|author\.(?:email|name))"
    r"|commits\S*\.(?:message|author\.(?:email|name))"
    r"|workflow_run\.(?:head_branch|head_commit\.message)"
    r"|pages\S*\.page_name))"
)
PR_HEAD = re.compile(r"github\.(?:head_ref|event\.pull_request\.head)")


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    location: str
    message: str


def load_workflow(text):
    document = yaml.safe_load(text)
    if not isinstance(document, dict):
        raise ValueError("a workflow must be a YAML mapping")
    if True in document and "on" not in document:
        document["on"] = document.pop(True)
    return document


def iter_jobs(document):
    jobs = document.get("jobs") or {}
    return list(jobs.items()) if isinstance(jobs, dict) else []


def iter_steps(document):
    for job_id, job in iter_jobs(document):
        for index, step in enumerate((job or {}).get("steps") or []):
            yield job_id, index, step


def triggers(document):
    on = document.get("on")
    if isinstance(on, str):
        return {on}
    if isinstance(on, list):
        return set(on)
    if isinstance(on, dict):
        return set(on)
    return set()


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


def is_pinned(uses):
    if uses.startswith("./"):
        return True
    reference = uses.rpartition("@")[2] if "@" in uses else ""
    if uses.startswith("docker://"):
        return bool(DIGEST_REF.match(reference))
    return bool(SHA_REF.match(reference))


def check_pinning(document):
    findings = []
    for job_id, job in iter_jobs(document):
        uses = (job or {}).get("uses")
        if isinstance(uses, str) and not is_pinned(uses):
            findings.append(_unpinned(f"jobs.{job_id}", uses))
    for job_id, index, step in iter_steps(document):
        uses = step.get("uses")
        if isinstance(uses, str) and not is_pinned(uses):
            findings.append(_unpinned(f"jobs.{job_id}.steps[{index}]", uses))
    return findings


def _unpinned(location, uses):
    return Finding(
        "GHA-PIN-001",
        "medium",
        location,
        f"'{uses}' is not pinned to a full commit SHA (or an image digest)",
    )


def check_permissions(document):
    findings = []
    top = document.get("permissions")
    if top == "write-all":
        findings.append(Finding("GHA-PERM-002", "high", "workflow", "permissions is write-all"))
    elif isinstance(top, dict):
        scopes = sorted(name for name, level in top.items() if level == "write")
        if scopes:
            findings.append(
                Finding(
                    "GHA-PERM-003",
                    "medium",
                    "workflow",
                    f"workflow-level write permissions ({', '.join(scopes)}); grant them to single jobs",
                )
            )
    for job_id, job in iter_jobs(document):
        permissions = (job or {}).get("permissions")
        if permissions == "write-all":
            findings.append(Finding("GHA-PERM-002", "high", f"jobs.{job_id}", "permissions is write-all"))
        elif permissions is None and top is None:
            findings.append(
                Finding(
                    "GHA-PERM-001",
                    "medium",
                    f"jobs.{job_id}",
                    "no permissions key: the token gets the repository default",
                )
            )
    return findings


def _credential_findings(location, node):
    names = {match.group(1) for text in strings(node) for match in LONG_LIVED_SECRET.finditer(text)}
    return [
        Finding(
            "GHA-OIDC-001",
            "medium",
            location,
            f"secret '{name}' looks like a long-lived cloud credential; use OIDC",
        )
        for name in sorted(names)
    ]


def check_credentials(document):
    findings = _credential_findings("workflow", document.get("env"))
    for job_id, job in iter_jobs(document):
        findings += _credential_findings(f"jobs.{job_id}", (job or {}).get("env"))
    for job_id, index, step in iter_steps(document):
        findings += _credential_findings(f"jobs.{job_id}.steps[{index}]", step)
    return findings


def _untrusted_expressions(text):
    return [
        expression.strip()
        for expression in EXPRESSION.findall(text)
        if UNTRUSTED.search(expression)
    ]


def check_injection(document):
    findings = []
    dangerous_trigger = "pull_request_target" in triggers(document)
    for job_id, index, step in iter_steps(document):
        location = f"jobs.{job_id}.steps[{index}]"
        scripts = []
        if isinstance(step.get("run"), str):
            scripts.append(step["run"])
        uses = step.get("uses") or ""
        script = (step.get("with") or {}).get("script")
        if uses.startswith("actions/github-script") and isinstance(script, str):
            scripts.append(script)
        for text in scripts:
            for expression in _untrusted_expressions(text):
                findings.append(
                    Finding(
                        "GHA-INJ-001",
                        "high",
                        location,
                        f"untrusted input '{expression}' in a script; pass it through an env variable",
                    )
                )
        if dangerous_trigger and uses.startswith("actions/checkout"):
            reference = (step.get("with") or {}).get("ref")
            if isinstance(reference, str) and PR_HEAD.search(reference):
                findings.append(
                    Finding(
                        "GHA-INJ-002",
                        "high",
                        location,
                        "pull_request_target checks out code from the pull request",
                    )
                )
    return findings


def audit_workflow(document):
    findings = (
        check_pinning(document)
        + check_permissions(document)
        + check_credentials(document)
        + check_injection(document)
    )
    return sorted(findings, key=lambda f: (f.location, f.rule, f.message))


def exit_code(findings, fail_on="medium"):
    limit = SEVERITY_RANK[fail_on]
    return 1 if any(SEVERITY_RANK[f.severity] >= limit for f in findings) else 0


def main(argv):
    fail_on = "medium"
    paths = []
    arguments = iter(argv)
    for argument in arguments:
        if argument == "--fail-on":
            fail_on = next(arguments)
        else:
            paths.append(argument)
    if not paths or fail_on not in SEVERITY_RANK:
        print("usage: python -m pipekit [--fail-on low|medium|high] FILE...", file=sys.stderr)
        return 2
    status = 0
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            findings = audit_workflow(load_workflow(handle.read()))
        for finding in findings:
            print(f"{path}: {finding.location}: {finding.rule} [{finding.severity}] {finding.message}")
        status = max(status, exit_code(findings, fail_on))
    return status
