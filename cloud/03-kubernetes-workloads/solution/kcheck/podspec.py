from __future__ import annotations

from .model import Manifest


def pod_template(manifest: Manifest) -> dict:
    doc = manifest.doc
    kind = manifest.kind
    if kind == "Pod":
        return doc
    spec = doc.get("spec") or {}
    if kind == "CronJob":
        spec = (spec.get("jobTemplate") or {}).get("spec") or {}
    return spec.get("template") or {}


def pod_spec(manifest: Manifest) -> dict:
    template = pod_template(manifest)
    return template.get("spec") or {}


def pod_labels(manifest: Manifest) -> dict:
    return (pod_template(manifest).get("metadata") or {}).get("labels") or {}


def containers(manifest: Manifest) -> list[tuple[str, dict]]:
    spec = pod_spec(manifest)
    found = []
    for key in ("initContainers", "containers"):
        for container in spec.get(key) or []:
            found.append((f"{key}[{container.get('name', '?')}]", container))
    return found


def replicas(manifest: Manifest) -> int:
    value = (manifest.doc.get("spec") or {}).get("replicas", 1)
    return value if isinstance(value, int) else 1
