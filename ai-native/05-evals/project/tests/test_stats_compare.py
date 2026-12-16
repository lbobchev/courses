import unittest

from compare import compare_runs
from runner import Row
from stats import bootstrap_ci, mean, pass_at_k, pass_pow_k, paired_bootstrap_ci, rough_noise_floor


def rows(scores, status="ok"):
    return [Row(case_id, 0, status, score=score) for case_id, score in scores.items()]


class BootstrapTests(unittest.TestCase):
    def test_constant_values_have_a_zero_width_interval(self):
        self.assertEqual(bootstrap_ci([1.0] * 10), (1.0, 1.0))

    def test_interval_contains_the_mean_and_is_ordered(self):
        values = [0.0, 1.0] * 50
        low, high = bootstrap_ci(values, seed=3)
        self.assertLessEqual(low, mean(values))
        self.assertGreaterEqual(high, mean(values))
        self.assertLess(high - low, 0.25)

    def test_same_seed_gives_the_same_interval(self):
        values = [0.0, 1.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0]
        self.assertEqual(bootstrap_ci(values, seed=7), bootstrap_ci(values, seed=7))
        self.assertNotEqual(bootstrap_ci(values, seed=7), bootstrap_ci(values, seed=8))

    def test_fewer_cases_give_a_wider_interval(self):
        wide = bootstrap_ci([0.0, 1.0] * 5, seed=1)
        narrow = bootstrap_ci([0.0, 1.0] * 100, seed=1)
        self.assertGreater(wide[1] - wide[0], narrow[1] - narrow[0])

    def test_empty_values(self):
        with self.assertRaises(ValueError):
            bootstrap_ci([])

    def test_paired_interval_of_a_constant_gain(self):
        self.assertEqual(paired_bootstrap_ci([0.0] * 6, [1.0] * 6), (1.0, 1.0))

    def test_paired_lengths_must_match(self):
        with self.assertRaises(ValueError):
            paired_bootstrap_ci([1.0], [1.0, 0.0])


class ConsistencyTests(unittest.TestCase):
    TRIALS = {"a": [True, True, True], "b": [True, False, True], "c": [False, False, False]}

    def test_pass_at_k_and_pass_pow_k(self):
        self.assertAlmostEqual(pass_at_k(self.TRIALS), 2 / 3)
        self.assertAlmostEqual(pass_pow_k(self.TRIALS), 1 / 3)

    def test_noise_floor_shrinks_with_cases_and_reps(self):
        self.assertAlmostEqual(rough_noise_floor(25, 2), 0.1414, places=4)
        self.assertAlmostEqual(rough_noise_floor(100, 2), 0.0707, places=4)


class CompareTests(unittest.TestCase):
    def test_clear_improvement(self):
        first = rows({f"c{i}": 0.0 for i in range(20)})
        second = rows({f"c{i}": 1.0 for i in range(20)})
        result = compare_runs(first, second)
        self.assertEqual((result.delta, result.verdict, result.cases, result.dropped), (1.0, "better", 20, 0))

    def test_clear_regression(self):
        result = compare_runs(rows({f"c{i}": 1.0 for i in range(20)}), rows({f"c{i}": 0.0 for i in range(20)}))
        self.assertEqual((result.delta, result.verdict), (-1.0, "worse"))

    def test_small_noisy_difference_is_no_difference(self):
        first = rows({f"c{i}": float(i % 2) for i in range(10)})
        flipped = {0: 1.0, 1: 0.0, 2: 1.0, 3: 0.0}
        second = rows({f"c{i}": flipped.get(i, float(i % 2)) for i in range(10)})
        result = compare_runs(first, second, seed=4)
        self.assertEqual(result.verdict, "no_difference")
        self.assertLess(result.low, 0)
        self.assertGreater(result.high, 0)

    def test_only_cases_scored_in_both_runs_count(self):
        first = rows({"a": 1.0, "b": 1.0, "c": 0.0})
        second = rows({"a": 1.0, "b": 0.0, "d": 1.0})
        result = compare_runs(first, second)
        self.assertEqual((result.cases, result.dropped, result.delta), (2, 2, -0.5))

    def test_truncated_rows_do_not_count_as_scored(self):
        first = rows({"a": 1.0, "b": 1.0})
        second = rows({"a": 1.0}) + [Row("b", 0, "truncated")]
        self.assertEqual(compare_runs(first, second).cases, 1)

    def test_no_common_case(self):
        with self.assertRaises(ValueError):
            compare_runs(rows({"a": 1.0}), rows({"b": 1.0}))

    def test_same_seed_same_result(self):
        first = rows({f"c{i}": float(i % 3 == 0) for i in range(12)})
        second = rows({f"c{i}": float(i % 4 == 0) for i in range(12)})
        self.assertEqual(compare_runs(first, second, seed=2), compare_runs(first, second, seed=2))


if __name__ == "__main__":
    unittest.main()
