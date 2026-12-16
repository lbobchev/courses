from dataclasses import asdict, dataclass
from typing import Any

SEVERITIES = ("low", "medium", "high", "critical")
OPERATORS = ("eq", "ne", "in", "not_in", "gte", "lte")
SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
STATUSES = ("pass", "fail", "missing", "unmanaged")


class BaselineError(ValueError):
    pass


@dataclass(frozen=True)
class Result:
    id: str
    name: str
    severity: str
    status: str
    operator: str
    expected: Any
    actual: Any
    standard: str

    def to_dict(self):
        return asdict(self)
