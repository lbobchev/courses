import sys

PREFIX = "CVSS:4.0/"


class VectorError(ValueError):
    pass


METRICS = (
    ("AV", "Attack Vector", "base", ("N", "A", "L", "P")),
    ("AC", "Attack Complexity", "base", ("L", "H")),
    ("AT", "Attack Requirements", "base", ("N", "P")),
    ("PR", "Privileges Required", "base", ("N", "L", "H")),
    ("UI", "User Interaction", "base", ("N", "P", "A")),
    ("VC", "Vulnerable System Confidentiality", "base", ("H", "L", "N")),
    ("VI", "Vulnerable System Integrity", "base", ("H", "L", "N")),
    ("VA", "Vulnerable System Availability", "base", ("H", "L", "N")),
    ("SC", "Subsequent System Confidentiality", "base", ("H", "L", "N")),
    ("SI", "Subsequent System Integrity", "base", ("H", "L", "N")),
    ("SA", "Subsequent System Availability", "base", ("H", "L", "N")),
    ("E", "Exploit Maturity", "threat", ("X", "A", "P", "U")),
    ("CR", "Confidentiality Requirement", "environmental", ("X", "H", "M", "L")),
    ("IR", "Integrity Requirement", "environmental", ("X", "H", "M", "L")),
    ("AR", "Availability Requirement", "environmental", ("X", "H", "M", "L")),
    ("MAV", "Modified Attack Vector", "environmental", ("X", "N", "A", "L", "P")),
    ("MAC", "Modified Attack Complexity", "environmental", ("X", "L", "H")),
    ("MAT", "Modified Attack Requirements", "environmental", ("X", "N", "P")),
    ("MPR", "Modified Privileges Required", "environmental", ("X", "N", "L", "H")),
    ("MUI", "Modified User Interaction", "environmental", ("X", "N", "P", "A")),
    ("MVC", "Modified Vulnerable System Confidentiality", "environmental", ("X", "N", "L", "H")),
    ("MVI", "Modified Vulnerable System Integrity", "environmental", ("X", "N", "L", "H")),
    ("MVA", "Modified Vulnerable System Availability", "environmental", ("X", "N", "L", "H")),
    ("MSC", "Modified Subsequent System Confidentiality", "environmental", ("X", "N", "L", "H")),
    ("MSI", "Modified Subsequent System Integrity", "environmental", ("X", "N", "L", "H", "S")),
    ("MSA", "Modified Subsequent System Availability", "environmental", ("X", "N", "L", "H", "S")),
    ("S", "Safety", "supplemental", ("X", "N", "P")),
    ("AU", "Automatable", "supplemental", ("X", "N", "Y")),
    ("R", "Recovery", "supplemental", ("X", "A", "U", "I")),
    ("V", "Value Density", "supplemental", ("X", "D", "C")),
    ("RE", "Vulnerability Response Effort", "supplemental", ("X", "L", "M", "H")),
    ("U", "Provider Urgency", "supplemental", ("X", "Clear", "Green", "Amber", "Red")),
)

_ORDER = {abbr: index for index, (abbr, _, _, _) in enumerate(METRICS)}
_VALUES = {abbr: values for abbr, _, _, values in METRICS}
_BASE = tuple(abbr for abbr, _, group, _ in METRICS if group == "base")


def parse_vector(text):
    if not isinstance(text, str):
        raise VectorError("the vector must be a string")
    if not text.startswith(PREFIX):
        raise VectorError("the vector must start with " + PREFIX)
    result = {}
    last_index = -1
    for segment in text[len(PREFIX):].split("/"):
        name, separator, value = segment.partition(":")
        if not separator or not name or not value:
            raise VectorError("malformed segment: " + repr(segment))
        if name not in _ORDER:
            raise VectorError("unknown metric: " + name)
        if name in result:
            raise VectorError("duplicate metric: " + name)
        if value not in _VALUES[name]:
            raise VectorError("invalid value " + repr(value) + " for metric " + name)
        if _ORDER[name] < last_index:
            raise VectorError("metric out of order: " + name)
        last_index = _ORDER[name]
        result[name] = value
    missing = [abbr for abbr in _BASE if abbr not in result]
    if missing:
        raise VectorError("missing base metrics: " + ", ".join(missing))
    return result


def metric_table(vector):
    return [(group, abbr, name, vector.get(abbr, "X")) for abbr, name, group, _ in METRICS]


def main(argv):
    if len(argv) != 2:
        print("usage: cvss4.py VECTOR", file=sys.stderr)
        return 2
    try:
        vector = parse_vector(argv[1])
    except VectorError as error:
        print("error: " + str(error), file=sys.stderr)
        return 1
    for group, abbr, name, value in metric_table(vector):
        print(f"{group:<14} {abbr:<4} {name:<46} {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
