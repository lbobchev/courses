import os
import shutil
import tempfile
import unittest
from datetime import datetime, timezone

from tools import ToolRegistry, build_default_registry, calculate, current_time, lookup_file, ToolError

NOW = datetime(2026, 12, 16, 10, 30, 0, tzinfo=timezone.utc)


class CalculatorTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(calculate("17 * 23"), "391")
        self.assertEqual(calculate("(1 + 2) * 3 - 4"), "5")
        self.assertEqual(calculate("7 / 2"), "3.5")
        self.assertEqual(calculate("2 ** 10"), "1024")
        self.assertEqual(calculate("-3 + +5"), "2")

    def test_whole_floats_print_as_integers(self):
        self.assertEqual(calculate("10 / 2"), "5")

    def test_division_by_zero(self):
        with self.assertRaises(ToolError):
            calculate("1 / 0")

    def test_names_and_calls_are_rejected(self):
        for text in ("__import__('os')", "abs(-1)", "x + 1", "'a' * 3"):
            with self.assertRaises(ToolError, msg=text):
                calculate(text)

    def test_syntax_error(self):
        with self.assertRaises(ToolError):
            calculate("2 +")

    def test_huge_exponent_is_rejected(self):
        with self.assertRaises(ToolError):
            calculate("9 ** 9999999")


class FileLookupTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        with open(os.path.join(self.root, "notes.txt"), "w", encoding="utf-8") as handle:
            handle.write("Release is on Friday.")
        with open(os.path.join(self.root, "long.txt"), "w", encoding="utf-8") as handle:
            handle.write("x" * 5000)
        outside = os.path.join(os.path.dirname(self.root), "secret-outside.txt")
        with open(outside, "w", encoding="utf-8") as handle:
            handle.write("outside")
        self.addCleanup(os.remove, outside)

    def test_reads_a_file(self):
        self.assertEqual(lookup_file(self.root, "notes.txt"), "Release is on Friday.")

    def test_missing_file_lists_the_available_files(self):
        with self.assertRaises(ToolError) as caught:
            lookup_file(self.root, "nope.txt")
        self.assertIn("long.txt, notes.txt", str(caught.exception))

    def test_path_traversal_is_blocked(self):
        with self.assertRaises(ToolError) as caught:
            lookup_file(self.root, "../secret-outside.txt")
        self.assertIn("inside the document folder", str(caught.exception))

    def test_absolute_path_is_blocked(self):
        with self.assertRaises(ToolError):
            lookup_file(self.root, "/etc/hostname")

    def test_long_file_is_truncated_with_a_notice(self):
        text = lookup_file(self.root, "long.txt")
        self.assertLess(len(text), 2100)
        self.assertIn("[truncated: showing 2000 of 5000 characters]", text)


class ClockTests(unittest.TestCase):
    def test_utc_offset(self):
        self.assertEqual(current_time(NOW, 0), "2026-12-16T10:30:00+00:00")
        self.assertEqual(current_time(NOW, 2), "2026-12-16T12:30:00+02:00")
        self.assertEqual(current_time(NOW, -5), "2026-12-16T05:30:00-05:00")

    def test_offset_out_of_range(self):
        with self.assertRaises(ToolError):
            current_time(NOW, 15)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.registry = build_default_registry(self.root, NOW)

    def test_definitions_are_strict_and_closed(self):
        definitions = self.registry.definitions()
        self.assertEqual([d["name"] for d in definitions], ["calculator", "read_document", "get_time"])
        for definition in definitions:
            self.assertIs(definition["strict"], True)
            self.assertIs(definition["input_schema"]["additionalProperties"], False)
            self.assertTrue(definition["description"])
            self.assertNotIn("minimum", repr(definition["input_schema"]))

    def test_execute_success(self):
        result = self.registry.execute("calculator", {"expression": "6 * 7"})
        self.assertEqual((result.content, result.is_error), ("42", False))

    def test_execute_clock_uses_the_injected_time(self):
        result = self.registry.execute("get_time", {"offset_hours": 1})
        self.assertEqual(result.content, "2026-12-16T11:30:00+01:00")

    def test_tool_error_becomes_an_error_result(self):
        result = self.registry.execute("calculator", {"expression": "1 / 0"})
        self.assertTrue(result.is_error)
        self.assertEqual(result.content, "Error: division by zero")

    def test_unknown_tool_lists_the_known_tools(self):
        result = self.registry.execute("weather", {})
        self.assertTrue(result.is_error)
        self.assertIn("calculator, read_document, get_time", result.content)

    def test_invalid_input_is_reported_before_the_tool_runs(self):
        result = self.registry.execute("calculator", {"expr": "1"})
        self.assertTrue(result.is_error)
        self.assertIn("$.expression: required property is missing", result.content)
        self.assertIn("$.expr: unexpected property", result.content)

    def test_wrong_input_type(self):
        result = self.registry.execute("get_time", {"offset_hours": "2"})
        self.assertTrue(result.is_error)
        self.assertIn("expected integer", result.content)

    def test_registry_is_a_class_with_execute(self):
        self.assertIsInstance(self.registry, ToolRegistry)


if __name__ == "__main__":
    unittest.main()
