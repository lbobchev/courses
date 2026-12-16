import hashlib
from dataclasses import dataclass, field

BUCKETS = 10000


@dataclass(frozen=True)
class Flag:
    key: str
    enabled: bool = True
    rollout: float = 100.0
    allow: frozenset = field(default_factory=frozenset)


@dataclass(frozen=True)
class Evaluation:
    flag_key: str
    value: bool
    reason: str
    error_code: str | None = None


def bucket(flag_key, targeting_key):
    # TODO(8): hash "<flag_key>:<targeting_key>" with SHA-256; use the first 8 bytes as a big-endian integer; modulo BUCKETS
    return 0


class FlagEvaluator:
    def __init__(self, flags):
        self._flags = {flag.key: flag for flag in flags}

    def evaluate_bool(self, flag_key, context, default):
        # TODO(9): unknown flag -> default, reason ERROR, code FLAG_NOT_FOUND
        # TODO(9): disabled flag -> default, reason DISABLED
        # TODO(9): targetingKey in allow -> True, reason TARGETING_MATCH
        # TODO(9): rollout >= 100 -> True and rollout <= 0 -> False, reason STATIC
        # TODO(9): no targetingKey -> default, reason ERROR, code TARGETING_KEY_MISSING
        # TODO(9): else bucket(flag_key, targetingKey) < rollout * BUCKETS / 100, reason SPLIT
        return Evaluation(flag_key, default, "DEFAULT")
