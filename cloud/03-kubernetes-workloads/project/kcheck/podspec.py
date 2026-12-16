from __future__ import annotations

from .model import Manifest


def pod_template(manifest: Manifest) -> dict:
    # TODO(2): return the pod template: the object itself for a Pod, spec.template for workloads,
    # spec.jobTemplate.spec.template for a CronJob. Return {} when a part is missing.
    return {}


def pod_spec(manifest: Manifest) -> dict:
    template = pod_template(manifest)
    return template.get("spec") or {}


def pod_labels(manifest: Manifest) -> dict:
    return (pod_template(manifest).get("metadata") or {}).get("labels") or {}


def containers(manifest: Manifest) -> list[tuple[str, dict]]:
    # TODO(2): return (path, container) pairs: first initContainers, then containers.
    # The path looks like "containers[web]" or "initContainers[setup]".
    return []


def replicas(manifest: Manifest) -> int:
    # TODO(2): return spec.replicas as an int. Return 1 when it is missing.
    return 1
