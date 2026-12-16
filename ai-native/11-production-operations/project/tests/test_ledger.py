import unittest
from types import SimpleNamespace

import ledger

PRICE = ledger.PRICE_TABLE["claude-opus-5-5"]


def usage(i=0, o=0, r=0, w=0, w5=None, w1=None):
    obj = SimpleNamespace(
        input_tokens=i,
        output_tokens=o,
        cache_read_input_tokens=r,
        cache_creation_input_tokens=w,
    )
    if w5 is not None or w1 is not None:
        obj.cache_creation = SimpleNamespace(
            ephemeral_5m_input_tokens=w5 or 0, ephemeral_1h_input_tokens=w1 or 0
        )
    return obj


class PriceTableTest(unittest.TestCase):
    def test_opus_5_5_prices_checked_2026_12_16(self):
        self.assertEqual(
            PRICE,
            {
                "input": 4.0,
                "output": 20.0,
                "cache_read": 0.20,
                "cache_write_5m": 5.0,
                "cache_write_1h": 8.0,
            },
        )


class CostTest(unittest.TestCase):
    def test_plain_input_and_output(self):
        self.assertAlmostEqual(ledger.cost_usd(usage(i=1_000_000, o=100_000), PRICE), 6.0)

    def test_cache_read_price(self):
        self.assertAlmostEqual(ledger.cost_usd(usage(r=1_000_000), PRICE), 0.2)

    def test_cache_write_without_detail_is_5_minute(self):
        self.assertAlmostEqual(ledger.cost_usd(usage(w=1_000_000), PRICE), 5.0)

    def test_cache_write_detail_splits_ttl(self):
        got = ledger.cost_usd(usage(w=2_000_000, w5=1_000_000, w1=1_000_000), PRICE)
        self.assertAlmostEqual(got, 5.0 + 8.0)

    def test_batch_halves_the_price(self):
        plain = ledger.cost_usd(usage(i=1000, o=1000, r=5000), PRICE)
        self.assertAlmostEqual(ledger.cost_usd(usage(i=1000, o=1000, r=5000), PRICE, batch=True), plain / 2)

    def test_missing_counts_are_zero(self):
        self.assertEqual(ledger.cost_usd(SimpleNamespace(input_tokens=None), PRICE), 0.0)


class LedgerTest(unittest.TestCase):
    def make(self):
        led = ledger.UsageLedger(ledger.PRICE_TABLE)
        led.record("triage", "claude-opus-5-5", usage(i=1000, o=500, r=9000))
        led.record("triage", "claude-opus-5-5", usage(i=1000, o=500, w=9000))
        led.record("report", "claude-opus-5-5", usage(i=2000, o=1000), batch=True)
        return led

    def test_record_returns_cost(self):
        led = ledger.UsageLedger(ledger.PRICE_TABLE)
        cost = led.record("x", "claude-opus-5-5", usage(i=1_000_000))
        self.assertAlmostEqual(cost, 4.0)

    def test_unknown_model(self):
        led = ledger.UsageLedger(ledger.PRICE_TABLE)
        with self.assertRaises(KeyError):
            led.record("x", "claude-unknown", usage())

    def test_totals(self):
        led = self.make()
        first = 0.004 + 0.010 + 0.0018
        second = 0.004 + 0.010 + 0.045
        third = (0.008 + 0.020) / 2
        self.assertAlmostEqual(led.total_usd(), first + second + third)
        self.assertAlmostEqual(led.by_label()["triage"], first + second)
        self.assertAlmostEqual(led.by_label()["report"], third)

    def test_cache_hit_rate_uses_all_prompt_tokens(self):
        led = self.make()
        self.assertAlmostEqual(led.cache_hit_rate(), 9000 / (10_000 + 10_000 + 2000))

    def test_cache_hit_rate_empty(self):
        self.assertEqual(ledger.UsageLedger(ledger.PRICE_TABLE).cache_hit_rate(), 0.0)

    def test_savings_can_be_negative_for_a_write_only_run(self):
        led = ledger.UsageLedger(ledger.PRICE_TABLE)
        led.record("x", "claude-opus-5-5", usage(w=1_000_000))
        self.assertAlmostEqual(led.savings_usd(), 4.0 - 5.0)

    def test_savings_for_reads(self):
        led = ledger.UsageLedger(ledger.PRICE_TABLE)
        led.record("x", "claude-opus-5-5", usage(r=1_000_000))
        self.assertAlmostEqual(led.savings_usd(), 4.0 - 0.2)


if __name__ == "__main__":
    unittest.main()
