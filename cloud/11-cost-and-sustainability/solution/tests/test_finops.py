import os
import unittest
from decimal import Decimal

import finops as f

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def rows():
    return f.read_focus(os.path.join(FIX, "focus.csv"))


class ReadFocusTest(unittest.TestCase):
    def test_rows_and_types(self):
        data = rows()
        self.assertEqual(len(data), 7)
        self.assertEqual(data[0]["EffectiveCost"], Decimal("100.00"))
        self.assertEqual(data[0]["BilledCost"], Decimal("120.00"))
        self.assertEqual(data[0]["Tags"], {"team": "payments", "env": "prod"})

    def test_empty_tags_become_an_empty_dict(self):
        data = rows()
        self.assertEqual(data[3]["Tags"], {})
        self.assertEqual(data[6]["Tags"], {})

    def test_missing_columns_are_reported(self):
        with self.assertRaises(ValueError) as context:
            f.read_focus(os.path.join(FIX, "focus_bad.csv"))
        self.assertIn("EffectiveCost", str(context.exception))


class AllocationTest(unittest.TestCase):
    def test_cost_by_team_with_unallocated_bucket(self):
        result = f.cost_by_tag(rows(), "team")
        self.assertEqual(
            result,
            {"payments": Decimal("130.00"), "search": Decimal("280.00"), "unallocated": Decimal("80.50")},
        )

    def test_buckets_add_up_to_the_total(self):
        data = rows()
        total = sum(r["EffectiveCost"] for r in data)
        self.assertEqual(sum(f.cost_by_tag(data, "team").values()), total)
        self.assertEqual(total, Decimal("490.50"))

    def test_other_key(self):
        result = f.cost_by_tag(rows(), "env")
        self.assertEqual(result["prod"], Decimal("380.00"))
        self.assertEqual(result["dev"], Decimal("50.00"))
        self.assertEqual(result["unallocated"], Decimal("60.50"))

    def test_empty_tag_value_is_unallocated(self):
        data = [{"Tags": {"team": ""}, "EffectiveCost": Decimal("5")}]
        self.assertEqual(f.cost_by_tag(data, "team"), {"unallocated": Decimal("5")})


class UnitCostTest(unittest.TestCase):
    def test_cost_per_1000_requests(self):
        self.assertEqual(f.unit_cost(Decimal("490.50"), 2452500), Decimal("0.2000"))

    def test_rounding(self):
        self.assertEqual(f.unit_cost(Decimal("1"), 3000), Decimal("0.3333"))

    def test_other_unit_size(self):
        self.assertEqual(f.unit_cost(Decimal("10"), 500, per=100), Decimal("2.0000"))

    def test_zero_requests(self):
        with self.assertRaises(ValueError):
            f.unit_cost(Decimal("10"), 0)


class PercentileTest(unittest.TestCase):
    def test_nearest_rank(self):
        samples = list(range(1, 101))
        self.assertEqual(f.percentile(samples, 50), 50)
        self.assertEqual(f.percentile(samples, 95), 95)
        self.assertEqual(f.percentile(samples, 100), 100)

    def test_unsorted_input_and_small_sets(self):
        self.assertEqual(f.percentile([9, 1, 5], 50), 5)
        self.assertEqual(f.percentile([7], 99), 7)
        self.assertEqual(f.percentile([4, 8], 0), 4)

    def test_empty(self):
        with self.assertRaises(ValueError):
            f.percentile([], 95)


class RightsizeTest(unittest.TestCase):
    def setUp(self):
        self.cpu = [100 + 10 * i for i in range(20)]
        self.mem = [500 + i for i in range(100)]

    def test_oversized_cpu_and_right_sized_memory(self):
        result = f.recommend_rightsize(self.cpu, self.mem, 1000, 1024)
        self.assertEqual(result["cpu"], {"recommended": 336, "action": "downsize"})
        self.assertEqual(result["memory"], {"recommended": 718, "action": "keep"})

    def test_undersized_cpu(self):
        result = f.recommend_rightsize(self.cpu, self.mem, 300, 1024)
        self.assertEqual(result["cpu"]["action"], "upsize")

    def test_headroom(self):
        result = f.recommend_rightsize(self.cpu, self.mem, 1000, 1024, headroom_percent=50)
        self.assertEqual(result["cpu"]["recommended"], 420)


class SciTest(unittest.TestCase):
    def test_formula(self):
        self.assertEqual(f.sci(0.5, 400, 50, 1000), Decimal("0.25"))

    def test_embodied_only(self):
        self.assertEqual(f.sci(0, 400, 30, 10), Decimal("3"))

    def test_zero_units(self):
        with self.assertRaises(ValueError):
            f.sci(1, 1, 1, 0)


if __name__ == "__main__":
    unittest.main()
