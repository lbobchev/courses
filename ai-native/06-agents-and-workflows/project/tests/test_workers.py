import json
import threading
import unittest

from agentkit.budget import Budget, BudgetExceeded, Limits, Prices
from agentkit.workers import orchestrate
from fake_client import FakeClient, json_response, request_problems, text_response

SUBTASKS = [
    {"title": "alpha", "instruction": "Do alpha"},
    {"title": "beta", "instruction": "Do beta"},
    {"title": "gamma", "instruction": "Do gamma"},
]


def make_budget(max_steps=20):
    return Budget(Limits(max_steps, 100_000, 10.0), Prices(4.0, 20.0))


def role_of(request):
    system = request["system"]
    if system.startswith("Split"):
        return "planner"
    if system.startswith("You solve"):
        return "worker"
    return "synthesizer"


class OrchestratorTests(unittest.TestCase):
    def test_planner_workers_and_synthesizer_run_in_order(self):
        def handler(request):
            role = role_of(request)
            if role == "planner":
                return json_response({"subtasks": SUBTASKS})
            if role == "worker":
                return text_response("result of " + request["messages"][0]["content"])
            return text_response("final answer")

        client = FakeClient(handler=handler)
        result = orchestrate(client, "Big task", budget=make_budget())
        self.assertEqual(result.titles, ["alpha", "beta", "gamma"])
        self.assertEqual(result.outputs, ["result of Do alpha", "result of Do beta", "result of Do gamma"])
        self.assertEqual(result.answer, "final answer")
        roles = [role_of(r) for r in client.requests]
        self.assertEqual(roles[0], "planner")
        self.assertEqual(roles[-1], "synthesizer")
        self.assertEqual(roles.count("worker"), 3)

    def test_each_worker_has_its_own_history(self):
        def handler(request):
            role = role_of(request)
            if role == "planner":
                return json_response({"subtasks": SUBTASKS})
            if role == "worker":
                return text_response("ok")
            return text_response("done")

        client = FakeClient(handler=handler)
        orchestrate(client, "Big task", budget=make_budget())
        workers = [r for r in client.requests if role_of(r) == "worker"]
        contents = sorted(r["messages"][0]["content"] for r in workers)
        self.assertEqual(contents, ["Do alpha", "Do beta", "Do gamma"])
        for request in workers:
            self.assertEqual(len(request["messages"]), 1)
            self.assertNotIn("Big task", request["messages"][0]["content"])
            self.assertEqual(request_problems(request), [])

    def test_workers_run_in_parallel_threads(self):
        barrier = threading.Barrier(3, timeout=5)
        threads = set()

        def handler(request):
            role = role_of(request)
            if role == "planner":
                return json_response({"subtasks": SUBTASKS})
            if role == "worker":
                threads.add(threading.get_ident())
                barrier.wait()
                return text_response("ok")
            return text_response("done")

        orchestrate(FakeClient(handler=handler), "Big task", budget=make_budget(), max_workers=3)
        self.assertEqual(len(threads), 3)

    def test_output_order_follows_the_plan_not_the_finish_time(self):
        first_may_finish = threading.Event()

        def handler(request):
            role = role_of(request)
            if role == "planner":
                return json_response({"subtasks": SUBTASKS[:2]})
            if role == "worker":
                if request["messages"][0]["content"] == "Do alpha":
                    first_may_finish.wait(timeout=5)
                    return text_response("A")
                first_may_finish.set()
                return text_response("B")
            return text_response("done")

        result = orchestrate(FakeClient(handler=handler), "Big task", budget=make_budget(), max_workers=2)
        self.assertEqual(result.outputs, ["A", "B"])

    def test_synthesizer_sees_every_result_with_its_title(self):
        def handler(request):
            role = role_of(request)
            if role == "planner":
                return json_response({"subtasks": SUBTASKS[:2]})
            if role == "worker":
                return text_response("out-" + request["messages"][0]["content"].split()[-1])
            return text_response("done")

        client = FakeClient(handler=handler)
        orchestrate(client, "Big task", budget=make_budget())
        content = client.requests[-1]["messages"][0]["content"]
        self.assertIn("<task>\nBig task\n</task>", content)
        self.assertIn('title="alpha"', content)
        self.assertIn("out-alpha", content)
        self.assertIn("out-beta", content)

    def test_planner_request_uses_a_schema(self):
        client = FakeClient(
            handler=lambda r: json_response({"subtasks": []}) if role_of(r) == "planner" else text_response("x")
        )
        orchestrate(client, "Big task", budget=make_budget())
        schema = client.requests[0]["output_config"]["format"]["schema"]
        self.assertEqual(schema["required"], ["subtasks"])
        self.assertEqual(request_problems(client.requests[0]), [])

    def test_subtask_count_is_capped(self):
        many = [{"title": f"t{i}", "instruction": f"i{i}"} for i in range(9)]

        def handler(request):
            role = role_of(request)
            if role == "planner":
                return json_response({"subtasks": many})
            return text_response("ok")

        client = FakeClient(handler=handler)
        result = orchestrate(client, "Big task", budget=make_budget(), max_subtasks=4)
        self.assertEqual(len(result.outputs), 4)

    def test_shared_budget_counts_every_call_from_every_thread(self):
        def handler(request):
            role = role_of(request)
            if role == "planner":
                return json_response({"subtasks": SUBTASKS})
            return text_response("ok")

        budget = make_budget()
        orchestrate(FakeClient(handler=handler), "Big task", budget=budget)
        self.assertEqual(budget.steps, 5)

    def test_budget_error_from_a_worker_reaches_the_caller(self):
        def handler(request):
            if role_of(request) == "planner":
                return json_response({"subtasks": SUBTASKS})
            return text_response("ok")

        with self.assertRaises(BudgetExceeded):
            orchestrate(FakeClient(handler=handler), "Big task", budget=make_budget(max_steps=2))


if __name__ == "__main__":
    unittest.main()
