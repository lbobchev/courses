import os
import unittest
from decimal import Decimal

from fake_client import (
    FakeBadRequestError,
    FakeClient,
    make_message,
    text_block,
    text_message,
    thinking_block,
    tool_use_block,
    usage,
)
from messages_basics import (
    MODEL,
    Conversation,
    RefusalError,
    TruncatedError,
    UnexpectedStopError,
    Usage,
    ask,
    build_request,
    continue_if_truncated,
    cost_usd,
    estimate_input_cost,
    extract_text,
    load_price_table,
    read_response,
    send,
    user_message,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OPUS_PRICES = {
    "input": "4",
    "output": "20",
    "cache_write_5m": "5",
    "cache_write_1h": "8",
    "cache_read": "0.20",
    "batch_multiplier": "0.5",
}


class BuildRequestTests(unittest.TestCase):
    def test_default_request_shape(self):
        request = build_request([user_message("Hi")])
        self.assertEqual(request["model"], "claude-opus-5-5")
        self.assertEqual(MODEL, "claude-opus-5-5")
        self.assertEqual(request["max_tokens"], 16000)
        self.assertEqual(request["output_config"], {"effort": "medium"})
        self.assertEqual(request["messages"], [{"role": "user", "content": "Hi"}])

    def test_thinking_is_adaptive(self):
        request = build_request([user_message("Hi")])
        self.assertEqual(request["thinking"], {"type": "adaptive"})
        self.assertNotIn("budget_tokens", request["thinking"])

    def test_no_sampling_parameters(self):
        request = build_request([user_message("Hi")], effort="high")
        for key in ("temperature", "top_p", "top_k"):
            self.assertNotIn(key, request)

    def test_system_only_when_given(self):
        self.assertNotIn("system", build_request([user_message("Hi")]))
        request = build_request([user_message("Hi")], system="Be brief.")
        self.assertEqual(request["system"], "Be brief.")

    def test_every_effort_level_is_accepted(self):
        for level in ("low", "medium", "high", "xhigh", "max"):
            request = build_request([user_message("Hi")], effort=level)
            self.assertEqual(request["output_config"]["effort"], level)

    def test_unknown_effort_is_rejected(self):
        with self.assertRaises(ValueError):
            build_request([user_message("Hi")], effort="ultra")

    def test_bad_max_tokens_are_rejected(self):
        for value in (0, -5, True, "100", 1.5):
            with self.assertRaises(ValueError, msg=repr(value)):
                build_request([user_message("Hi")], max_tokens=value)

    def test_empty_messages_are_rejected(self):
        with self.assertRaises(ValueError):
            build_request([])

    def test_assistant_prefill_is_rejected(self):
        history = [user_message("Hi"), {"role": "assistant", "content": "Sure,"}]
        with self.assertRaises(ValueError):
            build_request(history)

    def test_input_messages_are_not_shared(self):
        original = [user_message("Hi")]
        request = build_request(original)
        request["messages"][0]["content"] = "changed"
        self.assertEqual(original[0]["content"], "Hi")


class ReadResponseTests(unittest.TestCase):
    def test_extract_text_skips_other_blocks(self):
        message = make_message(
            [thinking_block("hidden"), text_block("Hello, "), text_block("world")]
        )
        self.assertEqual(extract_text(message.content), "Hello, world")

    def test_extract_text_without_text_blocks(self):
        message = make_message([thinking_block()])
        self.assertEqual(extract_text(message.content), "")

    def test_end_turn_returns_text(self):
        reply = read_response(text_message("Done."))
        self.assertEqual(reply.text, "Done.")
        self.assertEqual(reply.stop_reason, "end_turn")
        self.assertFalse(reply.truncated)

    def test_stop_sequence_is_a_normal_finish(self):
        reply = read_response(text_message("A", stop_reason="stop_sequence"))
        self.assertFalse(reply.truncated)

    def test_max_tokens_marks_the_reply_as_truncated(self):
        reply = read_response(text_message("Part one", stop_reason="max_tokens"))
        self.assertTrue(reply.truncated)
        self.assertEqual(reply.text, "Part one")

    def test_context_window_stop_is_truncated(self):
        reply = read_response(
            text_message("Part", stop_reason="model_context_window_exceeded")
        )
        self.assertTrue(reply.truncated)

    def test_refusal_raises_with_category(self):
        message = text_message(
            "",
            stop_reason="refusal",
            stop_details={"category": "cyber", "explanation": "Blocked."},
        )
        with self.assertRaises(RefusalError) as caught:
            read_response(message)
        self.assertEqual(caught.exception.category, "cyber")
        self.assertEqual(caught.exception.explanation, "Blocked.")

    def test_refusal_without_details(self):
        with self.assertRaises(RefusalError) as caught:
            read_response(text_message("", stop_reason="refusal"))
        self.assertIsNone(caught.exception.category)

    def test_tool_use_and_pause_turn_are_unexpected(self):
        for reason in ("tool_use", "pause_turn", "something_new"):
            message = make_message(
                [tool_use_block("toolu_1", "get_time", {})], stop_reason=reason
            )
            with self.assertRaises(UnexpectedStopError, msg=reason) as caught:
                read_response(message)
            self.assertEqual(caught.exception.reason, reason)

    def test_content_is_not_read_for_a_refusal(self):
        class Guarded:
            stop_reason = "refusal"
            stop_details = None
            usage = None

            @property
            def content(self):
                raise AssertionError("content was read before stop_reason was handled")

        with self.assertRaises(RefusalError):
            read_response(Guarded())

    def test_usage_is_parsed(self):
        message = text_message(
            "x",
            message_usage=usage(
                input_tokens=100,
                output_tokens=40,
                cache_creation_input_tokens=30,
                cache_read_input_tokens=500,
            ),
        )
        parsed = read_response(message).usage
        self.assertEqual(parsed.input_tokens, 100)
        self.assertEqual(parsed.output_tokens, 40)
        self.assertEqual(parsed.cache_write_5m_tokens, 30)
        self.assertEqual(parsed.cache_write_1h_tokens, 0)
        self.assertEqual(parsed.cache_read_tokens, 500)

    def test_usage_splits_cache_writes_by_ttl(self):
        message = text_message(
            "x",
            message_usage=usage(
                cache_creation_input_tokens=30,
                cache_creation={
                    "ephemeral_5m_input_tokens": 10,
                    "ephemeral_1h_input_tokens": 20,
                },
            ),
        )
        parsed = read_response(message).usage
        self.assertEqual(parsed.cache_write_5m_tokens, 10)
        self.assertEqual(parsed.cache_write_1h_tokens, 20)


class SendTests(unittest.TestCase):
    def request(self, max_tokens):
        return build_request([user_message("Hi")], max_tokens=max_tokens)

    def test_small_request_uses_create(self):
        client = FakeClient([text_message("ok")])
        send(client, self.request(16000))
        self.assertEqual(client.calls, ["create"])

    def test_large_request_uses_streaming(self):
        client = FakeClient([text_message("ok")])
        reply = send(client, self.request(64000))
        self.assertEqual(client.calls, ["stream"])
        self.assertEqual(reply.text, "ok")

    def test_streaming_starts_above_16000(self):
        client = FakeClient([text_message("a"), text_message("b")])
        send(client, self.request(16000))
        send(client, self.request(16001))
        self.assertEqual(client.calls, ["create", "stream"])


class AskTests(unittest.TestCase):
    def test_returns_text_and_sends_a_valid_request(self):
        client = FakeClient([text_message("Paris")])
        answer = ask(client, "Capital of France?", system="Be brief.", effort="low")
        self.assertEqual(answer, "Paris")
        sent = client.requests[0]
        self.assertEqual(sent["model"], "claude-opus-5-5")
        self.assertEqual(sent["system"], "Be brief.")
        self.assertEqual(sent["output_config"], {"effort": "low"})
        self.assertEqual(sent["messages"], [{"role": "user", "content": "Capital of France?"}])
        for key in ("temperature", "top_p", "top_k", "tool_choice"):
            self.assertNotIn(key, sent)

    def test_truncated_reply_raises_with_partial_text(self):
        client = FakeClient([text_message("Half an ans", stop_reason="max_tokens")])
        with self.assertRaises(TruncatedError) as caught:
            ask(client, "Write a lot")
        self.assertEqual(caught.exception.partial_text, "Half an ans")
        self.assertEqual(caught.exception.reason, "max_tokens")

    def test_refusal_raises(self):
        client = FakeClient([text_message("", stop_reason="refusal")])
        with self.assertRaises(RefusalError):
            ask(client, "Something blocked")

    def test_long_output_request_streams(self):
        client = FakeClient([text_message("long")])
        self.assertEqual(ask(client, "Write a book", max_tokens=64000), "long")
        self.assertEqual(client.calls, ["stream"])


class ContinueTests(unittest.TestCase):
    def test_single_call_when_the_answer_is_complete(self):
        client = FakeClient([text_message("Complete.")])
        self.assertEqual(continue_if_truncated(client, "Go"), "Complete.")
        self.assertEqual(len(client.requests), 1)

    def test_continues_and_joins_the_parts(self):
        client = FakeClient(
            [
                text_message("The answer is ", stop_reason="max_tokens"),
                text_message("forty-two.", stop_reason="end_turn"),
            ]
        )
        result = continue_if_truncated(client, "What is the answer?")
        self.assertEqual(result, "The answer is forty-two.")
        second = client.requests[1]["messages"]
        self.assertEqual([m["role"] for m in second], ["user", "assistant", "user"])
        self.assertEqual(second[0]["content"], "What is the answer?")
        self.assertEqual(second[1]["content"], "The answer is ")
        self.assertIn("interrupted and ended with", second[2]["content"])
        self.assertIn("The answer is ", second[2]["content"])

    def test_the_last_message_is_always_a_user_message(self):
        client = FakeClient(
            [
                text_message("a", stop_reason="max_tokens"),
                text_message("b", stop_reason="max_tokens"),
                text_message("c"),
            ]
        )
        self.assertEqual(continue_if_truncated(client, "Go"), "abc")
        for request in client.requests:
            self.assertEqual(request["messages"][-1]["role"], "user")

    def test_gives_up_after_max_rounds(self):
        client = FakeClient([text_message("x", stop_reason="max_tokens") for _ in range(10)])
        with self.assertRaises(TruncatedError) as caught:
            continue_if_truncated(client, "Go", max_rounds=2)
        self.assertEqual(len(client.requests), 3)
        self.assertEqual(caught.exception.partial_text, "xxx")

    def test_stops_when_nothing_was_written(self):
        client = FakeClient([make_message([thinking_block()], stop_reason="max_tokens")])
        with self.assertRaises(TruncatedError):
            continue_if_truncated(client, "Go")
        self.assertEqual(len(client.requests), 1)

    def test_only_the_tail_is_quoted(self):
        long_part = "a" * 500
        client = FakeClient(
            [text_message(long_part, stop_reason="max_tokens"), text_message("end")]
        )
        continue_if_truncated(client, "Go")
        notice = client.requests[1]["messages"][-1]["content"]
        self.assertIn("a" * 200, notice)
        self.assertNotIn("a" * 201, notice)

    def test_options_are_kept_in_every_round(self):
        client = FakeClient(
            [text_message("a", stop_reason="max_tokens"), text_message("b")]
        )
        continue_if_truncated(client, "Go", system="S", effort="high", max_tokens=1000)
        for request in client.requests:
            self.assertEqual(request["system"], "S")
            self.assertEqual(request["output_config"], {"effort": "high"})
            self.assertEqual(request["max_tokens"], 1000)


class ConversationTests(unittest.TestCase):
    def test_history_grows_in_order(self):
        client = FakeClient([text_message("Hello Ada"), text_message("Your name is Ada")])
        chat = Conversation(client, system="Be kind.")
        self.assertEqual(chat.send("I am Ada"), "Hello Ada")
        self.assertEqual(chat.send("Who am I?"), "Your name is Ada")
        second = client.requests[1]["messages"]
        self.assertEqual(
            second,
            [
                {"role": "user", "content": "I am Ada"},
                {"role": "assistant", "content": "Hello Ada"},
                {"role": "user", "content": "Who am I?"},
            ],
        )
        self.assertEqual(client.requests[1]["system"], "Be kind.")
        self.assertEqual(len(chat.history), 4)

    def test_history_is_a_copy(self):
        client = FakeClient([text_message("ok")])
        chat = Conversation(client)
        chat.send("Hi")
        chat.history.append({"role": "user", "content": "forged"})
        chat.history[0]["content"] = "forged"
        self.assertEqual(len(chat.history), 2)
        self.assertEqual(chat.history[0]["content"], "Hi")

    def test_a_refusal_leaves_the_history_unchanged(self):
        client = FakeClient(
            [text_message("", stop_reason="refusal"), text_message("Fine")]
        )
        chat = Conversation(client)
        with self.assertRaises(RefusalError):
            chat.send("Blocked request")
        self.assertEqual(chat.history, [])
        self.assertEqual(chat.send("Next question"), "Fine")
        self.assertEqual(
            [m["role"] for m in client.requests[1]["messages"]], ["user"]
        )

    def test_truncation_leaves_the_history_unchanged(self):
        client = FakeClient([text_message("part", stop_reason="max_tokens")])
        chat = Conversation(client)
        with self.assertRaises(TruncatedError):
            chat.send("Long task")
        self.assertEqual(chat.history, [])

    def test_usage_is_summed(self):
        client = FakeClient(
            [
                text_message("a", message_usage=usage(input_tokens=10, output_tokens=5)),
                text_message("b", message_usage=usage(input_tokens=30, output_tokens=7)),
            ]
        )
        chat = Conversation(client)
        chat.send("1")
        chat.send("2")
        total = chat.total_usage()
        self.assertEqual(total.input_tokens, 40)
        self.assertEqual(total.output_tokens, 12)

    def test_options_reach_every_request(self):
        client = FakeClient([text_message("a"), text_message("b")])
        chat = Conversation(client, effort="low", max_tokens=2000)
        chat.send("1")
        chat.send("2")
        for request in client.requests:
            self.assertEqual(request["output_config"], {"effort": "low"})
            self.assertEqual(request["max_tokens"], 2000)

    def test_reset_clears_everything(self):
        client = FakeClient([text_message("a")])
        chat = Conversation(client)
        chat.send("1")
        chat.reset()
        self.assertEqual(chat.history, [])
        self.assertEqual(chat.total_usage(), Usage())


class CostTests(unittest.TestCase):
    def test_input_and_output(self):
        value = cost_usd(Usage(input_tokens=1000, output_tokens=500), OPUS_PRICES)
        self.assertEqual(value, Decimal("0.014"))

    def test_cache_reads_and_writes(self):
        value = cost_usd(
            Usage(cache_write_5m_tokens=10000, cache_write_1h_tokens=10000, cache_read_tokens=100000),
            OPUS_PRICES,
        )
        self.assertEqual(value, Decimal("0.05") + Decimal("0.08") + Decimal("0.02"))

    def test_batch_halves_the_cost(self):
        usage_value = Usage(input_tokens=1_000_000, output_tokens=1_000_000)
        self.assertEqual(cost_usd(usage_value, OPUS_PRICES), Decimal("24"))
        self.assertEqual(cost_usd(usage_value, OPUS_PRICES, batch=True), Decimal("12"))

    def test_result_is_a_decimal(self):
        self.assertIsInstance(cost_usd(Usage(input_tokens=1), OPUS_PRICES), Decimal)

    def test_prices_come_from_the_table(self):
        cheap = dict(OPUS_PRICES, input="1", output="2")
        value = cost_usd(Usage(input_tokens=1_000_000, output_tokens=1_000_000), cheap)
        self.assertEqual(value, Decimal("3"))

    def test_price_file_has_opus_5_5(self):
        table = load_price_table(os.path.join(ROOT, "prices.json"))
        row = table["claude-opus-5-5"]
        self.assertEqual(Decimal(row["input"]), Decimal("4"))
        self.assertEqual(Decimal(row["output"]), Decimal("20"))
        self.assertEqual(Decimal(row["cache_read"]), Decimal("0.20"))

    def test_estimate_input_cost_uses_count_tokens(self):
        client = FakeClient(token_counts=[250_000])
        request = build_request([user_message("Hi")], system="Be brief.")
        value = estimate_input_cost(client, request, OPUS_PRICES)
        self.assertEqual(value, Decimal("1"))
        self.assertEqual(client.calls, ["count_tokens"])
        counted = client.requests[0]
        self.assertEqual(counted["model"], "claude-opus-5-5")
        self.assertEqual(counted["system"], "Be brief.")
        self.assertEqual(counted["messages"], [{"role": "user", "content": "Hi"}])
        self.assertNotIn("max_tokens", counted)


class FakeClientGuardTests(unittest.TestCase):
    def test_the_fake_rejects_what_the_real_api_rejects(self):
        client = FakeClient([text_message("x")])
        with self.assertRaises(FakeBadRequestError):
            client.messages.create(
                model="claude-opus-5-5",
                max_tokens=10,
                temperature=0.2,
                messages=[user_message("Hi")],
            )


if __name__ == "__main__":
    unittest.main()
