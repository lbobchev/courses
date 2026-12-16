from __future__ import annotations

from .model import Finding, Manifest
from .rules import RULES

SEVERITIES = ("error", "warning")


def check(manifests: list[Manifest]) -> list[Finding]:
    findings = [finding for rule in RULES for finding in rule.check(manifests)]
    return sorted(findings, key=lambda f: (f.manifest, f.path, f.rule))


def format_finding(finding: Finding) -> str:
    return f"{finding.severity} {finding.rule} {finding.manifest} {finding.path}: {finding.message}"


def exit_code(findings: list[Finding], strict: bool = False) -> int:
    blocking = SEVERITIES if strict else SEVERITIES[:1]
    return 1 if any(f.severity in blocking for f in findings) else 0
