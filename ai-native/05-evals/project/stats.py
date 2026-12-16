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
    # TODO(8): resample with random.Random(seed).choices, take the mean of each resample, return _interval(means, confidence). Raise ValueError for empty values.
    raise NotImplementedError("TODO(8)")


def paired_bootstrap_ci(first, second, seed=0, resamples=2000, confidence=0.95):
    # TODO(8): bootstrap the differences second - first. Raise ValueError if the lengths differ.
    raise NotImplementedError("TODO(8)")


def pass_at_k(trials):
    # TODO(8): share of cases with at least one True trial.
    raise NotImplementedError("TODO(8)")


def pass_pow_k(trials):
    # TODO(8): share of cases where all trials are True.
    raise NotImplementedError("TODO(8)")


def rough_noise_floor(cases, reps):
    # TODO(8): 1 / sqrt(cases * reps).
    raise NotImplementedError("TODO(8)")
