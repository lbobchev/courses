import unittest

from citations import (
    Citation,
    CitationError,
    build_citation_request,
    cite_answer,
    parse_citations,
    verify_citation,
)
from prompt import RefusalError, Source, TruncatedError
from tests.fake_client import (
    FakeBadRequest,
    FakeClient,
    char_citation,
    message,
    text_block,
    text_response,
    thinking_block,
)

SOURCES = [Source("d01", "Returns take 30 days. Refunds go to the card."), Source("d04", "Express delivery takes one day.")]


def reply(*blocks, stop_reason="end_turn"):
    return message(list(blocks), stop_reason=stop_reason)


class RequestTests(unittest.TestCase):
    def test_documents_have_citations_enabled_and_the_question_is_last(self):
        request = build_citation_request("How long is a return?", SOURCES)
        content = request["messages"][0]["content"]
        self.assertEqual([b["type"] for b in content], ["document", "document", "text"])
        self.assertEqual(content[0]["source"], {"type": "text", "media_type": "text/plain", "data": SOURCES[0].text})
        self.assertEqual(content[0]["title"], "d01")
        self.assertEqual(content[0]["citations"], {"enabled": True})
        self.assertEqual(content[2]["text"], "How long is a return?")

    def test_request_has_no_output_format(self):
        request = build_citation_request("q", SOURCES)
        self.assertEqual(request["output_config"], {"effort": "medium"})
        self.assertEqual(request["model"], "claude-opus-5-5")

    def test_the_api_rejects_citations_together_with_a_format(self):
        request = build_citation_request("q", SOURCES)
        request["output_config"]["format"] = {"type": "json_schema", "schema": {"type": "object"}}
        with self.assertRaises(FakeBadRequest):
            FakeClient([text_response("x")]).messages.create(**request)


class ParseTests(unittest.TestCase):
    def test_claims_keep_the_text_and_the_citations(self):
        cited = text_block("Returns take 30 days", [char_citation(0, "Returns take 30 days.", 0, 21, "d01")])
        response = reply(thinking_block(), text_block("According to the sources, "), cited, text_block("."))
        claims = parse_citations(response)
        self.assertEqual([c.text for c in claims], ["According to the sources, ", "Returns take 30 days", "."])
        self.assertEqual(claims[0].citations, ())
        self.assertEqual(claims[1].citations, (Citation(0, "Returns take 30 days.", 0, 21),))

    def test_other_citation_types_are_skipped(self):
        other = text_block("x", [type("C", (), {"type": "page_location"})()])
        self.assertEqual(parse_citations(reply(other))[0].citations, ())


class VerifyTests(unittest.TestCase):
    def test_matching_text(self):
        self.assertTrue(verify_citation(SOURCES, Citation(0, "Returns take 30 days.", 0, 21)))
        self.assertTrue(verify_citation(SOURCES, Citation(1, "one day", 23, 30)))

    def test_wrong_text_or_offsets(self):
        self.assertFalse(verify_citation(SOURCES, Citation(0, "Returns take 60 days.", 0, 21)))
        self.assertFalse(verify_citation(SOURCES, Citation(0, "Returns take 30 days.", 1, 22)))

    def test_index_out_of_range(self):
        self.assertFalse(verify_citation(SOURCES, Citation(2, "x", 0, 1)))
        self.assertFalse(verify_citation(SOURCES, Citation(-1, "x", 0, 1)))


class CiteAnswerTests(unittest.TestCase):
    def test_returns_verified_claims(self):
        good = text_block("30 days", [char_citation(0, "Returns take 30 days.", 0, 21)])
        claims = cite_answer(FakeClient([reply(good)]), "How long?", SOURCES)
        self.assertEqual(len(claims), 1)

    def test_a_broken_citation_raises(self):
        bad = text_block("30 days", [char_citation(0, "Returns take 60 days.", 0, 21)])
        with self.assertRaises(CitationError):
            cite_answer(FakeClient([reply(bad)]), "How long?", SOURCES)

    def test_refusal_and_truncation(self):
        with self.assertRaises(RefusalError):
            cite_answer(FakeClient([text_response("", stop_reason="refusal")]), "q", SOURCES)
        with self.assertRaises(TruncatedError):
            cite_answer(FakeClient([text_response("x", stop_reason="max_tokens")]), "q", SOURCES)


if __name__ == "__main__":
    unittest.main()
