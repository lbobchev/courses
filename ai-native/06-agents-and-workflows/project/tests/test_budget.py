import unittest

from agentkit.budget import Budget, BudgetExceeded, Limits, Prices
from fake_client import usage

PRICES = Prices(input_per_mtok=4.0, output_per_mtok=20.0)


def make(max_steps=5, max_tokens=1000, max_usd=1.0):
    return Budget(Limits(max_steps, max_tokens, max_usd), PRICES)


class BudgetTests(unittest.TestCase):
    def test_charge_adds_steps_tokens_and_cost(self):
        budget = make(max_tokens=10_000_000, max_usd=100.0)
        budget.charge(usage(1000, 500))
        budget.charge(usage(10, 5))
        self.assertEqual((budget.steps, budget.tokens), (2, 1515))

    def test_cost_uses_prices_as_data(self):
        budget = make(max_tokens=10_000_000, max_usd=100.0)
        budget.charge(usage(500_000, 100_000))
        self.assertAlmostEqual(budget.usd, 4.0 * 0.5 + 20.0 * 0.1)

    def test_step_limit(self):
        budget = make(max_steps=2)
        budget.charge(usage())
        budget.charge(usage())
        with self.assertRaises(BudgetExceeded) as caught:
            budget.charge(usage())
        self.assertEqual(caught.exception.resource, "steps")

    def test_token_limit(self):
        budget = make(max_tokens=100)
        with self.assertRaises(BudgetExceeded) as caught:
            budget.charge(usage(80, 40))
        self.assertEqual(caught.exception.resource, "tokens")

    def test_money_limit(self):
        budget = make(max_tokens=10_000_000, max_usd=0.01)
        with self.assertRaises(BudgetExceeded) as caught:
            budget.charge(usage(10_000, 1_000))
        self.assertEqual(caught.exception.resource, "usd")

    def test_exact_limit_is_allowed(self):
        budget = make(max_steps=1, max_tokens=15)
        budget.charge(usage(10, 5))


if __name__ == "__main__":
    unittest.main()
