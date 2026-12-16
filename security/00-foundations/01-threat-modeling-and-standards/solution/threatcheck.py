import json
import sys

STRIDE = ("S", "T", "R", "I", "D", "E")
STATUSES = ("mitigated", "accepted", "not_applicable")


class ModelError(ValueError):
    pass


def load_model(path):
    try:
        with open(path, encoding="utf-8") as handle:
            model = json.load(handle)
    except OSError as error:
        raise ModelError("cannot read " + str(path) + ": " + error.strerror) from error
    except json.JSONDecodeError as error:
        raise ModelError("invalid JSON: " + str(error)) from error
    if not isinstance(model, dict):
        raise ModelError("the model must be a JSON object")
    for key in ("elements", "flows", "threats"):
        if not isinstance(model.get(key), list):
            raise ModelError("the model needs a list named " + key)
        if not all(isinstance(item, dict) for item in model[key]):
            raise ModelError("every item in " + key + " must be an object")
    for key in ("elements", "flows"):
        if not all(isinstance(item.get("id"), str) for item in model[key]):
            raise ModelError("every item in " + key + " needs a text id")
    return model


def _ids(items):
    return [item.get("id") for item in items if isinstance(item, dict)]


def check_model(model):
    findings = []
    element_ids = _ids(model["elements"])
    flow_ids = _ids(model["flows"])
    for label, ids in (("element", element_ids), ("flow", flow_ids)):
        for item_id in sorted({i for i in ids if ids.count(i) > 1}, key=str):
            findings.append(("TM006", f"duplicate {label} id: {item_id}"))
    for flow in model["flows"]:
        for end in ("from", "to"):
            if flow.get(end) not in element_ids:
                findings.append(("TM001", f"flow {flow.get('id')}: unknown element in '{end}': {flow.get(end)}"))
    covered = {}
    for threat in model["threats"]:
        flow_id = threat.get("flow")
        category = threat.get("stride")
        if flow_id not in flow_ids:
            findings.append(("TM003", f"threat refers to unknown flow: {flow_id}"))
            continue
        if category not in STRIDE:
            findings.append(("TM004", f"flow {flow_id}: invalid STRIDE letter: {category}"))
            continue
        status = threat.get("status")
        if status == "mitigated" and not str(threat.get("mitigation", "")).strip():
            findings.append(("TM005", f"flow {flow_id} {category}: a mitigated threat needs a mitigation"))
        elif status in ("accepted", "not_applicable") and not str(threat.get("reason", "")).strip():
            findings.append(("TM005", f"flow {flow_id} {category}: status {status} needs a reason"))
        elif status not in STATUSES:
            findings.append(("TM005", f"flow {flow_id} {category}: invalid status: {status}"))
        covered.setdefault(flow_id, set()).add(category)
    for flow_id in flow_ids:
        for category in STRIDE:
            if category not in covered.get(flow_id, set()):
                findings.append(("TM002", f"flow {flow_id}: no entry for STRIDE category {category}"))
    return sorted(findings)


def main(argv):
    if len(argv) != 2:
        print("usage: threatcheck.py MODEL.json", file=sys.stderr)
        return 2
    try:
        model = load_model(argv[1])
    except ModelError as error:
        print("error: " + str(error), file=sys.stderr)
        return 2
    findings = check_model(model)
    for code, message in findings:
        print(code + " " + message)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
