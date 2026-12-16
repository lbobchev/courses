import argparse
import json
import sys

from compare import compare_runs
from runner import Row, per_case_scores
from stats import mean


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row.to_dict(), sort_keys=True) + "\n")


def read_rows(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                data = json.loads(line)
                data["tags"] = tuple(data.get("tags", []))
                rows.append(Row(**data))
    return rows


def main(argv):
    # TODO(10): parse the arguments with argparse (baseline, candidate, --min-mean, --seed), read the rows, compare the runs. Return 2 on OSError, ValueError, TypeError (print "gate: ERROR ..."), 1 if the verdict is worse or the candidate mean is below --min-mean, else 0. Print one "gate: PASS|FAIL delta=... ci=[..., ...] mean=... cases=N" line.
    raise NotImplementedError("TODO(10)")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
