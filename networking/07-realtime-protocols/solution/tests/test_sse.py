import unittest

from sse import SseParser, format_event


class FormatTests(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(format_event("hello"), b"data: hello\n\n")

    def test_all_fields(self):
        raw = format_event("x", event="tick", id="7", retry=3000)
        self.assertEqual(raw, b"event: tick\nid: 7\nretry: 3000\ndata: x\n\n")

    def test_multiline_data(self):
        self.assertEqual(format_event("a\nb\r\nc\rd"), b"data: a\ndata: b\ndata: c\ndata: d\n\n")

    def test_empty_data(self):
        self.assertEqual(format_event(""), b"data: \n\n")

    def test_line_break_in_event_or_id(self):
        self.assertRaises(ValueError, format_event, "x", event="a\nb")
        self.assertRaises(ValueError, format_event, "x", id="a\rb")

    def test_utf8(self):
        self.assertEqual(format_event("é"), "data: é\n\n".encode())


class ParserTests(unittest.TestCase):
    def test_one_event(self):
        events = SseParser().feed(b"data: hello\n\n")
        self.assertEqual(events, [{"event": "message", "data": "hello", "id": ""}])

    def test_multiline_data(self):
        self.assertEqual(SseParser().feed(b"data: a\ndata: b\n\n")[0]["data"], "a\nb")

    def test_event_type_and_id(self):
        events = SseParser().feed(b"event: tick\nid: 5\ndata: x\n\n")
        self.assertEqual(events, [{"event": "tick", "data": "x", "id": "5"}])

    def test_id_persists_until_changed(self):
        events = SseParser().feed(b"id: 1\ndata: a\n\ndata: b\n\nid: 2\ndata: c\n\n")
        self.assertEqual([e["id"] for e in events], ["1", "1", "2"])

    def test_event_type_does_not_persist(self):
        events = SseParser().feed(b"event: x\ndata: a\n\ndata: b\n\n")
        self.assertEqual([e["event"] for e in events], ["x", "message"])

    def test_comment_ignored(self):
        self.assertEqual(SseParser().feed(b": keep-alive\n\n"), [])
        self.assertEqual(len(SseParser().feed(b": c\ndata: a\n\n")), 1)

    def test_only_one_leading_space_is_removed(self):
        self.assertEqual(SseParser().feed(b"data:  two\n\n")[0]["data"], " two")
        self.assertEqual(SseParser().feed(b"data:none\n\n")[0]["data"], "none")

    def test_field_without_colon_has_empty_value(self):
        self.assertEqual(SseParser().feed(b"data\n\n")[0]["data"], "")

    def test_empty_data_field_still_dispatches(self):
        self.assertEqual(SseParser().feed(b"data:\n\n")[0]["data"], "")

    def test_no_data_means_no_event(self):
        self.assertEqual(SseParser().feed(b"event: x\n\n"), [])
        self.assertEqual(SseParser().feed(b"id: 4\n\n"), [])

    def test_line_endings(self):
        for newline in (b"\n", b"\r\n", b"\r"):
            raw = b"data: a" + newline + b"data: b" + newline + newline + b"x"
            events = SseParser().feed(raw)
            self.assertEqual([e["data"] for e in events], ["a\nb"], newline)

    def test_chunk_boundaries(self):
        raw = "event: t\r\ndata: héllo\r\n\r\ndata: 2\n\n".encode()
        for size in (1, 2, 3, 5, 7):
            parser = SseParser()
            events = []
            for i in range(0, len(raw), size):
                events += parser.feed(raw[i:i + size])
            self.assertEqual([e["data"] for e in events], ["héllo", "2"], size)

    def test_crlf_split_between_chunks(self):
        parser = SseParser()
        events = parser.feed(b"data: a\r") + parser.feed(b"\n\r") + parser.feed(b"\nx")
        self.assertEqual([e["data"] for e in events], ["a"])

    def test_bom_is_removed_once(self):
        events = SseParser().feed(b"\xef\xbb\xbfdata: a\n\n")
        self.assertEqual(events[0]["data"], "a")

    def test_incomplete_event_is_not_dispatched(self):
        self.assertEqual(SseParser().feed(b"data: partial\n"), [])

    def test_retry(self):
        parser = SseParser()
        parser.feed(b"retry: 2500\n")
        self.assertEqual(parser.retry, 2500)
        parser.feed(b"retry: 25x\n")
        self.assertEqual(parser.retry, 2500)

    def test_id_with_nul_is_ignored(self):
        parser = SseParser()
        parser.feed(b"id: a\x00b\ndata: x\n\n")
        self.assertEqual(parser.last_event_id, "")

    def test_unknown_field_is_ignored(self):
        self.assertEqual(SseParser().feed(b"foo: bar\ndata: a\n\n")[0]["data"], "a")

    def test_round_trip(self):
        raw = format_event("line1\nline2", event="e", id="9") + format_event("two")
        events = SseParser().feed(raw)
        self.assertEqual(events[0], {"event": "e", "data": "line1\nline2", "id": "9"})
        self.assertEqual(events[1]["data"], "two")


if __name__ == "__main__":
    unittest.main()
