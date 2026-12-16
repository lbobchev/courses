import json
from pathlib import Path

from .model import OPERATORS, SEVERITIES, BaselineError


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise BaselineError(f"{path}: invalid JSON: {error}") from error


def _require(mapping, key, kind, where):
    if not isinstance(mapping, dict) or key not in mapping:
        raise BaselineError(f"{where}: missing field '{key}'")
    if not isinstance(mapping[key], kind):
        raise BaselineError(f"{where}: field '{key}' must be {kind.__name__}")
    return mapping[key]


def validate_baseline(data):
    # TODO(1): check the fields, the operator, the severity and unique ids. Return the baseline with defaults filled in.
    return data


def validate_export(data):
    _require(data, "platform", str, "export")
    _require(data, "host", str, "export")
    _require(data, "settings", dict, "export")
    return data
