import json
import re
from dataclasses import dataclass

_FENCE = re.compile(r"^```[a-zA-Z0-9]*\s*\n?(.*?)\n?```$", re.S)


@dataclass(frozen=True)
class Grade:
    score: float
    reason: str = ""


def strip_fence(text):
    match = _FENCE.match(text.strip())
    return match.group(1) if match else text.strip()


def normalize(text):
    text = " ".join(strip_fence(str(text)).split()).casefold()
    return text[:-1] if text.endswith(".") else text


def _same_number(a, b):
    try:
        return float(a) == float(b)
    except ValueError:
        return False


def grade_exact(case, output):
    got, want = normalize(output), normalize(case.expected)
    if got == want or _same_number(got, want):
        return Grade(1.0, "match")
    return Grade(0.0, f"expected {want!r}, got {got!r}")


def grade_contains(case, output):
    if normalize(case.expected) in normalize(output):
        return Grade(1.0, "contains the expected text")
    return Grade(0.0, f"the output does not contain {normalize(case.expected)!r}")


def make_json_field_grader(path):
    def grade(case, output):
        try:
            data = json.loads(strip_fence(output))
        except json.JSONDecodeError:
            return Grade(0.0, "the output is not valid JSON")
        for key in path.split("."):
            if not isinstance(data, dict) or key not in data:
                return Grade(0.0, f"the field '{path}' is missing")
            data = data[key]
        if isinstance(data, str) and isinstance(case.expected, str):
            same = normalize(data) == normalize(case.expected)
        else:
            same = data == case.expected
        return Grade(1.0, "match") if same else Grade(0.0, f"expected {case.expected!r}, got {data!r}")

    return grade
