class BudgetExceeded(Exception):
    pass


def cost_usd(usage, prices: dict) -> float:
    # TODO(10): Price each usage field per million tokens. Treat a missing field as 0.
    raise NotImplementedError


class SpendLimiter:
    def __init__(self, max_usd: float, max_calls: int, prices: dict):
        self.max_usd = max_usd
        self.max_calls = max_calls
        self.prices = prices
        self.spent_usd = 0.0
        self.calls = 0

    def check(self) -> None:
        # TODO(11): Raise BudgetExceeded when the call limit or the spend limit is reached.
        raise NotImplementedError

    def record(self, usage) -> None:
        # TODO(11): Count the call and add its cost.
        raise NotImplementedError
