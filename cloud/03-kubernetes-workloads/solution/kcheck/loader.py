from __future__ import annotations

import glob
import os

import yaml

from .model import Manifest


class ManifestError(Exception):
    pass


def load_text(text: str, source: str = "<text>") -> list[Manifest]:
    manifests = []
    try:
        documents = list(yaml.safe_load_all(text))
    except yaml.YAMLError as error:
        raise ManifestError(f"{source}: invalid YAML: {error}") from error
    for position, doc in enumerate(documents, start=1):
        if doc is None:
            continue
        if not isinstance(doc, dict) or "kind" not in doc:
            raise ManifestError(f"{source}: document {position} is not a Kubernetes object")
        metadata = doc.get("metadata") or {}
        manifests.append(
            Manifest(
                kind=str(doc["kind"]),
                name=str(metadata.get("name", "")),
                namespace=str(metadata.get("namespace", "default")),
                doc=doc,
            )
        )
    return manifests


def load_path(path: str) -> list[Manifest]:
    if os.path.isdir(path):
        files = sorted(glob.glob(os.path.join(path, "*.yaml")) + glob.glob(os.path.join(path, "*.yml")))
    else:
        files = [path]
    manifests: list[Manifest] = []
    for file_path in files:
        with open(file_path, encoding="utf-8") as handle:
            manifests.extend(load_text(handle.read(), file_path))
    return manifests
