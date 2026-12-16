import unittest

from agentkit.budget import Budget, Limits, Prices
from agentkit.optimizer import evaluate_optimize
from fake_client import FakeClient, json_response, request_problems, text_response


def make_budget():
    return Budget(Limits(20, 100_000, 10.0), Prices(4.0, 20.0))


def verdict(passed, feedback=""):
    return json_response({"passed": passed, "feedback": feedback})


class EvaluatorOptimizerTests(unittest.TestCase):
    def test_first_draft_passes(self):
        client = FakeClient([text_response("draft 1"), verdict(True)])
        result = evaluate_optimize(client, "Write it", criteria="Short", budget=make_budget())
        self.assertEqual((result.draft, result.rounds, result.passed), ("draft 1", 1, True))
        self.assertEqual(len(client.requests), 2)

    def test_revision_uses_the_feedback_and_the_previous_draft(self):
        client = FakeClient([text_response("draft 1"), verdict(False, "too long"), text_response("draft 2"), verdict(True)])
        result = evaluate_optimize(client, "Write it", criteria="Short", budget=make_budget())
        self.assertEqual((result.draft, result.rounds, result.passed), ("draft 2", 2, True))
        self.assertEqual(result.feedback, ["too long"])
        revision = client.requests[2]["messages"][0]["content"]
        self.assertIn("draft 1", revision)
        self.assertIn("too long", revision)

    def test_stops_at_the_maximum_round_count(self):
        script = [text_response("d1"), verdict(False, "f1"), text_response("d2"), verdict(False, "f2")]
        client = FakeClient(script)
        result = evaluate_optimize(client, "Write it", criteria="Short", budget=make_budget(), max_rounds=2)
        self.assertEqual((result.draft, result.rounds, result.passed), ("d2", 2, False))
        self.assertEqual(result.feedback, ["f1", "f2"])
        self.assertEqual(len(client.requests), 4)

    def test_one_round_never_revises(self):
        client = FakeClient([text_response("d1"), verdict(False, "bad")])
        result = evaluate_optimize(client, "Write it", criteria="Short", budget=make_budget(), max_rounds=1)
        self.assertEqual((result.draft, result.rounds, result.passed), ("d1", 1, False))
        self.assertEqual(len(client.requests), 2)

    def test_evaluator_gets_task_criteria_and_draft_with_a_schema(self):
        client = FakeClient([text_response("d1"), verdict(True)])
        evaluate_optimize(client, "Write it", criteria="Be short", budget=make_budget())
        request = client.requests[1]
        content = request["messages"][0]["content"]
        for part in ("Write it", "Be short", "d1"):
            self.assertIn(part, content)
        schema = request["output_config"]["format"]["schema"]
        self.assertEqual(schema["required"], ["passed", "feedback"])

    def test_all_requests_follow_the_opus_rules(self):
        client = FakeClient([text_response("d1"), verdict(False, "x"), text_response("d2"), verdict(True)])
        evaluate_optimize(client, "Write it", criteria="Short", budget=make_budget())
        for request in client.requests:
            self.assertEqual(request_problems(request), [])

    def test_every_call_is_charged(self):
        budget = make_budget()
        client = FakeClient([text_response("d1"), verdict(False, "x"), text_response("d2"), verdict(True)])
        evaluate_optimize(client, "Write it", criteria="Short", budget=budget)
        self.assertEqual(budget.steps, 4)


if __name__ == "__main__":
    unittest.main()
