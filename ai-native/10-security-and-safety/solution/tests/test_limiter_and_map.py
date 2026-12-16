import unittest
from types import SimpleNamespace

import limiter
import standards_map

PRICES = {"input": 4.0, "output": 20.0, "cache_read": 0.2, "cache_write": 5.0}


def usage(i=0, o=0, r=0, w=0):
    return SimpleNamespace(
        input_tokens=i,
        output_tokens=o,
        cache_read_input_tokens=r,
        cache_creation_input_tokens=w,
    )


class CostTest(unittest.TestCase):
    def test_each_field_has_its_own_price(self):
        self.assertAlmostEqual(limiter.cost_usd(usage(i=1_000_000), PRICES), 4.0)
        self.assertAlmostEqual(limiter.cost_usd(usage(o=1_000_000), PRICES), 20.0)
        self.assertAlmostEqual(limiter.cost_usd(usage(r=1_000_000), PRICES), 0.2)
        self.assertAlmostEqual(limiter.cost_usd(usage(w=1_000_000), PRICES), 5.0)

    def test_mixed(self):
        self.assertAlmostEqual(
            limiter.cost_usd(usage(1000, 500, 10_000, 2000), PRICES),
            0.004 + 0.010 + 0.002 + 0.010,
        )

    def test_missing_fields_count_as_zero(self):
        self.assertEqual(limiter.cost_usd(SimpleNamespace(input_tokens=None), PRICES), 0.0)


class SpendLimiterTest(unittest.TestCase):
    def test_check_passes_below_limits(self):
        lim = limiter.SpendLimiter(1.0, 3, PRICES)
        lim.check()

    def test_call_limit(self):
        lim = limiter.SpendLimiter(100.0, 2, PRICES)
        lim.record(usage())
        lim.record(usage())
        with self.assertRaises(limiter.BudgetExceeded):
            lim.check()

    def test_spend_limit(self):
        lim = limiter.SpendLimiter(0.5, 100, PRICES)
        lim.record(usage(o=30_000))
        self.assertAlmostEqual(lim.spent_usd, 0.6)
        with self.assertRaises(limiter.BudgetExceeded):
            lim.check()

    def test_record_counts_calls(self):
        lim = limiter.SpendLimiter(10, 10, PRICES)
        lim.record(usage(i=10))
        self.assertEqual(lim.calls, 1)


class StandardsMapTest(unittest.TestCase):
    def test_check_map_reports_problems(self):
        data = {
            "items": [
                {"id": "A", "control": "gate:PermissionGate"},
                {"id": "B", "control": ""},
                {"id": "C", "control": "gate:Nope"},
                {"id": "D", "control": "nomodule_xyz:thing"},
                {"id": "E", "control": "process:"},
                {"id": "F", "control": "free text"},
                {"id": "G", "control": "process:review by hand"},
            ]
        }
        problems = standards_map.check_map(data, ("A", "B", "C", "D", "E", "F", "G", "H"))
        self.assertEqual(
            problems,
            [
                "B: no control",
                "C: no Nope in gate",
                "D: module not found: nomodule_xyz",
                "E: empty process note",
                "F: control must be module:name or process:note",
                "H: missing",
            ],
        )

    def test_required_ids_cover_both_lists(self):
        self.assertEqual(standards_map.LLM_IDS[0], "LLM01:2025")
        self.assertEqual(standards_map.LLM_IDS[-1], "LLM10:2025")
        self.assertEqual(standards_map.AGENTIC_IDS[0], "ASI01")
        self.assertEqual(standards_map.AGENTIC_IDS[-1], "ASI10")

    def test_shipped_map_covers_every_item(self):
        data = standards_map.load_map()
        required = standards_map.LLM_IDS + standards_map.AGENTIC_IDS
        self.assertEqual(standards_map.check_map(data, required), [])

    def test_shipped_map_has_official_names(self):
        names = {i["id"]: i["name"] for i in standards_map.load_map()["items"]}
        self.assertEqual(names["LLM01:2025"], "Prompt Injection")
        self.assertEqual(names["LLM10:2025"], "Unbounded Consumption")
        self.assertEqual(names["ASI01"], "Agent Goal Hijack")
        self.assertEqual(names["ASI10"], "Rogue Agents")


if __name__ == "__main__":
    unittest.main()
