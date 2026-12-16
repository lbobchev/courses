import math
import random


def mean(values):
    return sum(values) / len(values)


def _interval(samples, confidence):
    samples = sorted(samples)
    alpha = 1 - confidence
    low = samples[int(len(samples) * alpha / 2)]
    high = samples[int(len(samples) * (1 - alpha / 2)) - 1]
    return low, high


def bootstrap_ci(values, seed=0, resamples=2000, confidence=0.95):
    if not values:
        raise ValueError("values must not be empty")
    rng = random.Random(seed)
    means = [mean(rng.choices(values, k=len(values))) for _ in range(resamples)]
    return _interval(means, confidence)


def paired_bootstrap_ci(first, second, seed=0, resamples=2000, confidence=0.95):
    if len(first) != len(second):
        raise ValueError("the two lists must have the same length")
    return bootstrap_ci([b - a for a, b in zip(first, second)], seed, resamples, confidence)


def pass_at_k(trials):
    return sum(1 for results in trials.values() if any(results)) / len(trials)


def pass_pow_k(trials):
    return sum(1 for results in trials.values() if all(results)) / len(trials)


def rough_noise_floor(cases, reps):
    return 1 / math.sqrt(cases * reps)
