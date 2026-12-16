from dataclasses import dataclass

from runner import per_case_scores
from stats import mean, paired_bootstrap_ci


@dataclass(frozen=True)
class Comparison:
    delta: float
    low: float
    high: float
    verdict: str
    cases: int
    dropped: int


def compare_runs(rows_a, rows_b, seed=0):
    # TODO(9): use per_case_scores of both runs and only the shared case ids (sorted). Raise ValueError if none. verdict: better if low > 0, worse if high < 0, else no_difference. dropped counts the cases that are not in both runs.
    raise NotImplementedError("TODO(9)")
