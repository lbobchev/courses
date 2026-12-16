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
    if not values:
        raise ValueError("no values")
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100.0 * len(ordered)))
    return ordered[rank - 1]


def error_rate(samples):
    return samples.errors / samples.requests if samples.requests else 0.0


def _latency_ratio(baseline, canary, p):
    base = percentile(baseline.latencies_ms, p)
    new = percentile(canary.latencies_ms, p)
    if base == 0:
        return 1.0 if new == 0 else math.inf
    return new / base


def decide(baseline, canary, thresholds=Thresholds()):
    if canary.requests < thresholds.min_requests or not canary.latencies_ms:
        return Decision("hold", (f"canary has fewer than {thresholds.min_requests} requests",))
    if baseline.requests < thresholds.min_requests or not baseline.latencies_ms:
        return Decision("hold", (f"baseline has fewer than {thresholds.min_requests} requests",))
    increase = error_rate(canary) - error_rate(baseline)
    ratio = _latency_ratio(baseline, canary, thresholds.percentile)
    rollback = []
    hold = []
    if increase > thresholds.rollback_error_increase:
        rollback.append(f"error rate rose by {increase:.4f}")
    elif increase > thresholds.max_error_increase:
        hold.append(f"error rate rose by {increase:.4f}")
    if ratio > thresholds.latency_ratio_rollback:
        rollback.append(f"p{thresholds.percentile:g} latency is {ratio:.2f} times the baseline")
    elif ratio > thresholds.latency_ratio_hold:
        hold.append(f"p{thresholds.percentile:g} latency is {ratio:.2f} times the baseline")
    if rollback:
        return Decision("rollback", tuple(rollback + hold))
    if hold:
        return Decision("hold", tuple(hold))
    return Decision("promote", ("error rate and latency are within the limits",))
