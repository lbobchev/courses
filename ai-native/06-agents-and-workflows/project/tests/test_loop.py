import unittest

from agentkit.budget import Budget, BudgetExceeded, Limits, Prices
from agentkit.loop import run_agent
from agentkit.tools import Tool, ToolRegistry
from fake_client import (
    FakeClient,
    request_problems,
    response,
    text_block,
    text_response,
    thinking_block,
    tool_response,
    tool_use_block,
)

SCHEMA = {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"], "additionalProperties": False}


def make_budget(max_steps=10):
    return Budget(Limits(max_steps, 100_000, 10.0), Prices(4.0, 20.0))


def make_registry(approve=None):
    log = []
    tools = [
        Tool("echo", "Echo the value.", SCHEMA, lambda a: log.append(("echo", a)) or a["value"]),
        Tool("wipe", "Wipe the value.", SCHEMA, lambda a: log.append(("wipe", a)) or "wiped", dangerous=True),
    ]
    return ToolRegistry(tools, approve), log


class LoopTests(unittest.TestCase):
    def test_tool_call_then_final_answer(self):
        registry, log = make_registry()
        client = FakeClient([tool_response(("t1", "echo", {"value": "hi"})), text_response("done")])
        result = run_agent(client, task="Say hi", registry=registry, budget=make_budget())
        self.assertEqual((result.text, result.stop_reason, result.steps), ("done", "end_turn", 2))
        self.assertEqual(log, [("echo", {"value": "hi"})])

    def test_requests_follow_the_opus_rules(self):
        registry, _ = make_registry()
        client = FakeClient([tool_response(("t1", "echo", {"value": "x"})), text_response("ok")])
        run_agent(client, task="Go", registry=registry, budget=make_budget())
        for request in client.requests:
            self.assertEqual(request_problems(request), [])
            self.assertEqual([t["name"] for t in request["tools"]], ["echo", "wipe"])

    def test_parallel_calls_return_all_results_in_one_user_message(self):
        registry, _ = make_registry()
        first = tool_response(("a", "echo", {"value": "1"}), ("b", "echo", {"value": "2"}))
        client = FakeClient([first, text_response("done")])
        run_agent(client, task="Go", registry=registry, budget=make_budget())
        second = client.requests[1]["messages"]
        self.assertEqual([m["role"] for m in second], ["user", "assistant", "user"])
        results = second[2]["content"]
        self.assertEqual([r["tool_use_id"] for r in results], ["a", "b"])
        self.assertEqual([r["content"] for r in results], ["1", "2"])
        self.assertTrue(all(r["type"] == "tool_result" for r in results))

    def test_assistant_content_is_passed_back_unchanged(self):
        registry, _ = make_registry()
        content = [thinking_block(), text_block("Calling."), tool_use_block("t1", "echo", {"value": "x"})]
        client = FakeClient([response(content, stop_reason="tool_use"), text_response("ok")])
        run_agent(client, task="Go", registry=registry, budget=make_budget())
        self.assertIs(client.requests[1]["messages"][1]["content"], content)

    def test_tool_error_sets_is_error(self):
        registry, log = make_registry(approve=lambda name, args: False)
        client = FakeClient([tool_response(("t1", "wipe", {"value": "x"})), text_response("understood")])
        run_agent(client, task="Go", registry=registry, budget=make_budget())
        result = client.requests[1]["messages"][2]["content"][0]
        self.assertIs(result["is_error"], True)
        self.assertEqual(log, [])

    def test_successful_result_has_no_is_error_key(self):
        registry, _ = make_registry()
        client = FakeClient([tool_response(("t1", "echo", {"value": "x"})), text_response("ok")])
        run_agent(client, task="Go", registry=registry, budget=make_budget())
        self.assertNotIn("is_error", client.requests[1]["messages"][2]["content"][0])

    def test_approved_dangerous_call_runs(self):
        registry, log = make_registry(approve=lambda name, args: True)
        client = FakeClient([tool_response(("t1", "wipe", {"value": "x"})), text_response("ok")])
        run_agent(client, task="Go", registry=registry, budget=make_budget())
        self.assertEqual(log, [("wipe", {"value": "x"})])

    def test_pause_turn_sends_the_turn_back(self):
        registry, _ = make_registry()
        paused = response([text_block("working")], stop_reason="pause_turn")
        client = FakeClient([paused, text_response("finished")])
        result = run_agent(client, task="Go", registry=registry, budget=make_budget())
        self.assertEqual(result.text, "finished")
        self.assertEqual([m["role"] for m in client.requests[1]["messages"]], ["user", "assistant"])

    def test_refusal_stops_the_loop(self):
        registry, _ = make_registry()
        client = FakeClient([text_response("", stop_reason="refusal")])
        result = run_agent(client, task="Go", registry=registry, budget=make_budget())
        self.assertEqual(result.stop_reason, "refusal")
        self.assertEqual(len(client.requests), 1)

    def test_max_tokens_stops_the_loop_and_keeps_the_partial_text(self):
        registry, _ = make_registry()
        client = FakeClient([text_response("partial", stop_reason="max_tokens")])
        result = run_agent(client, task="Go", registry=registry, budget=make_budget())
        self.assertEqual((result.stop_reason, result.text), ("max_tokens", "partial"))

    def test_step_budget_ends_a_runaway_loop(self):
        registry, _ = make_registry()
        script = [tool_response((f"t{i}", "echo", {"value": "x"})) for i in range(10)]
        client = FakeClient(script)
        with self.assertRaises(BudgetExceeded) as caught:
            run_agent(client, task="Go", registry=registry, budget=make_budget(max_steps=3))
        self.assertEqual(caught.exception.resource, "steps")
        self.assertEqual(len(client.requests), 4)


if __name__ == "__main__":
    unittest.main()
