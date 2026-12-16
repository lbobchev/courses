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
    # TODO(4): compare normalize(output) with normalize(case.expected). Equal numbers match too (use _same_number). Return Grade(1.0, "match") or Grade(0.0, "expected ..., got ...").
    raise NotImplementedError("TODO(4)")


def grade_contains(case, output):
    # TODO(4): pass if the normalized expected text is inside the normalized output.
    raise NotImplementedError("TODO(4)")


def make_json_field_grader(path):
    # TODO(4): return a grader function. Parse the output with json.loads(strip_fence(output)), follow the dotted path, and compare with case.expected. Use different reasons for invalid JSON, a missing field, and a wrong value.
    raise NotImplementedError("TODO(4)")
