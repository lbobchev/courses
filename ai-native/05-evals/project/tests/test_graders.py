import unittest

from dataset import Case
from graders import grade_contains, grade_exact, make_json_field_grader, normalize


class NormalizeTests(unittest.TestCase):
    def test_case_space_period_and_fences(self):
        self.assertEqual(normalize("  The   ANSWER.\n"), "the answer")
        self.assertEqual(normalize("```\n42\n```"), "42")
        self.assertEqual(normalize("```json\n{\"a\": 1}\n```"), '{"a": 1}')


class ExactTests(unittest.TestCase):
    def test_match_ignores_case_whitespace_and_final_period(self):
        case = Case("a", "q", "Paris")
        self.assertEqual(grade_exact(case, " paris. ").score, 1.0)

    def test_numbers_match_by_value(self):
        self.assertEqual(grade_exact(Case("a", "q", "4"), "4.0").score, 1.0)
        self.assertEqual(grade_exact(Case("a", "q", "4"), "5").score, 0.0)

    def test_sentence_around_the_answer_is_not_exact(self):
        grade = grade_exact(Case("a", "q", "Paris"), "The capital is Paris")
        self.assertEqual(grade.score, 0.0)
        self.assertIn("expected 'paris'", grade.reason)

    def test_empty_output_fails(self):
        self.assertEqual(grade_exact(Case("a", "q", "Paris"), "").score, 0.0)


class ContainsTests(unittest.TestCase):
    def test_contains(self):
        case = Case("a", "q", "Paris")
        self.assertEqual(grade_contains(case, "The capital is PARIS.").score, 1.0)
        self.assertEqual(grade_contains(case, "I do not know").score, 0.0)


class JsonFieldTests(unittest.TestCase):
    def setUp(self):
        self.grade = make_json_field_grader("result.label")

    def test_match_in_plain_and_fenced_json(self):
        case = Case("a", "q", "Positive")
        self.assertEqual(self.grade(case, '{"result": {"label": "positive"}}').score, 1.0)
        self.assertEqual(self.grade(case, '```json\n{"result": {"label": "Positive"}}\n```').score, 1.0)

    def test_wrong_value(self):
        grade = self.grade(Case("a", "q", "positive"), '{"result": {"label": "negative"}}')
        self.assertEqual(grade.score, 0.0)
        self.assertIn("got 'negative'", grade.reason)

    def test_not_json_and_missing_field_have_different_reasons(self):
        case = Case("a", "q", "positive")
        self.assertEqual(self.grade(case, "positive").reason, "the output is not valid JSON")
        self.assertEqual(self.grade(case, '{"result": {}}').reason, "the field 'result.label' is missing")
        self.assertEqual(self.grade(case, '{"result": 5}').score, 0.0)

    def test_non_string_expected_value(self):
        grade = make_json_field_grader("count")
        self.assertEqual(grade(Case("a", "q", 3), '{"count": 3}').score, 1.0)
        self.assertEqual(grade(Case("a", "q", 3), '{"count": "3"}').score, 0.0)


class OracleAndNullTests(unittest.TestCase):
    CASES = [Case("a", "q", "paris"), Case("b", "q", "42"), Case("c", "q", "blue")]

    def test_oracle_passes_everything_and_null_baselines_fail(self):
        oracle = sum(grade_exact(c, str(c.expected)).score for c in self.CASES) / 3
        empty = sum(grade_exact(c, "").score for c in self.CASES) / 3
        constant = sum(grade_exact(c, "yes").score for c in self.CASES) / 3
        self.assertEqual((oracle, empty, constant), (1.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
