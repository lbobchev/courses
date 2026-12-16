import json
import unittest

from extract import (
    ExtractionError,
    RefusalError,
    TruncatedError,
    build_extraction_request,
    extract,
)
from tests.fake_client import FakeClient, message, text_block, text_response, thinking_block

SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "quantity": {"type": "integer", "minimum": 1},
    },
    "required": ["name", "quantity"],
    "additionalProperties": False,
}
GOOD = json.dumps({"name": "bolt", "quantity": 4})


class RequestTests(unittest.TestCase):
    def test_request_shape(self):
        request = build_extraction_request("4 bolts", SCHEMA)
        self.assertEqual(request["model"], "claude-opus-5-5")
        self.assertEqual(request["output_config"]["effort"], "medium")
        self.assertEqual(request["output_config"]["format"]["type"], "json_schema")
        for forbidden in ("temperature", "top_p", "top_k", "thinking", "tool_choice", "tools"):
            self.assertNotIn(forbidden, request)

    def test_request_schema_has_no_unsupported_keywords(self):
        schema = build_extraction_request("x", SCHEMA)["output_config"]["format"]["schema"]
        self.assertNotIn("'minimum'", repr(schema))
        self.assertIs(schema["additionalProperties"], False)

    def test_text_is_wrapped_in_tags(self):
        content = build_extraction_request("4 bolts", SCHEMA)["messages"][0]["content"]
        self.assertIn("<text>\n4 bolts\n</text>", content)

    def test_effort_is_passed_through(self):
        self.assertEqual(build_extraction_request("x", SCHEMA, effort="low")["output_config"]["effort"], "low")


class ExtractTests(unittest.TestCase):
    def test_returns_parsed_data(self):
        client = FakeClient([text_response(GOOD)])
        self.assertEqual(extract(client, "4 bolts", SCHEMA), {"name": "bolt", "quantity": 4})
        self.assertEqual(len(client.calls), 1)

    def test_skips_thinking_blocks(self):
        reply = message([thinking_block(), text_block(GOOD)])
        self.assertEqual(extract(FakeClient([reply]), "x", SCHEMA)["quantity"], 4)

    def test_refusal_raises(self):
        with self.assertRaises(RefusalError):
            extract(FakeClient([text_response("", stop_reason="refusal")]), "x", SCHEMA)

    def test_max_tokens_raises(self):
        with self.assertRaises(TruncatedError):
            extract(FakeClient([text_response('{"name": "bo', stop_reason="max_tokens")]), "x", SCHEMA)

    def test_client_side_constraint_triggers_a_retry_with_the_errors(self):
        bad = json.dumps({"name": "bolt", "quantity": 0})
        client = FakeClient([text_response(bad), text_response(GOOD)])
        self.assertEqual(extract(client, "x", SCHEMA)["quantity"], 4)
        retry = client.calls[1]["messages"]
        self.assertEqual([m["role"] for m in retry], ["user", "assistant", "user"])
        self.assertEqual(retry[1]["content"], bad)
        self.assertIn("$.quantity", retry[2]["content"])

    def test_invalid_json_triggers_a_retry(self):
        client = FakeClient([text_response("not json"), text_response(GOOD)])
        self.assertEqual(extract(client, "x", SCHEMA)["name"], "bolt")

    def test_gives_up_after_the_retries(self):
        bad = json.dumps({"name": "bolt", "quantity": 0})
        client = FakeClient([text_response(bad), text_response(bad)])
        with self.assertRaises(ExtractionError) as caught:
            extract(client, "x", SCHEMA, retries=1)
        self.assertEqual(len(client.calls), 2)
        self.assertTrue(caught.exception.errors[0].startswith("$.quantity"))

    def test_no_retry_when_retries_is_zero(self):
        client = FakeClient([text_response("not json")])
        with self.assertRaises(ExtractionError):
            extract(client, "x", SCHEMA, retries=0)
        self.assertEqual(len(client.calls), 1)


if __name__ == "__main__":
    unittest.main()
