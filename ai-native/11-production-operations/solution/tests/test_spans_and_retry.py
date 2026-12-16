import unittest
from types import SimpleNamespace

from fake_client import FakeClient, refusal_response, text_response

import retry
import spans

REQUEST = {
    "model": "claude-opus-5-5",
    "max_tokens": 16000,
    "output_config": {"effort": "low"},
    "messages": [{"role": "user", "content": "secret customer text"}],
}


class UsageAttributesTest(unittest.TestCase):
    def test_input_tokens_include_cache(self):
        usage = SimpleNamespace(
            input_tokens=100,
            output_tokens=50,
            cache_read_input_tokens=900,
            cache_creation_input_tokens=20,
        )
        self.assertEqual(
            spans.usage_attributes(usage),
            {
                "gen_ai.usage.input_tokens": 1020,
                "gen_ai.usage.output_tokens": 50,
                "gen_ai.usage.cache_read.input_tokens": 900,
                "gen_ai.usage.cache_write.input_tokens": 20,
            },
        )

    def test_missing_counts_are_zero(self):
        got = spans.usage_attributes(SimpleNamespace(input_tokens=5))
        self.assertEqual(got["gen_ai.usage.input_tokens"], 5)
        self.assertEqual(got["gen_ai.usage.cache_read.input_tokens"], 0)


class BuildSpanTest(unittest.TestCase):
    def test_success(self):
        response = text_response("hi", input_tokens=10, output_tokens=5, cache_read=90)
        span = spans.build_span(REQUEST, response, 1000, 2000)
        self.assertEqual(span["name"], "anthropic.messages.create")
        self.assertEqual(span["kind"], "CLIENT")
        self.assertEqual(span["start_time_unix_nano"], 1000)
        self.assertEqual(span["end_time_unix_nano"], 2000)
        self.assertEqual(span["status"], {"code": "OK"})
        attrs = span["attributes"]
        self.assertEqual(attrs["gen_ai.operation.name"], "chat")
        self.assertEqual(attrs["gen_ai.provider.name"], "anthropic")
        self.assertEqual(attrs["gen_ai.request.model"], "claude-opus-5-5")
        self.assertEqual(attrs["gen_ai.request.max_tokens"], 16000)
        self.assertEqual(attrs["app.request.effort"], "low")
        self.assertEqual(attrs["gen_ai.response.id"], "msg_fake")
        self.assertEqual(attrs["gen_ai.response.model"], "claude-opus-5-5")
        self.assertEqual(attrs["gen_ai.response.finish_reasons"], ["end_turn"])
        self.assertEqual(attrs["anthropic.message.stop_reason"], "end_turn")
        self.assertEqual(attrs["gen_ai.usage.input_tokens"], 100)
        self.assertEqual(attrs["gen_ai.usage.output_tokens"], 5)

    def test_no_prompt_or_answer_text_in_attributes(self):
        span = spans.build_span(REQUEST, text_response("private answer"), 0, 1)
        flat = str(span["attributes"])
        self.assertNotIn("secret customer text", flat)
        self.assertNotIn("private answer", flat)

    def test_error_span(self):
        error = SimpleNamespace(type="rate_limit_error")
        span = spans.build_span(REQUEST, None, 5, 9, error=error)
        self.assertEqual(span["status"], {"code": "ERROR"})
        self.assertEqual(span["attributes"]["error.type"], "rate_limit_error")
        self.assertNotIn("gen_ai.response.id", span["attributes"])
        self.assertNotIn("gen_ai.usage.input_tokens", span["attributes"])

    def test_error_without_type_uses_class_name(self):
        span = spans.build_span(REQUEST, None, 0, 1, error=TimeoutError("x"))
        self.assertEqual(span["attributes"]["error.type"], "TimeoutError")

    def test_refusal_is_ok_with_finish_reason(self):
        span = spans.build_span(REQUEST, refusal_response("cyber"), 0, 1)
        self.assertEqual(span["status"], {"code": "OK"})
        self.assertEqual(span["attributes"]["gen_ai.response.finish_reasons"], ["refusal"])


class RetryTest(unittest.TestCase):
    def test_retryable_status(self):
        for status in (429, 500, 504, 529):
            self.assertTrue(retry.is_retryable(status), status)
        for status in (400, 401, 403, 404, 413):
            self.assertFalse(retry.is_retryable(status), status)

    def test_spend_cap_is_not_retryable(self):
        self.assertFalse(retry.is_retryable(429, "enforced_spend_limit_reached"))
        self.assertTrue(retry.is_retryable(429, "ramp_limit_exceeded"))

    def test_delay_grows_and_is_capped(self):
        self.assertEqual([retry.retry_delay(n) for n in (1, 2, 3, 4)], [1.0, 2.0, 4.0, 8.0])
        self.assertEqual(retry.retry_delay(10), 30.0)

    def test_retry_after_wins(self):
        self.assertEqual(retry.retry_delay(1, retry_after=12), 12.0)

    def test_jitter_is_added(self):
        self.assertEqual(retry.retry_delay(2, jitter=lambda: 0.25), 2.25)


class FallbackTest(unittest.TestCase):
    REQ = {"model": "claude-opus-5-5", "max_tokens": 100, "messages": [{"role": "user", "content": "x"}]}

    def test_no_refusal_one_call(self):
        client = FakeClient([text_response("ok")])
        response, model = retry.call_with_fallback(client, self.REQ, "claude-opus-4-8")
        self.assertEqual(model, "claude-opus-5-5")
        self.assertEqual(len(client.requests), 1)

    def test_cyber_refusal_retries_on_the_fallback_model(self):
        client = FakeClient([refusal_response("cyber"), text_response("ok")])
        response, model = retry.call_with_fallback(client, self.REQ, "claude-opus-4-8")
        self.assertEqual(model, "claude-opus-4-8")
        self.assertEqual(response.stop_reason, "end_turn")
        self.assertEqual(client.requests[1], {**self.REQ, "model": "claude-opus-4-8"})

    def test_other_categories_are_not_retried(self):
        client = FakeClient([refusal_response("reasoning_extraction")])
        response, model = retry.call_with_fallback(client, self.REQ, "claude-opus-4-8")
        self.assertEqual(response.stop_reason, "refusal")
        self.assertEqual(model, "claude-opus-5-5")
        self.assertEqual(len(client.requests), 1)

    def test_refusal_without_details_is_not_retried(self):
        refusal = refusal_response()
        refusal.stop_details = None
        client = FakeClient([refusal])
        retry.call_with_fallback(client, self.REQ, "claude-opus-4-8")
        self.assertEqual(len(client.requests), 1)


if __name__ == "__main__":
    unittest.main()
