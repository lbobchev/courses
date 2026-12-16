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
    # TODO(1): reject a value that is not a string or does not start with PREFIX. Raise VectorError.
    # TODO(2): split the rest at "/". Each segment is NAME:VALUE. Reject a malformed segment,
    #          an unknown name, and a value that METRICS does not allow for that name.
    # TODO(3): reject a duplicate metric, a metric that is out of the METRICS order,
    #          and a vector that lacks one of the 11 base metrics.
    return {}


def metric_table(vector):
    # TODO(4): return one (group, abbreviation, name, value) tuple for every entry of METRICS.
    #          Use "X" (Not Defined) for a metric that the vector does not contain.
    return []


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
