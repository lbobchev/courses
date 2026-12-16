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
    return ratio / round(1.0 - slo_target, 12)


def budget_consumed(rate, window_minutes, period_minutes=PERIOD_MINUTES):
    return rate * window_minutes / period_minutes


def firing_alerts(slo_target, ratios, rules=DEFAULT_RULES):
    fired = []
    for rule in rules:
        long_rate = burn_rate(ratios[rule.long_minutes], slo_target)
        short_rate = burn_rate(ratios[rule.short_minutes], slo_target)
        if long_rate >= rule.burn_rate and short_rate >= rule.burn_rate:
            fired.append(rule.name)
    return fired
