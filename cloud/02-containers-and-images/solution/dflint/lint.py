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
    return f"{path}:{finding.line}: {finding.severity} {finding.rule} {finding.message}"


def exit_code(findings: list[Finding], strict: bool = False) -> int:
    blocking = SEVERITIES[:2] if strict else SEVERITIES[:1]
    return 1 if any(f.severity in blocking for f in findings) else 0
