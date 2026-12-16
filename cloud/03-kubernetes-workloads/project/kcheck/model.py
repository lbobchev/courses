from __future__ import annotations

from dataclasses import dataclass, field

WORKLOAD_KINDS = ("Pod", "Deployment", "StatefulSet", "DaemonSet", "Job", "CronJob")
REPLICA_KINDS = ("Deployment", "StatefulSet")
RECOMMENDED_LABELS = (
    "app.kubernetes.io/name",
    "app.kubernetes.io/instance",
    "app.kubernetes.io/version",
)


@dataclass(frozen=True)
class Manifest:
    kind: str
    name: str
    namespace: str
    doc: dict = field(compare=False, hash=False, repr=False)

    @property
    def ref(self) -> str:
        return f"{self.kind}/{self.name}"


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    manifest: str
    path: str
    message: str
