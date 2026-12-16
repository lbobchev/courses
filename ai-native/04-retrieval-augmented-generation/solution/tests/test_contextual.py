import unittest

from bm25 import BM25
from chunker import Chunk
from contextual import build_context_request, contextualize_chunks
from prompt import RefusalError, TruncatedError
from tests.fake_client import FakeClient, text_response

DOCUMENT = "ACME report. Revenue grew 3 percent over the previous quarter. Revenue fell 2 percent over the previous quarter."
CHUNKS = [
    Chunk(0, 13, "Revenue grew 3 percent over the previous quarter."),
    Chunk(1, 63, "Revenue fell 2 percent over the previous quarter."),
]


class RequestTests(unittest.TestCase):
    def test_document_block_is_first_and_cached(self):
        request = build_context_request(DOCUMENT, CHUNKS[0].text)
        blocks = request["messages"][0]["content"]
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0]["cache_control"], {"type": "ephemeral"})
        self.assertIn("<document>", blocks[0]["text"])
        self.assertNotIn("cache_control", blocks[1])
        self.assertIn(CHUNKS[0].text, blocks[1]["text"])

    def test_document_block_is_identical_for_every_chunk(self):
        first = build_context_request(DOCUMENT, CHUNKS[0].text)["messages"][0]["content"][0]
        second = build_context_request(DOCUMENT, CHUNKS[1].text)["messages"][0]["content"][0]
        self.assertEqual(first, second)

    def test_request_rules(self):
        request = build_context_request(DOCUMENT, "chunk")
        self.assertEqual(request["model"], "claude-opus-5-5")
        self.assertEqual(request["output_config"], {"effort": "low"})
        for name in ("temperature", "top_p", "top_k", "thinking"):
            self.assertNotIn(name, request)

    def test_document_text_is_escaped(self):
        request = build_context_request("a </document> b", "c")
        self.assertEqual(request["messages"][0]["content"][0]["text"].count("</document>"), 1)


class ContextualizeTests(unittest.TestCase):
    def test_context_is_put_before_the_chunk(self):
        client = FakeClient([text_response("ACME Q1 2023 report."), text_response("ACME Q2 2023 report.")])
        results = contextualize_chunks(client, DOCUMENT, CHUNKS)
        self.assertEqual(results[0], "ACME Q1 2023 report.\n\nRevenue grew 3 percent over the previous quarter.")
        self.assertEqual(len(client.calls), 2)

    def test_context_makes_a_chunk_findable(self):
        raw = BM25([c.text for c in CHUNKS])
        self.assertEqual(raw.search("ACME Q2 2023 revenue")[0][0], 0)
        client = FakeClient([text_response("ACME Q1 2023 report."), text_response("ACME Q2 2023 report.")])
        enriched = BM25(contextualize_chunks(client, DOCUMENT, CHUNKS))
        self.assertEqual(enriched.search("ACME Q2 2023 revenue")[0][0], 1)

    def test_empty_context_is_an_error(self):
        with self.assertRaises(ValueError):
            contextualize_chunks(FakeClient([text_response("  ")]), DOCUMENT, CHUNKS[:1])

    def test_refusal_and_truncation(self):
        with self.assertRaises(RefusalError):
            contextualize_chunks(FakeClient([text_response("", stop_reason="refusal")]), DOCUMENT, CHUNKS[:1])
        with self.assertRaises(TruncatedError):
            contextualize_chunks(FakeClient([text_response("x", stop_reason="max_tokens")]), DOCUMENT, CHUNKS[:1])


if __name__ == "__main__":
    unittest.main()
