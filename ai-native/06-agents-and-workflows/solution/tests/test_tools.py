import unittest

from agentkit.tools import Tool, ToolRegistry

SCHEMA = {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False}


def make_registry(approve=None, calls=None):
    calls = calls if calls is not None else []

    def read(arguments):
        calls.append(("read", arguments))
        return "contents"

    def delete(arguments):
        calls.append(("delete", arguments))
        return "deleted"

    def broken(arguments):
        raise KeyError("missing")

    tools = [
        Tool("read_file", "Read a file.", SCHEMA, read),
        Tool("delete_file", "Delete a file.", SCHEMA, delete, dangerous=True),
        Tool("broken", "Always fails.", SCHEMA, broken),
    ]
    return ToolRegistry(tools, approve), calls


class ToolRegistryTests(unittest.TestCase):
    def test_safe_tool_runs_without_approval(self):
        asked = []
        registry, calls = make_registry(approve=lambda name, args: asked.append(name) or True)
        outcome = registry.execute("read_file", {"path": "a"})
        self.assertEqual((outcome.content, outcome.is_error), ("contents", False))
        self.assertEqual(asked, [])

    def test_dangerous_tool_asks_with_name_and_arguments(self):
        asked = []
        registry, calls = make_registry(approve=lambda name, args: asked.append((name, args)) or True)
        outcome = registry.execute("delete_file", {"path": "a"})
        self.assertEqual(asked, [("delete_file", {"path": "a"})])
        self.assertEqual((outcome.content, outcome.is_error), ("deleted", False))

    def test_declined_call_is_an_error_and_never_runs(self):
        registry, calls = make_registry(approve=lambda name, args: False)
        outcome = registry.execute("delete_file", {"path": "a"})
        self.assertTrue(outcome.is_error)
        self.assertIn("declined", outcome.content)
        self.assertEqual(calls, [])

    def test_no_approver_means_declined(self):
        registry, calls = make_registry(approve=None)
        outcome = registry.execute("delete_file", {"path": "a"})
        self.assertTrue(outcome.is_error)
        self.assertEqual(calls, [])

    def test_unknown_tool_is_an_error_result(self):
        registry, _ = make_registry()
        outcome = registry.execute("format_disk", {})
        self.assertTrue(outcome.is_error)
        self.assertIn("format_disk", outcome.content)

    def test_handler_exception_becomes_error_result(self):
        registry, _ = make_registry()
        outcome = registry.execute("broken", {"path": "a"})
        self.assertTrue(outcome.is_error)
        self.assertIn("KeyError", outcome.content)

    def test_schema_without_additional_properties_false_is_rejected(self):
        with self.assertRaises(ValueError):
            Tool("bad", "Bad.", {"type": "object", "properties": {}}, lambda a: "")

    def test_definition_is_strict(self):
        definition = Tool("read_file", "Read a file.", SCHEMA, lambda a: "").definition()
        self.assertEqual(set(definition), {"name", "description", "input_schema", "strict"})
        self.assertIs(definition["strict"], True)


if __name__ == "__main__":
    unittest.main()
