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
    # TODO(3): error when a container of a long-running workload has no readinessProbe (Job and CronJob are exempt)
    return []


def check_k002(manifests: list[Manifest]) -> list[Finding]:
    # TODO(3): warning when such a container has no livenessProbe
    return []


def check_k003(manifests: list[Manifest]) -> list[Finding]:
    # TODO(3): error when resources.requests lacks cpu or memory; name the missing resources in the message
    return []


def check_k004(manifests: list[Manifest]) -> list[Finding]:
    # TODO(3): error when resources.limits.memory is not set
    return []


def check_k005(manifests: list[Manifest]) -> list[Finding]:
    # TODO(4): error when the image tag is latest or missing; an @sha256 digest is accepted
    return []


def check_k006(manifests: list[Manifest]) -> list[Finding]:
    # TODO(4): error unless runAsNonRoot is true; the container value overrides the pod value
    return []


def check_k007(manifests: list[Manifest]) -> list[Finding]:
    # TODO(4): warning unless allowPrivilegeEscalation is false
    return []


def check_k008(manifests: list[Manifest]) -> list[Finding]:
    # TODO(5): error when a Deployment or StatefulSet has more than 1 replica and no PodDisruptionBudget of the same namespace selects its pod labels
    return []


def _selects(budget: Manifest, labels: dict) -> bool:
    selector = (budget.doc.get("spec") or {}).get("selector") or {}
    match = selector.get("matchLabels") or {}
    return bool(match) and all(labels.get(key) == value for key, value in match.items())


def check_k009(manifests: list[Manifest]) -> list[Finding]:
    # TODO(5): warning when metadata.labels lacks a recommended app.kubernetes.io label; list the missing keys
    return []


def check_k010(manifests: list[Manifest]) -> list[Finding]:
    # TODO(4): warning unless seccompProfile.type is RuntimeDefault or Localhost (container value overrides pod value)
    return []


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
