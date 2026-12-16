import json
import random
from dataclasses import dataclass


class DatasetError(Exception):
    pass


@dataclass(frozen=True)
class Case:
    id: str
    input: str
    expected: object = None
    tags: tuple = ()


def load_dataset(path):
    # TODO(1): read a JSONL file into Case objects. Skip blank lines. Raise DatasetError with the line number for invalid JSON, a non-object row, a missing or empty id or input, bad tags, and a duplicate id.
    raise NotImplementedError("TODO(1)")


def split_dataset(cases, test_fraction=0.3, seed=0):
    # TODO(2): group by the first tag, shuffle each group with random.Random(seed) after sorting by id, put max(1, round(n * fraction)) cases of a group with more than one case in test. Return (train, test), each sorted by id.
    raise NotImplementedError("TODO(2)")


def _normalized_input(text):
    return " ".join(text.lower().split())


def audit_dataset(cases):
    # TODO(3): return sorted findings: "duplicate_input: a, b" (compare lowercase text with single spaces), "empty_input: id", "missing_expected: id", and "imbalanced_expected: 'x' is 90% of the labels" (at least 5 labels, a share above 80%).
    raise NotImplementedError("TODO(3)")
