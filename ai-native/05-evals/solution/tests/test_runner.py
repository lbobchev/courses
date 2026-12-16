import unittest

from dataset import Case
from graders import grade_exact
from judge import JudgeError
from runner import Row, build_task_request, estimate_cost, per_case_scores, run_eval, summarize
from tests.fake_client import FakeClient, message, text_block, text_response, thinking_block

CASES = [Case("a", "2+2?", "4", ("math",)), Case("b", "3+3?", "6", ("math",)), Case("c", "Capital?", "paris", ("geo",))]


def by_input(answers):
    return lambda kwargs: text_response(answers[kwargs["messages"][0]["content"]])


class RequestTests(unittest.TestCase):
    def test_request_rules(self):
        request = build_task_request(CASES[0], system="Answer with the number only.", effort="low")
        self.assertEqual(request["model"], "claude-opus-5-5")
        self.assertEqual(request["output_config"], {"effort": "low"})
        self.assertEqual(request["system"], "Answer with the number only.")
        self.assertEqual(request["messages"], [{"role": "user", "content": "2+2?"}])
        for name in ("temperature", "top_p", "top_k", "thinking"):
            self.assertNotIn(name, request)

    def test_no_system_key_without_a_system_prompt(self):
        self.assertNotIn("system", build_task_request(CASES[0]))


class RunTests(unittest.TestCase):
    def test_rows_are_scored_and_keep_the_run_data(self):
        client = FakeClient([by_input({"2+2?": "4", "3+3?": "7", "Capital?": "Paris."})] * 3)
        result = run_eval(client, CASES, grade_exact)
        self.assertEqual([(r.case_id, r.status, r.score) for r in result.rows], [("a", "ok", 1.0), ("b", "ok", 0.0), ("c", "ok", 1.0)])
        self.assertEqual(result.errors, [])
        self.assertEqual(result.rows[0].tags, ("math",))
        self.assertEqual(result.rows[0].model, "claude-opus-5-5")
        self.assertEqual(result.rows[0].usage["input_tokens"], 10)
        self.assertEqual(result.rows[1].output, "7")

    def test_reps_run_each_case_more_than_once(self):
        client = FakeClient([text_response("4")] * 4)
        result = run_eval(client, CASES[:2], grade_exact, reps=2)
        self.assertEqual([(r.case_id, r.rep) for r in result.rows], [("a", 0), ("a", 1), ("b", 0), ("b", 1)])
        self.assertEqual(len(client.calls), 4)

    def test_truncated_output_is_not_scored(self):
        client = FakeClient([text_response("4", stop_reason="max_tokens")])
        row = run_eval(client, CASES[:1], grade_exact).rows[0]
        self.assertEqual((row.status, row.score), ("truncated", None))

    def test_refusal_is_a_scored_failure(self):
        client = FakeClient([text_response("", stop_reason="refusal")])
        row = run_eval(client, CASES[:1], grade_exact).rows[0]
        self.assertEqual((row.status, row.score), ("refused", 0.0))

    def test_api_error_goes_to_errors_not_to_rows(self):
        client = FakeClient([RuntimeError("boom"), text_response("6")])
        result = run_eval(client, CASES[:2], grade_exact)
        self.assertEqual([r.case_id for r in result.rows], ["b"])
        self.assertEqual(result.errors, [{"case_id": "a", "rep": 0, "kind": "api_error", "message": "RuntimeError"}])

    def test_served_model_mismatch_is_an_error(self):
        client = FakeClient([message([text_block("4")], model="claude-sonnet-5-5")])
        result = run_eval(client, CASES[:1], grade_exact)
        self.assertEqual(result.rows, [])
        self.assertEqual(result.errors[0]["kind"], "model_mismatch")

    def test_grader_error_goes_to_errors(self):
        def broken(case, output):
            raise JudgeError("no verdict")

        result = run_eval(FakeClient([text_response("4")]), CASES[:1], broken)
        self.assertEqual(result.rows, [])
        self.assertEqual(result.errors[0]["kind"], "grader_error")

    def test_thinking_blocks_are_not_part_of_the_output(self):
        reply = message([thinking_block("hmm"), text_block("4")])
        self.assertEqual(run_eval(FakeClient([reply]), CASES[:1], grade_exact).rows[0].output, "4")

    def test_system_prompt_is_sent_on_every_call(self):
        client = FakeClient([text_response("4")] * 2)
        run_eval(client, CASES[:2], grade_exact, system="Be brief.")
        self.assertTrue(all(call["system"] == "Be brief." for call in client.calls))


class SummaryTests(unittest.TestCase):
    def rows(self):
        return [
            Row("a", 0, "ok", score=1.0),
            Row("a", 1, "ok", score=0.0),
            Row("b", 0, "refused", score=0.0),
            Row("c", 0, "truncated"),
            Row("d", 0, "ok", score=1.0),
        ]

    def test_per_case_score_is_the_mean_over_reps_and_skips_truncated_rows(self):
        self.assertEqual(per_case_scores(self.rows()), {"a": 0.5, "b": 0.0, "d": 1.0})

    def test_summary_counts_each_status_and_leaves_truncated_cases_out_of_the_mean(self):
        self.assertEqual(
            summarize(self.rows()),
            {"cases": 3, "mean": 0.5, "ok": 3, "refused": 1, "truncated": 1},
        )

    def test_summary_of_nothing(self):
        self.assertEqual(summarize([])["mean"], None)

    def test_cost_comes_from_recorded_usage(self):
        rows = [
            Row("a", 0, "ok", score=1.0, usage={"input_tokens": 1000, "output_tokens": 500}),
            Row("b", 0, "ok", score=1.0, usage={"input_tokens": 3000, "output_tokens": 1500}),
        ]
        self.assertAlmostEqual(estimate_cost(rows, 4.0, 20.0), 0.056)

    def test_row_to_dict_is_json_ready(self):
        data = Row("a", 0, "ok", score=1.0, tags=("x",)).to_dict()
        self.assertEqual(data["tags"], ["x"])
        self.assertEqual(data["case_id"], "a")


if __name__ == "__main__":
    unittest.main()
