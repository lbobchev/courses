from dataclasses import dataclass

PERIOD_MINUTES = 30 * 24 * 60


@dataclass(frozen=True)
class AlertRule:
    name: str
    long_minutes: int
    short_minutes: int
    burn_rate: float


DEFAULT_RULES = (
    AlertRule("page-1h", 60, 5, 14.4),
    AlertRule("page-6h", 360, 30, 6.0),
    AlertRule("ticket-3d", 4320, 360, 1.0),
)


def error_ratio(bad, total):
    return bad / total if total else 0.0


def burn_rate(ratio, slo_target):
    # TODO(10): the error ratio divided by the error budget (1 - slo_target)
    return 0.0


def budget_consumed(rate, window_minutes, period_minutes=PERIOD_MINUTES):
    return rate * window_minutes / period_minutes


def firing_alerts(slo_target, ratios, rules=DEFAULT_RULES):
    # TODO(10): ratios maps window minutes to an error ratio
    # TODO(10): a rule fires when the burn rate of BOTH its windows is at least rule.burn_rate; return the rule names
    return []
