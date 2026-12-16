from __future__ import annotations

import glob
import os

import yaml

from .model import Manifest


class ManifestError(Exception):
    pass


def load_text(text: str, source: str = "<text>") -> list[Manifest]:
    # TODO(1): parse every YAML document with yaml.safe_load_all and return one Manifest for each object.
    # Skip empty documents. Raise ManifestError for invalid YAML and for a document that has no "kind".
    # The namespace is metadata.namespace, or "default".
    return []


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
