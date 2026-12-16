import threading
from dataclasses import dataclass


@dataclass(frozen=True)
class Prices:
    input_per_mtok: float
    output_per_mtok: float


@dataclass(frozen=True)
class Limits:
    max_steps: int
    max_tokens: int
    max_usd: float


class BudgetExceeded(Exception):
    def __init__(self, resource):
        super().__init__(f"budget exceeded: {resource}")
        self.resource = resource


class Budget:
    def __init__(self, limits, prices):
        self.limits = limits
        self.prices = prices
        self.steps = 0
        self.tokens = 0
        self.usd = 0.0
        self._lock = threading.Lock()

    def charge(self, usage):
        used_in = usage.input_tokens
        used_out = usage.output_tokens
        cost = (used_in * self.prices.input_per_mtok + used_out * self.prices.output_per_mtok) / 1_000_000
        with self._lock:
            self.steps += 1
            self.tokens += used_in + used_out
            self.usd += cost
            if self.steps > self.limits.max_steps:
                raise BudgetExceeded("steps")
            if self.tokens > self.limits.max_tokens:
                raise BudgetExceeded("tokens")
            if self.usd > self.limits.max_usd:
                raise BudgetExceeded("usd")
