from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .model import RECOMMENDED_LABELS, REPLICA_KINDS, WORKLOAD_KINDS, Finding, Manifest
from .podspec import containers, pod_labels, pod_spec, replicas


@dataclass(frozen=True)
class Rule:
    id: str
    severity: str
    title: str
    check: Callable[[list[Manifest]], list[Finding]]


def _workloads(manifests: list[Manifest]) -> list[Manifest]:
    return [m for m in manifests if m.kind in WORKLOAD_KINDS]


def _app_containers(manifest: Manifest):
    return [(path, c) for path, c in containers(manifest) if path.startswith("containers[")]


def _finding(rule: str, severity: str, manifest: Manifest, path: str, message: str) -> Finding:
    return Finding(rule, severity, manifest.ref, path, message)


def check_k001(manifests: list[Manifest]) -> list[Finding]:
    return [
        _finding("K001", "error", m, path, "container has no readinessProbe")
        for m in _workloads(manifests)
        if m.kind not in ("Job", "CronJob")
        for path, c in _app_containers(m)
        if "readinessProbe" not in c
    ]


def check_k002(manifests: list[Manifest]) -> list[Finding]:
    return [
        _finding("K002", "warning", m, path, "container has no livenessProbe")
        for m in _workloads(manifests)
        if m.kind not in ("Job", "CronJob")
        for path, c in _app_containers(m)
        if "livenessProbe" not in c
    ]


def check_k003(manifests: list[Manifest]) -> list[Finding]:
    findings = []
    for m in _workloads(manifests):
        for path, c in containers(m):
            requests = (c.get("resources") or {}).get("requests") or {}
            missing = [name for name in ("cpu", "memory") if name not in requests]
            if missing:
                findings.append(_finding("K003", "error", m, path, f"resources.requests is missing {', '.join(missing)}"))
    return findings


def check_k004(manifests: list[Manifest]) -> list[Finding]:
    findings = []
    for m in _workloads(manifests):
        for path, c in containers(m):
            limits = (c.get("resources") or {}).get("limits") or {}
            if "memory" not in limits:
                findings.append(_finding("K004", "error", m, path, "resources.limits.memory is not set"))
    return findings


def check_k005(manifests: list[Manifest]) -> list[Finding]:
    findings = []
    for m in _workloads(manifests):
        for path, c in containers(m):
            image = str(c.get("image", ""))
            if "@sha256:" in image:
                continue
            last = image.rsplit("/", 1)[-1]
            tag = last.split(":", 1)[1] if ":" in last else None
            if tag is None or tag == "latest":
                findings.append(_finding("K005", "error", m, path, f"image '{image}' has no fixed tag"))
    return findings


def check_k006(manifests: list[Manifest]) -> list[Finding]:
    findings = []
    for m in _workloads(manifests):
        pod_level = (pod_spec(m).get("securityContext") or {}).get("runAsNonRoot")
        for path, c in containers(m):
            value = (c.get("securityContext") or {}).get("runAsNonRoot", pod_level)
            if value is not True:
                findings.append(_finding("K006", "error", m, path, "runAsNonRoot is not true"))
    return findings


def check_k007(manifests: list[Manifest]) -> list[Finding]:
    findings = []
    for m in _workloads(manifests):
        for path, c in containers(m):
            context = c.get("securityContext") or {}
            if context.get("allowPrivilegeEscalation") is not False:
                findings.append(_finding("K007", "warning", m, path, "allowPrivilegeEscalation is not false"))
    return findings


def check_k008(manifests: list[Manifest]) -> list[Finding]:
    budgets = [m for m in manifests if m.kind == "PodDisruptionBudget"]
    findings = []
    for m in manifests:
        if m.kind not in REPLICA_KINDS or replicas(m) <= 1:
            continue
        labels = pod_labels(m)
        covered = any(b.namespace == m.namespace and _selects(b, labels) for b in budgets)
        if not covered:
            findings.append(_finding("K008", "error", m, "spec.replicas", "more than one replica and no PodDisruptionBudget selects the pods"))
    return findings


def _selects(budget: Manifest, labels: dict) -> bool:
    selector = (budget.doc.get("spec") or {}).get("selector") or {}
    match = selector.get("matchLabels") or {}
    return bool(match) and all(labels.get(key) == value for key, value in match.items())


def check_k009(manifests: list[Manifest]) -> list[Finding]:
    findings = []
    for m in _workloads(manifests):
        labels = (m.doc.get("metadata") or {}).get("labels") or {}
        missing = [key for key in RECOMMENDED_LABELS if key not in labels]
        if missing:
            findings.append(_finding("K009", "warning", m, "metadata.labels", f"missing labels: {', '.join(missing)}"))
    return findings


def check_k010(manifests: list[Manifest]) -> list[Finding]:
    findings = []
    for m in _workloads(manifests):
        spec = pod_spec(m)
        pod_profile = ((spec.get("securityContext") or {}).get("seccompProfile") or {}).get("type")
        for path, c in containers(m):
            profile = ((c.get("securityContext") or {}).get("seccompProfile") or {}).get("type", pod_profile)
            if profile not in ("RuntimeDefault", "Localhost"):
                findings.append(_finding("K010", "warning", m, path, "seccompProfile is not RuntimeDefault or Localhost"))
    return findings


RULES = (
    Rule("K001", "error", "readinessProbe missing", check_k001),
    Rule("K002", "warning", "livenessProbe missing", check_k002),
    Rule("K003", "error", "resource requests missing", check_k003),
    Rule("K004", "error", "memory limit missing", check_k004),
    Rule("K005", "error", "image tag is latest or missing", check_k005),
    Rule("K006", "error", "runAsNonRoot is not true", check_k006),
    Rule("K007", "warning", "privilege escalation is allowed", check_k007),
    Rule("K008", "error", "replicas above 1 without a PodDisruptionBudget", check_k008),
    Rule("K009", "warning", "recommended labels missing", check_k009),
    Rule("K010", "warning", "seccomp profile missing", check_k010),
)
