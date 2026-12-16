BATCH_FACTOR = 0.5

PRICE_TABLE = {
    "claude-opus-5-5": {
        "input": 4.0,
        "output": 20.0,
        "cache_read": 0.20,
        "cache_write_5m": 5.0,
        "cache_write_1h": 8.0,
    },
}


def _count(obj, name: str) -> int:
    return getattr(obj, name, 0) or 0


def cache_writes(usage) -> tuple[int, int]:
    detail = getattr(usage, "cache_creation", None)
    if detail is not None:
        return (
            _count(detail, "ephemeral_5m_input_tokens"),
            _count(detail, "ephemeral_1h_input_tokens"),
        )
    return _count(usage, "cache_creation_input_tokens"), 0


def cost_usd(usage, price: dict, batch: bool = False) -> float:
    # TODO(1): Price the usage per million tokens: input, output, cache read, 5-minute and 1-hour cache writes. Batch costs half.
    raise NotImplementedError


class UsageLedger:
    def __init__(self, prices: dict):
        self.prices = prices
        self.entries: list[dict] = []

    def record(self, label: str, model: str, usage, batch: bool = False) -> float:
        # TODO(2): Look up the price (KeyError for an unknown model), store an entry, return the cost.
        raise NotImplementedError

    def total_usd(self) -> float:
        # TODO(2): Sum the cost of all entries.
        raise NotImplementedError

    def by_label(self) -> dict[str, float]:
        # TODO(2): Sum the cost for each label.
        raise NotImplementedError

    def cache_hit_rate(self) -> float:
        # TODO(3): Cache read tokens divided by all prompt tokens (uncached + read + writes).
        raise NotImplementedError

    def savings_usd(self) -> float:
        # TODO(4): The cost without caching, minus the real cost. Batch entries keep the batch factor.
        raise NotImplementedError
