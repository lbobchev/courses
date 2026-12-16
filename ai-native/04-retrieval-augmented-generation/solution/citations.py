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
    documents = [
        {
            "type": "document",
            "source": {"type": "text", "media_type": "text/plain", "data": source.text},
            "title": source.id,
            "citations": {"enabled": True},
        }
        for source in sources
    ]
    return {
        "model": MODEL,
        "max_tokens": max_tokens,
        "output_config": {"effort": effort},
        "messages": [{"role": "user", "content": documents + [{"type": "text", "text": question}]}],
    }


def parse_citations(response):
    claims = []
    for block in response.content:
        if block.type != "text":
            continue
        found = tuple(
            Citation(c.document_index, c.cited_text, c.start_char_index, c.end_char_index)
            for c in (getattr(block, "citations", None) or [])
            if c.type == "char_location"
        )
        claims.append(Claim(block.text, found))
    return claims


def verify_citation(sources, citation):
    if not 0 <= citation.source_index < len(sources):
        return False
    return sources[citation.source_index].text[citation.start : citation.end] == citation.cited_text


def cite_answer(client, question, sources, effort="medium"):
    response = client.messages.create(**build_citation_request(question, sources, effort))
    if response.stop_reason == "refusal":
        raise RefusalError("the model refused the request")
    if response.stop_reason == "max_tokens":
        raise TruncatedError("the output reached max_tokens")
    claims = parse_citations(response)
    broken = [c for claim in claims for c in claim.citations if not verify_citation(sources, c)]
    if broken:
        raise CitationError(f"{len(broken)} citation(s) do not point to the cited text")
    return claims
