from __future__ import annotations

from .model import Finding
from .parser import parse
from .rules import RULES

SEVERITIES = ("error", "warning", "info")


def lint(text: str) -> list[Finding]:
    dockerfile = parse(text)
    findings = [finding for rule in RULES for finding in rule.check(dockerfile)]
    return sorted(findings, key=lambda f: (f.line, f.rule))


def format_finding(path: str, finding: Finding) -> str:
    # TODO(6): return "<path>:<line>: <severity> <rule> <message>"
    return ""


def exit_code(findings: list[Finding], strict: bool = False) -> int:
    # TODO(6): return 1 when an error exists (or a warning, when strict is True); otherwise 0
    return 0
