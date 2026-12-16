from dataclasses import dataclass

from prompt import MODEL, RefusalError, TruncatedError


class CitationError(Exception):
    pass


@dataclass(frozen=True)
class Citation:
    source_index: int
    cited_text: str
    start: int
    end: int


@dataclass(frozen=True)
class Claim:
    text: str
    citations: tuple


def build_citation_request(question, sources, effort="medium", max_tokens=16000):
    # TODO(9): one document block per source (text/plain, title=id, citations enabled), then the question as a text block. No output format.
    raise NotImplementedError("TODO(9)")


def parse_citations(response):
    # TODO(9): one Claim for each text block. Keep only citations of type char_location.
    raise NotImplementedError("TODO(9)")


def verify_citation(sources, citation):
    # TODO(9): True if the index is valid and the source text at start:end equals cited_text.
    raise NotImplementedError("TODO(9)")


def cite_answer(client, question, sources, effort="medium"):
    # TODO(9): send the request, check the stop reason, parse the claims, raise CitationError if a citation fails verify_citation.
    raise NotImplementedError("TODO(9)")
