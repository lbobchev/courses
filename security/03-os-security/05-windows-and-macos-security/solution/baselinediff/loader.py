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
    _require(data, "platform", str, "baseline")
    _require(data, "name", str, "baseline")
    settings = _require(data, "settings", list, "baseline")
    seen = set()
    normalized = []
    for index, item in enumerate(settings):
        where = f"settings[{index}]"
        setting_id = _require(item, "id", str, where)
        if setting_id in seen:
            raise BaselineError(f"{where}: duplicate id '{setting_id}'")
        seen.add(setting_id)
        _require(item, "name", str, where)
        _require(item, "expected", object, where)
        operator = item.get("operator", "eq")
        if operator not in OPERATORS:
            raise BaselineError(f"{where}: unknown operator '{operator}'")
        severity = _require(item, "severity", str, where)
        if severity not in SEVERITIES:
            raise BaselineError(f"{where}: unknown severity '{severity}'")
        if operator in ("in", "not_in") and not isinstance(item["expected"], list):
            raise BaselineError(f"{where}: operator '{operator}' needs a list")
        normalized.append({**item, "operator": operator, "standard": item.get("standard", "")})
    return {**data, "settings": normalized}


def validate_export(data):
    _require(data, "platform", str, "export")
    _require(data, "host", str, "export")
    _require(data, "settings", dict, "export")
    return data
