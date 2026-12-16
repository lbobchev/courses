import unittest

from cfgkit import Flag, FlagEvaluator, bucket


def evaluator(**kwargs):
    return FlagEvaluator([Flag("checkout", **kwargs)])


class BucketTests(unittest.TestCase):
    def test_bucket_is_stable_across_processes(self):
        self.assertEqual(bucket("checkout", "user-1"), 2447)
        self.assertEqual(bucket("checkout", "user-2"), 679)

    def test_bucket_depends_on_the_flag_key(self):
        self.assertEqual(bucket("search", "user-1"), 5187)

    def test_bucket_range(self):
        values = {bucket("checkout", f"user-{i}") for i in range(2000)}
        self.assertTrue(all(0 <= v < 10000 for v in values))
        self.assertGreater(len(values), 1500)


class EvaluateTests(unittest.TestCase):
    def test_unknown_flag_returns_default_with_error(self):
        result = evaluator().evaluate_bool("missing", {"targetingKey": "u"}, True)
        self.assertIs(result.value, True)
        self.assertEqual((result.reason, result.error_code), ("ERROR", "FLAG_NOT_FOUND"))

    def test_disabled_flag_returns_default(self):
        result = evaluator(enabled=False).evaluate_bool("checkout", {"targetingKey": "u"}, False)
        self.assertIs(result.value, False)
        self.assertEqual(result.reason, "DISABLED")

    def test_full_and_zero_rollout_need_no_targeting_key(self):
        on = evaluator(rollout=100).evaluate_bool("checkout", {}, False)
        off = evaluator(rollout=0).evaluate_bool("checkout", {}, True)
        self.assertEqual((on.value, on.reason), (True, "STATIC"))
        self.assertEqual((off.value, off.reason), (False, "STATIC"))

    def test_partial_rollout_needs_a_targeting_key(self):
        result = evaluator(rollout=50).evaluate_bool("checkout", {}, False)
        self.assertIs(result.value, False)
        self.assertEqual((result.reason, result.error_code), ("ERROR", "TARGETING_KEY_MISSING"))

    def test_allow_list_wins_over_rollout(self):
        flags = evaluator(rollout=0, allow=frozenset({"vip"}))
        result = flags.evaluate_bool("checkout", {"targetingKey": "vip"}, False)
        self.assertEqual((result.value, result.reason), (True, "TARGETING_MATCH"))

    def test_decision_is_stable_per_user(self):
        flags = evaluator(rollout=50)
        for user in ("user-1", "user-2", "user-3"):
            first = flags.evaluate_bool("checkout", {"targetingKey": user}, False)
            for _ in range(20):
                again = flags.evaluate_bool("checkout", {"targetingKey": user}, False)
                self.assertEqual(first, again)
            self.assertEqual(first.reason, "SPLIT")

    def test_rollout_share_is_close_to_the_percentage(self):
        flags = evaluator(rollout=30)
        users = [f"user-{i}" for i in range(10000)]
        enabled = sum(flags.evaluate_bool("checkout", {"targetingKey": u}, False).value for u in users)
        self.assertGreater(enabled, 2700)
        self.assertLess(enabled, 3300)

    def test_raising_the_rollout_keeps_enabled_users_enabled(self):
        low = evaluator(rollout=20)
        high = evaluator(rollout=40)
        for i in range(2000):
            context = {"targetingKey": f"user-{i}"}
            if low.evaluate_bool("checkout", context, False).value:
                self.assertTrue(high.evaluate_bool("checkout", context, False).value)


if __name__ == "__main__":
    unittest.main()
