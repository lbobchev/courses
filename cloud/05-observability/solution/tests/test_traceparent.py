import random
import unittest

from obskit import (
    IdGenerator,
    TraceContext,
    child_context,
    format_traceparent,
    format_tracestate,
    new_root,
    parse_traceparent,
    parse_tracestate,
    tracestate_set,
)

class ScriptedRng:
    def __init__(self, values):
        self._values = iter(values)

    def getrandbits(self, bits):
        return next(self._values)


EXAMPLE = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"


class ParseTests(unittest.TestCase):
    def test_parses_the_specification_example(self):
        context = parse_traceparent(EXAMPLE)
        self.assertEqual(context.trace_id, "4bf92f3577b34da6a3ce929d0e0e4736")
        self.assertEqual(context.span_id, "00f067aa0ba902b7")
        self.assertTrue(context.sampled)

    def test_sampled_flag_uses_the_lowest_bit(self):
        base = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-"
        self.assertTrue(parse_traceparent(base + "03").sampled)
        self.assertFalse(parse_traceparent(base + "02").sampled)
        self.assertFalse(parse_traceparent(base + "00").sampled)

    def test_rejects_bad_input(self):
        bad = [
            None,
            "",
            "garbage",
            EXAMPLE.upper(),
            "ff-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
            "00-00000000000000000000000000000000-00f067aa0ba902b7-01",
            "00-4bf92f3577b34da6a3ce929d0e0e4736-0000000000000000-01",
            "00-4bf92f3577b34da6a3ce929d0e0e473-00f067aa0ba902b7-01",
            "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b-01",
            "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-1",
            "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01-extra",
            "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902g7-01",
        ]
        for header in bad:
            with self.subTest(header=header):
                self.assertIsNone(parse_traceparent(header))

    def test_higher_version_may_carry_more_fields(self):
        header = "01-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01-future-field"
        context = parse_traceparent(header)
        self.assertEqual(context.trace_id, "4bf92f3577b34da6a3ce929d0e0e4736")
        self.assertTrue(context.sampled)

    def test_higher_version_still_needs_valid_core_fields(self):
        self.assertIsNone(parse_traceparent("01-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01extra"))


class FormatTests(unittest.TestCase):
    def test_format_round_trip(self):
        self.assertEqual(format_traceparent(parse_traceparent(EXAMPLE)), EXAMPLE)

    def test_format_writes_the_sampled_bit(self):
        context = TraceContext("a" * 32, "b" * 16, sampled=False)
        self.assertTrue(format_traceparent(context).endswith("-00"))

    def test_ids_have_the_right_shape_and_are_not_zero(self):
        ids = IdGenerator(random.Random(7))
        for _ in range(100):
            self.assertRegex(ids.trace_id(), r"^[0-9a-f]{32}$")
            self.assertRegex(ids.span_id(), r"^[0-9a-f]{16}$")
        self.assertEqual(IdGenerator(ScriptedRng([0, 0, 5])).span_id(), "0000000000000005")

    def test_child_keeps_the_trace_and_changes_the_span(self):
        ids = IdGenerator(random.Random(1))
        parent = TraceContext("a" * 32, "b" * 16, True, "vendor=1")
        child = child_context(parent, ids)
        self.assertEqual(child.trace_id, parent.trace_id)
        self.assertNotEqual(child.span_id, parent.span_id)
        self.assertEqual((child.sampled, child.tracestate), (True, "vendor=1"))

    def test_new_root_is_sampled_by_default(self):
        root = new_root(IdGenerator(random.Random(1)))
        self.assertTrue(root.sampled)
        self.assertTrue(parse_traceparent(format_traceparent(root)))


class TracestateTests(unittest.TestCase):
    def test_parse_keeps_order(self):
        self.assertEqual(parse_tracestate("a=1, b=2 ,c@v=3"), [("a", "1"), ("b", "2"), ("c@v", "3")])

    def test_empty_members_are_skipped(self):
        self.assertEqual(parse_tracestate("a=1,,b=2"), [("a", "1"), ("b", "2")])

    def test_invalid_header_is_discarded(self):
        for value in ("A=1", "a", "a=", "a=1,a=2", "a=b=c", "1a=x"):
            with self.subTest(value=value):
                self.assertEqual(parse_tracestate(value), [])

    def test_more_than_32_members_are_discarded(self):
        many = ",".join(f"k{i}=v" for i in range(33))
        self.assertEqual(parse_tracestate(many), [])
        self.assertEqual(len(parse_tracestate(",".join(f"k{i}=v" for i in range(32)))), 32)

    def test_set_moves_the_entry_to_the_front(self):
        members = [("a", "1"), ("b", "2")]
        self.assertEqual(tracestate_set(members, "b", "9"), [("b", "9"), ("a", "1")])
        self.assertEqual(members, [("a", "1"), ("b", "2")])

    def test_set_keeps_at_most_32_members(self):
        members = [(f"k{i}", "v") for i in range(32)]
        updated = tracestate_set(members, "new", "v")
        self.assertEqual(len(updated), 32)
        self.assertEqual(updated[0], ("new", "v"))
        self.assertNotIn(("k31", "v"), updated)

    def test_format(self):
        self.assertEqual(format_tracestate([("a", "1"), ("b", "2")]), "a=1,b=2")


if __name__ == "__main__":
    unittest.main()
