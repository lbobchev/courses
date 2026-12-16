import shutil
import tempfile
import unittest
from datetime import datetime, timezone

from extract import RefusalError, TruncatedError
from loop import StepLimitError, run_tool_loop
from tests.fake_client import (
    FakeClient,
    message,
    text_block,
    text_response,
    thinking_block,
    tool_use_block,
    tool_use_response,
)
from tools import build_default_registry

NOW = datetime(2026, 12, 16, 10, 30, 0, tzinfo=timezone.utc)


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.registry = build_default_registry(self.root, NOW)

    def run_loop(self, script, **kwargs):
        client = FakeClient(script)
        result = run_tool_loop(client, self.registry, "question", **kwargs)
        return client, result

    def test_answer_without_tools(self):
        client, result = self.run_loop([text_response("Hello")])
        self.assertEqual((result.text, result.steps), ("Hello", 1))
        self.assertEqual(len(client.calls), 1)

    def test_request_rules(self):
        client, _ = self.run_loop([text_response("ok")], effort="high", system="Be brief.")
        request = client.calls[0]
        self.assertEqual(request["model"], "claude-opus-5-5")
        self.assertEqual(request["output_config"], {"effort": "high"})
        self.assertEqual(request["tool_choice"], {"type": "auto"})
        self.assertEqual(request["system"], "Be brief.")
        self.assertEqual(len(request["tools"]), 3)
        for name in ("temperature", "top_p", "top_k"):
            self.assertNotIn(name, request)

    def test_one_tool_round_trip(self):
        script = [
            tool_use_response([("calculator", {"expression": "17 * 23"}, "toolu_a")], text="I will calculate."),
            text_response("It is 391."),
        ]
        client, result = self.run_loop(script)
        self.assertEqual(result.text, "It is 391.")
        self.assertEqual(result.steps, 2)
        second = client.calls[1]["messages"]
        self.assertEqual([m["role"] for m in second], ["user", "assistant", "user"])
        self.assertEqual(second[2]["content"], [{"type": "tool_result", "tool_use_id": "toolu_a", "content": "391"}])

    def test_assistant_turn_is_sent_back_with_its_tool_use_blocks(self):
        script = [tool_use_response([("calculator", {"expression": "1+1"}, "toolu_a")]), text_response("2")]
        client, _ = self.run_loop(script)
        blocks = client.calls[1]["messages"][1]["content"]
        self.assertEqual([b.type for b in blocks], ["tool_use"])
        self.assertEqual(blocks[0].id, "toolu_a")

    def test_parallel_calls_answer_in_one_user_message_in_order(self):
        script = [
            tool_use_response(
                [
                    ("calculator", {"expression": "2 * 3"}, "toolu_1"),
                    ("get_time", {"offset_hours": 2}, "toolu_2"),
                    ("calculator", {"expression": "10 / 4"}, "toolu_3"),
                ]
            ),
            text_response("done"),
        ]
        client, result = self.run_loop(script)
        self.assertEqual(result.steps, 2)
        messages = client.calls[1]["messages"]
        self.assertEqual(len(messages), 3)
        results = messages[2]["content"]
        self.assertEqual([r["tool_use_id"] for r in results], ["toolu_1", "toolu_2", "toolu_3"])
        self.assertEqual([r["content"] for r in results], ["6", "2026-12-16T12:30:00+02:00", "2.5"])
        self.assertTrue(all(r["type"] == "tool_result" for r in results))

    def test_error_result_sets_is_error_only_when_needed(self):
        script = [
            tool_use_response([("calculator", {"expression": "1 / 0"}, "toolu_1"), ("calculator", {"expression": "1"}, "toolu_2")]),
            text_response("done"),
        ]
        client, _ = self.run_loop(script)
        first, second = client.calls[1]["messages"][2]["content"]
        self.assertIs(first["is_error"], True)
        self.assertEqual(first["content"], "Error: division by zero")
        self.assertNotIn("is_error", second)

    def test_unknown_tool_returns_an_error_and_the_model_can_recover(self):
        script = [tool_use_response([("weather", {}, "toolu_1")]), text_response("I have no weather tool.")]
        client, result = self.run_loop(script)
        self.assertEqual(result.text, "I have no weather tool.")
        self.assertIs(client.calls[1]["messages"][2]["content"][0]["is_error"], True)

    def test_two_rounds(self):
        script = [
            tool_use_response([("calculator", {"expression": "2 + 2"}, "toolu_1")]),
            tool_use_response([("calculator", {"expression": "4 * 4"}, "toolu_2")]),
            text_response("16"),
        ]
        client, result = self.run_loop(script)
        self.assertEqual(result.steps, 3)
        self.assertEqual(len(client.calls[2]["messages"]), 5)

    def test_thinking_and_text_blocks_around_tool_use(self):
        reply = message(
            [thinking_block(), text_block("Checking."), tool_use_block("calculator", {"expression": "3*3"}, "toolu_1")],
            stop_reason="tool_use",
        )
        client, result = self.run_loop([reply, text_response("9")])
        self.assertEqual(result.text, "9")
        self.assertEqual(len(client.calls[1]["messages"][2]["content"]), 1)

    def test_step_limit(self):
        script = [tool_use_response([("calculator", {"expression": "1"}, f"toolu_{i}")]) for i in range(5)]
        client = FakeClient(script)
        with self.assertRaises(StepLimitError):
            run_tool_loop(client, self.registry, "question", max_steps=3)
        self.assertEqual(len(client.calls), 3)

    def test_pause_turn_continues_without_a_new_user_message(self):
        paused = message([text_block("working")], stop_reason="pause_turn")
        client, result = self.run_loop([paused, text_response("finished")])
        self.assertEqual(result.text, "finished")
        roles = [m["role"] for m in client.calls[1]["messages"]]
        self.assertEqual(roles, ["user", "assistant"])

    def test_refusal_and_truncation_raise(self):
        with self.assertRaises(RefusalError):
            self.run_loop([text_response("", stop_reason="refusal")])
        with self.assertRaises(TruncatedError):
            self.run_loop([text_response("cut", stop_reason="max_tokens")])

    def test_unexpected_stop_reason(self):
        with self.assertRaises(ValueError):
            self.run_loop([text_response("x", stop_reason="surprise")])

    def test_final_text_joins_text_blocks_and_ignores_thinking(self):
        reply = message([thinking_block(), text_block("Part one. "), text_block("Part two.")])
        _, result = self.run_loop([reply])
        self.assertEqual(result.text, "Part one. Part two.")


if __name__ == "__main__":
    unittest.main()
