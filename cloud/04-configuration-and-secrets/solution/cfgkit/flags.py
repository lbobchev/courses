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
    digest = hashlib.sha256(f"{flag_key}:{targeting_key}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % BUCKETS


class FlagEvaluator:
    def __init__(self, flags):
        self._flags = {flag.key: flag for flag in flags}

    def evaluate_bool(self, flag_key, context, default):
        flag = self._flags.get(flag_key)
        if flag is None:
            return Evaluation(flag_key, default, "ERROR", "FLAG_NOT_FOUND")
        if not flag.enabled:
            return Evaluation(flag_key, default, "DISABLED")
        targeting_key = context.get("targetingKey")
        if targeting_key is not None and targeting_key in flag.allow:
            return Evaluation(flag_key, True, "TARGETING_MATCH")
        if flag.rollout >= 100:
            return Evaluation(flag_key, True, "STATIC")
        if flag.rollout <= 0:
            return Evaluation(flag_key, False, "STATIC")
        if not targeting_key:
            return Evaluation(flag_key, default, "ERROR", "TARGETING_KEY_MISSING")
        value = bucket(flag_key, targeting_key) < int(flag.rollout * BUCKETS / 100)
        return Evaluation(flag_key, value, "SPLIT")
