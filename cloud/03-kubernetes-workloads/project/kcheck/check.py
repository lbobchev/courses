from __future__ import annotations

from .model import Finding, Manifest
from .rules import RULES

SEVERITIES = ("error", "warning")


def check(manifests: list[Manifest]) -> list[Finding]:
    findings = [finding for rule in RULES for finding in rule.check(manifests)]
    return sorted(findings, key=lambda f: (f.manifest, f.path, f.rule))


def format_finding(finding: Finding) -> str:
    # TODO(6): return "<severity> <rule> <manifest> <path>: <message>"
    return ""


def exit_code(findings: list[Finding], strict: bool = False) -> int:
    # TODO(6): return 1 when an error exists (or a warning, when strict is True); otherwise 0
    return 0
