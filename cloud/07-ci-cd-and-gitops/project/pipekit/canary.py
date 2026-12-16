import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Samples:
    requests: int
    errors: int
    latencies_ms: tuple


@dataclass(frozen=True)
class Thresholds:
    min_requests: int = 200
    percentile: float = 95.0
    max_error_increase: float = 0.005
    rollback_error_increase: float = 0.02
    latency_ratio_hold: float = 1.2
    latency_ratio_rollback: float = 1.5


@dataclass(frozen=True)
class Decision:
    action: str
    reasons: tuple


def percentile(values, p):
    # TODO(6): nearest-rank percentile: sort, rank = ceil(p / 100 * n) and at least 1, return ordered[rank - 1]
    # TODO(6): raise ValueError for an empty input; do not change the input list
    return 0


def error_rate(samples):
    # TODO(7): errors divided by requests; 0.0 when there are no requests
    return 0.0


def _latency_ratio(baseline, canary, p):
    base = percentile(baseline.latencies_ms, p)
    new = percentile(canary.latencies_ms, p)
    if base == 0:
        return 1.0 if new == 0 else math.inf
    return new / base


def decide(baseline, canary, thresholds=Thresholds()):
    # TODO(8): hold when the canary or the baseline has fewer than min_requests, or has no latency samples
    # TODO(8): increase = error_rate(canary) - error_rate(baseline); ratio = _latency_ratio(baseline, canary, thresholds.percentile)
    # TODO(8): rollback when increase > rollback_error_increase or ratio > latency_ratio_rollback
    # TODO(8): else hold when increase > max_error_increase or ratio > latency_ratio_hold; else promote
    # TODO(8): Decision.reasons is a tuple of short texts; a rollback lists the hold reasons too
    return Decision("promote", ())
