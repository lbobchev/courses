import json
import sys

STRIDE = ("S", "T", "R", "I", "D", "E")
STATUSES = ("mitigated", "accepted", "not_applicable")


class ModelError(ValueError):
    pass


def load_model(path):
    # TODO(5): read the JSON file. Raise ModelError for a file that cannot be read, invalid JSON,
    #          a top level that is not an object, a missing list (elements, flows, threats),
    #          an item that is not an object, and an element or flow without a text id.
    return {"elements": [], "flows": [], "threats": []}


def check_model(model):
    # TODO(6): report TM006 (duplicate element or flow id) and TM001 (flow end that is not an element).
    # TODO(7): report TM003, TM004, TM005 for the threat entries and TM002 for each STRIDE letter
    #          that a flow lacks. Return the (code, message) tuples in sorted order.
    return []


def main(argv):
    if len(argv) != 2:
        print("usage: threatcheck.py MODEL.json", file=sys.stderr)
        return 2
    # TODO(8): print each finding as "CODE message". Return 0, 1 (findings), or 2 (bad input or no argument).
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
