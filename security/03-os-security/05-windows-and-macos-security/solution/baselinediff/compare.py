from .model import BaselineError, Result


def _same(actual, expected):
    if isinstance(actual, bool) or isinstance(expected, bool):
        return isinstance(actual, bool) and isinstance(expected, bool) and actual == expected
    return actual == expected


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def evaluate(operator, actual, expected):
    if operator == "eq":
        return _same(actual, expected)
    if operator == "ne":
        return not _same(actual, expected)
    if operator == "in":
        return any(_same(actual, item) for item in expected)
    if operator == "not_in":
        return not any(_same(actual, item) for item in expected)
    if operator in ("gte", "lte"):
        if not (_is_number(actual) and _is_number(expected)):
            return False
        return actual >= expected if operator == "gte" else actual <= expected
    raise BaselineError(f"unknown operator '{operator}'")


def diff(baseline, export):
    if baseline["platform"] != export["platform"]:
        raise BaselineError(
            f"platform mismatch: baseline is {baseline['platform']}, export is {export['platform']}"
        )
    values = export["settings"]
    results = []
    for item in baseline["settings"]:
        common = dict(id=item["id"], name=item["name"], severity=item["severity"],
                      operator=item["operator"], expected=item["expected"], standard=item["standard"])
        if item["id"] not in values:
            results.append(Result(status="missing", actual=None, **common))
            continue
        actual = values[item["id"]]
        status = "pass" if evaluate(item["operator"], actual, item["expected"]) else "fail"
        results.append(Result(status=status, actual=actual, **common))
    known = {item["id"] for item in baseline["settings"]}
    for key in sorted(set(values) - known):
        results.append(Result(id=key, name=key, severity="info", status="unmanaged",
                              operator="", expected=None, actual=values[key], standard=""))
    return results
