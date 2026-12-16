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
    parser = argparse.ArgumentParser(prog="gate")
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("--min-mean", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    try:
        baseline, candidate = read_rows(args.baseline), read_rows(args.candidate)
        comparison = compare_runs(baseline, candidate, args.seed)
    except (OSError, ValueError, TypeError) as error:
        print(f"gate: ERROR {error}")
        return 2
    candidate_mean = mean(list(per_case_scores(candidate).values()))
    summary = (
        f"delta={comparison.delta:+.3f} ci=[{comparison.low:+.3f}, {comparison.high:+.3f}] "
        f"mean={candidate_mean:.3f} cases={comparison.cases}"
    )
    if comparison.verdict == "worse" or candidate_mean < args.min_mean:
        print(f"gate: FAIL {summary}")
        return 1
    print(f"gate: PASS {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
