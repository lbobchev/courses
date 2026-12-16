import re
from dataclasses import dataclass

_SENTENCE = re.compile(r"\S.*?(?:[.!?](?=\s|$)|$)", re.S)


@dataclass(frozen=True)
class Chunk:
    index: int
    start: int
    text: str


def _word_count(text):
    return len(text.split())


def _make(text, spans, index):
    start, end = spans[0][0], spans[-1][1]
    return Chunk(index, start, text[start:end])


def chunk_text(text, max_words=60, overlap_words=0):
    # TODO(1): split into sentences (_SENTENCE), pack them into chunks of at most max_words words, repeat trailing sentences up to overlap_words, raise ValueError for bad limits. A sentence longer than max_words is its own chunk.
    raise NotImplementedError("TODO(1)")
