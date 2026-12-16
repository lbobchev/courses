import io
import json
import unittest

from obskit import JsonLogger, TraceContext, current_context


def make_logger():
    stream = io.StringIO()
    return JsonLogger(stream, "orders", clock=lambda: 1_700_000_000_000_000_000), stream


class LogTests(unittest.TestCase):
    def test_record_without_a_trace_has_no_trace_fields(self):
        logger, stream = make_logger()
        logger.info("started", port=8080)
        record = json.loads(stream.getvalue())
        self.assertEqual(record["body"], "started")
        self.assertEqual(record["severity_text"], "INFO")
        self.assertEqual(record["severity_number"], 9)
        self.assertEqual(record["service.name"], "orders")
        self.assertEqual(record["time_unix_nano"], 1_700_000_000_000_000_000)
        self.assertEqual(record["attributes"], {"port": 8080})
        self.assertNotIn("trace_id", record)
        self.assertNotIn("span_id", record)

    def test_record_inside_a_span_carries_the_ids(self):
        logger, stream = make_logger()
        token = current_context.set(TraceContext("a" * 32, "b" * 16, True))
        try:
            logger.error("failed")
        finally:
            current_context.reset(token)
        record = json.loads(stream.getvalue())
        self.assertEqual(record["trace_id"], "a" * 32)
        self.assertEqual(record["span_id"], "b" * 16)
        self.assertEqual(record["trace_flags"], "01")
        self.assertEqual(record["severity_number"], 17)

    def test_unsampled_trace_flag(self):
        logger, stream = make_logger()
        token = current_context.set(TraceContext("a" * 32, "b" * 16, False))
        try:
            logger.info("x")
        finally:
            current_context.reset(token)
        self.assertEqual(json.loads(stream.getvalue())["trace_flags"], "00")

    def test_one_line_for_each_record(self):
        logger, stream = make_logger()
        logger.info("first\nline")
        logger.info("second")
        self.assertEqual(len(stream.getvalue().splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
