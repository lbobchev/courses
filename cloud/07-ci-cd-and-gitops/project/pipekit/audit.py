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
    # TODO(1): parse with yaml.safe_load; raise ValueError when the result is not a mapping
    # TODO(1): YAML 1.1 reads the key on as the boolean True; store it under the key "on"
    return yaml.safe_load(text)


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
    # TODO(2): "./" paths are pinned; actions need a 40-character lower-case hex SHA after the last "@"
    # TODO(2): "docker://" images need "@sha256:" and 64 hex characters
    return True


def check_pinning(document):
    # TODO(2): for each job "uses" and each step "uses": call is_pinned (write it too); add _unpinned(location, uses) when false
    # TODO(2): locations: "jobs.<id>" and "jobs.<id>.steps[<index>]"
    return []


def _unpinned(location, uses):
    return Finding(
        "GHA-PIN-001",
        "medium",
        location,
        f"'{uses}' is not pinned to a full commit SHA (or an image digest)",
    )


def check_permissions(document):
    # TODO(3): GHA-PERM-002 (high): permissions is "write-all" at the workflow ("workflow") or in a job ("jobs.<id>")
    # TODO(3): GHA-PERM-003 (medium): workflow-level permissions map with a "write" value; one finding, scopes sorted in the message
    # TODO(3): GHA-PERM-001 (medium): a job with no permissions key when the workflow has none; location "jobs.<id>"
    return []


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
    # TODO(4): GHA-OIDC-001 (medium): find secrets.<NAME> references that match LONG_LIVED_SECRET with strings() and _credential_findings
    # TODO(4): scan workflow env (location "workflow"), job env ("jobs.<id>"), and each step ("jobs.<id>.steps[<i>]")
    return []


def _untrusted_expressions(text):
    return [
        expression.strip()
        for expression in EXPRESSION.findall(text)
        if UNTRUSTED.search(expression)
    ]


def check_injection(document):
    # TODO(5): GHA-INJ-001 (high): an untrusted ${{ }} expression in a run script, or in the script of actions/github-script
    # TODO(5): use _untrusted_expressions(text); one finding for each expression
    # TODO(5): GHA-INJ-002 (high): the workflow has the pull_request_target trigger and an actions/checkout step whose ref matches PR_HEAD
    return []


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
