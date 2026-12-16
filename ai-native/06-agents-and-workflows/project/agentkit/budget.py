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
        # TODO(1): add one step and the tokens and cost of `usage`; raise BudgetExceeded("steps" | "tokens" | "usd") when a limit is passed.
        # Use self._lock so that threads can share one Budget. Cost = tokens * price per million.
        return None
