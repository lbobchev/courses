class BudgetExceeded(Exception):
    pass


def cost_usd(usage, prices: dict) -> float:
    def count(name: str) -> int:
        return getattr(usage, name, 0) or 0

    total = (
        count("input_tokens") * prices["input"]
        + count("output_tokens") * prices["output"]
        + count("cache_read_input_tokens") * prices["cache_read"]
        + count("cache_creation_input_tokens") * prices["cache_write"]
    )
    return total / 1_000_000


class SpendLimiter:
    def __init__(self, max_usd: float, max_calls: int, prices: dict):
        self.max_usd = max_usd
        self.max_calls = max_calls
        self.prices = prices
        self.spent_usd = 0.0
        self.calls = 0

    def check(self) -> None:
        if self.calls >= self.max_calls:
            raise BudgetExceeded(f"call limit reached: {self.max_calls}")
        if self.spent_usd >= self.max_usd:
            raise BudgetExceeded(f"spend limit reached: {self.max_usd} USD")

    def record(self, usage) -> None:
        self.calls += 1
        self.spent_usd += cost_usd(usage, self.prices)
