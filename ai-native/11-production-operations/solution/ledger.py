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
    write_5m, write_1h = cache_writes(usage)
    total = (
        _count(usage, "input_tokens") * price["input"]
        + _count(usage, "output_tokens") * price["output"]
        + _count(usage, "cache_read_input_tokens") * price["cache_read"]
        + write_5m * price["cache_write_5m"]
        + write_1h * price["cache_write_1h"]
    ) / 1_000_000
    return total * BATCH_FACTOR if batch else total


class UsageLedger:
    def __init__(self, prices: dict):
        self.prices = prices
        self.entries: list[dict] = []

    def record(self, label: str, model: str, usage, batch: bool = False) -> float:
        if model not in self.prices:
            raise KeyError(f"no price for model: {model}")
        cost = cost_usd(usage, self.prices[model], batch)
        self.entries.append(
            {"label": label, "model": model, "usage": usage, "batch": batch, "cost": cost}
        )
        return cost

    def total_usd(self) -> float:
        return sum(e["cost"] for e in self.entries)

    def by_label(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        for entry in self.entries:
            totals[entry["label"]] = totals.get(entry["label"], 0.0) + entry["cost"]
        return totals

    def cache_hit_rate(self) -> float:
        read = prompt = 0
        for entry in self.entries:
            usage = entry["usage"]
            write_5m, write_1h = cache_writes(usage)
            read += _count(usage, "cache_read_input_tokens")
            prompt += (
                _count(usage, "input_tokens")
                + _count(usage, "cache_read_input_tokens")
                + write_5m
                + write_1h
            )
        return read / prompt if prompt else 0.0

    def savings_usd(self) -> float:
        without_cache = 0.0
        for entry in self.entries:
            usage = entry["usage"]
            write_5m, write_1h = cache_writes(usage)
            prompt = (
                _count(usage, "input_tokens")
                + _count(usage, "cache_read_input_tokens")
                + write_5m
                + write_1h
            )
            price = self.prices[entry["model"]]
            cost = (
                prompt * price["input"] + _count(usage, "output_tokens") * price["output"]
            ) / 1_000_000
            without_cache += cost * BATCH_FACTOR if entry["batch"] else cost
        return without_cache - self.total_usd()
