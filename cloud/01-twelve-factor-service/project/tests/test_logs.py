import io
import json
import unittest

from app.logs import configure_logging


class JsonLogTest(unittest.TestCase):
    def setUp(self):
        self.stream = io.StringIO()
        self.logger = configure_logging("INFO", self.stream, name="app.test")

    def lines(self):
        return [json.loads(line) for line in self.stream.getvalue().splitlines()]

    def test_one_json_object_per_line(self):
        self.logger.info("hello")
        self.logger.warning("careful")
        records = self.lines()
        self.assertEqual([r["message"] for r in records], ["hello", "careful"])
        self.assertEqual([r["level"] for r in records], ["INFO", "WARNING"])

    def test_required_fields(self):
        self.logger.info("hello")
        record = self.lines()[0]
        self.assertEqual(record["logger"], "app.test")
        self.assertRegex(record["time"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")

    def test_extra_fields_are_merged(self):
        self.logger.info("request", extra={"status": 200, "path": "/x"})
        record = self.lines()[0]
        self.assertEqual(record["status"], 200)
        self.assertEqual(record["path"], "/x")

    def test_message_arguments_are_formatted(self):
        self.logger.info("user %s logged in", "ana")
        self.assertEqual(self.lines()[0]["message"], "user ana logged in")

    def test_exception_is_one_field_on_one_line(self):
        try:
            raise ValueError("boom")
        except ValueError:
            self.logger.exception("failed")
        self.assertEqual(len(self.stream.getvalue().splitlines()), 1)
        self.assertIn("ValueError: boom", self.lines()[0]["exception"])

    def test_level_filter(self):
        self.logger.debug("hidden")
        self.assertEqual(self.stream.getvalue(), "")

    def test_non_serializable_value_does_not_raise(self):
        self.logger.info("obj", extra={"thing": object()})
        self.assertIn("thing", self.lines()[0])


if __name__ == "__main__":
    unittest.main()
