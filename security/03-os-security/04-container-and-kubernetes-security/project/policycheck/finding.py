from dataclasses import asdict, dataclass

SEVERITIES = ("low", "medium", "high", "critical")


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    control: str
    message: str
    location: str

    def to_dict(self):
        return asdict(self)


def severity_rank(severity):
    return SEVERITIES.index(severity)
