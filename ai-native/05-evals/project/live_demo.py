import json
import os
import sys

import anthropic

from dataset import load_dataset
from graders import grade_exact
from judge import build_judge_request, judge
from runner import build_task_request, run_eval, summarize
from stats import bootstrap_ci

SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample.jsonl")
SYSTEM = "Answer with the requested value only."
RUBRIC = "Pass only if the response is the correct answer and has no extra text."


def main(dry_run):
    cases = load_dataset(SAMPLE)
    if dry_run:
        print(json.dumps(build_task_request(cases[0], SYSTEM), indent=2))
        print(json.dumps(build_judge_request(cases[0], "391", RUBRIC), indent=2))
        return
    client = anthropic.Anthropic()
    result = run_eval(client, cases, grade_exact, system=SYSTEM, reps=2)
    print(summarize(result.rows))
    print("errors:", result.errors)
    scores = [row.score for row in result.rows if row.score is not None]
    print("95% interval:", bootstrap_ci(scores, seed=0))
    print(judge(client, cases[0], result.rows[0].output, RUBRIC))


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
