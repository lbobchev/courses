from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


@dataclass(frozen=True)
class Config:
    failed_threshold: int = 5
    window_seconds: int = 300
    spray_users: int = 3
    work_start_hour: int = 7
    work_end_hour: int = 19
    sudo_groups: tuple = ("sudo", "wheel", "admin")


@dataclass(frozen=True)
class Event:
    time: datetime
    host: str
    source: str
    kind: str
    line_no: int
    fields: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    technique: str
    title: str
    time: datetime
    host: str
    subject: str
    details: dict[str, Any]
    evidence: tuple

    def to_dict(self):
        data = asdict(self)
        data["time"] = self.time.isoformat()
        data["evidence"] = [{"source": s, "line": n} for s, n in self.evidence]
        return data
