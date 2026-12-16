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
    cases = []
    seen = set()
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                raise DatasetError(f"line {number}: invalid JSON") from None
            if not isinstance(row, dict):
                raise DatasetError(f"line {number}: expected a JSON object")
            for field in ("id", "input"):
                if not isinstance(row.get(field), str) or not row[field]:
                    raise DatasetError(f"line {number}: field '{field}' must be a non-empty string")
            tags = row.get("tags", [])
            if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
                raise DatasetError(f"line {number}: field 'tags' must be a list of strings")
            if row["id"] in seen:
                raise DatasetError(f"line {number}: duplicate id '{row['id']}'")
            seen.add(row["id"])
            cases.append(Case(row["id"], row["input"], row.get("expected"), tuple(tags)))
    return cases


def split_dataset(cases, test_fraction=0.3, seed=0):
    strata = {}
    for case in sorted(cases, key=lambda c: c.id):
        strata.setdefault(case.tags[0] if case.tags else "", []).append(case)
    rng = random.Random(seed)
    train, test = [], []
    for key in sorted(strata):
        group = strata[key]
        rng.shuffle(group)
        test_count = max(1, round(len(group) * test_fraction)) if len(group) > 1 else 0
        test.extend(group[:test_count])
        train.extend(group[test_count:])
    return sorted(train, key=lambda c: c.id), sorted(test, key=lambda c: c.id)


def _normalized_input(text):
    return " ".join(text.lower().split())


def audit_dataset(cases):
    findings = []
    by_input = {}
    for case in cases:
        by_input.setdefault(_normalized_input(case.input), []).append(case.id)
    for ids in by_input.values():
        if len(ids) > 1:
            findings.append(f"duplicate_input: {', '.join(sorted(ids))}")
    for case in cases:
        if not case.input.strip():
            findings.append(f"empty_input: {case.id}")
        if case.expected is None:
            findings.append(f"missing_expected: {case.id}")
    labels = {}
    for case in cases:
        if isinstance(case.expected, (str, bool, int)):
            labels[case.expected] = labels.get(case.expected, 0) + 1
    total = sum(labels.values())
    if total >= 5:
        for label, count in labels.items():
            if count / total > 0.8:
                findings.append(f"imbalanced_expected: {label!r} is {round(100 * count / total)}% of the labels")
    return sorted(findings)
