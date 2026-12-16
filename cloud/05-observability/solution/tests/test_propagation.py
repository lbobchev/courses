import unittest

from obskit import TraceContext, extract, inject

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"


class PropagationTests(unittest.TestCase):
    def test_inject_sets_traceparent(self):
        headers = inject({}, TraceContext(TRACE, "00f067aa0ba902b7", True))
        self.assertEqual(headers["traceparent"], f"00-{TRACE}-00f067aa0ba902b7-01")
        self.assertNotIn("tracestate", headers)

    def test_inject_sets_tracestate_when_present(self):
        headers = inject({}, TraceContext(TRACE, "00f067aa0ba902b7", True, "a=1"))
        self.assertEqual(headers["tracestate"], "a=1")

    def test_extract_is_case_insensitive(self):
        headers = {"TraceParent": f"00-{TRACE}-00f067aa0ba902b7-01", "TRACESTATE": "a=1, b=2"}
        context = extract(headers)
        self.assertEqual(context.trace_id, TRACE)
        self.assertEqual(context.tracestate, "a=1,b=2")

    def test_extract_without_header_gives_none(self):
        self.assertIsNone(extract({"Accept": "*/*"}))

    def test_invalid_traceparent_gives_none_and_ignores_tracestate(self):
        self.assertIsNone(extract({"traceparent": "bad", "tracestate": "a=1"}))

    def test_invalid_tracestate_is_dropped_but_the_trace_stays(self):
        context = extract({"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01", "tracestate": "BAD"})
        self.assertEqual(context.trace_id, TRACE)
        self.assertEqual(context.tracestate, "")

    def test_inject_then_extract_round_trip(self):
        original = TraceContext(TRACE, "00f067aa0ba902b7", False, "a=1")
        self.assertEqual(extract(inject({}, original)), original)


if __name__ == "__main__":
    unittest.main()
