import json
import unittest

from harness import ServerProcess
from mcpserver.schema import validate


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.server = ServerProcess()
        self.addCleanup(self.server.close)

    def call(self, name, arguments):
        return self.server.request("tools/call", {"name": name, "arguments": arguments})

    def test_list_has_two_tools_with_schemas(self):
        tools = self.server.request("tools/list")["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["word_count", "convert_temperature"])
        for tool in tools:
            self.assertTrue(tool["description"])
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertIs(tool["inputSchema"]["additionalProperties"], False)

    def test_word_count_returns_text_and_structured_content(self):
        result = self.call("word_count", {"text": "one two\nthree"})["result"]
        self.assertIs(result["isError"], False)
        self.assertEqual(result["structuredContent"], {"words": 3, "characters": 13, "lines": 2})
        self.assertEqual(result["content"][0]["type"], "text")
        self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])

    def test_structured_content_matches_the_output_schema(self):
        tools = self.server.request("tools/list")["result"]["tools"]
        schema = next(t for t in tools if t["name"] == "word_count")["outputSchema"]
        result = self.call("word_count", {"text": "a b c"})["result"]
        self.assertEqual(validate(schema, result["structuredContent"]), [])

    def test_convert_temperature(self):
        result = self.call("convert_temperature", {"value": 100, "from_unit": "celsius", "to_unit": "fahrenheit"})["result"]
        self.assertEqual(result["structuredContent"], {"value": 212.0, "unit": "fahrenheit"})
        self.assertEqual(result["content"][0]["text"], "212.0 fahrenheit")

    def test_convert_to_kelvin(self):
        result = self.call("convert_temperature", {"value": 0, "from_unit": "celsius", "to_unit": "kelvin"})["result"]
        self.assertEqual(result["structuredContent"]["value"], 273.15)

    def test_unknown_tool_is_a_protocol_error(self):
        reply = self.call("format_disk", {})
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("format_disk", reply["error"]["message"])

    def test_invalid_arguments_are_a_tool_error_not_a_protocol_error(self):
        reply = self.call("word_count", {"text": 5})
        self.assertNotIn("error", reply)
        self.assertIs(reply["result"]["isError"], True)
        self.assertIn("$.text: expected string", reply["result"]["content"][0]["text"])

    def test_missing_and_extra_arguments_are_tool_errors(self):
        text = self.call("convert_temperature", {"value": 1, "extra": 2})["result"]["content"][0]["text"]
        self.assertIn("from_unit", text)
        self.assertIn("extra", text)

    def test_enum_violation_is_a_tool_error(self):
        reply = self.call("convert_temperature", {"value": 1, "from_unit": "rankine", "to_unit": "kelvin"})
        self.assertIs(reply["result"]["isError"], True)

    def test_business_rule_failure_is_a_tool_error_with_help(self):
        reply = self.call("convert_temperature", {"value": -300, "from_unit": "celsius", "to_unit": "kelvin"})
        self.assertIs(reply["result"]["isError"], True)
        self.assertIn("absolute zero", reply["result"]["content"][0]["text"])

    def test_missing_arguments_field_is_handled(self):
        reply = self.server.request("tools/call", {"name": "word_count"})
        self.assertIs(reply["result"]["isError"], True)

    def test_tool_error_results_still_carry_the_result_type(self):
        reply = self.call("word_count", {"text": 5})
        self.assertEqual(reply["result"]["resultType"], "complete")


if __name__ == "__main__":
    unittest.main()
