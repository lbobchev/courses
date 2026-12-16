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
    scores_a, scores_b = per_case_scores(rows_a), per_case_scores(rows_b)
    shared = sorted(set(scores_a) & set(scores_b))
    if not shared:
        raise ValueError("the two runs have no scored case in common")
    first = [scores_a[case_id] for case_id in shared]
    second = [scores_b[case_id] for case_id in shared]
    low, high = paired_bootstrap_ci(first, second, seed)
    verdict = "better" if low > 0 else "worse" if high < 0 else "no_difference"
    dropped = len(set(scores_a) | set(scores_b)) - len(shared)
    return Comparison(mean(second) - mean(first), low, high, verdict, len(shared), dropped)
