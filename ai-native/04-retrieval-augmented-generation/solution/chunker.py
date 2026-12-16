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
    if max_words < 1 or overlap_words < 0 or overlap_words >= max_words:
        raise ValueError("max_words must be at least 1 and overlap_words must be smaller than max_words")
    spans = [match.span() for match in _SENTENCE.finditer(text)]
    chunks = []
    current = []
    count = 0
    for span in spans:
        words = _word_count(text[span[0] : span[1]])
        if current and count + words > max_words:
            chunks.append(_make(text, current, len(chunks)))
            tail = []
            tail_words = 0
            for previous in reversed(current):
                previous_words = _word_count(text[previous[0] : previous[1]])
                if tail_words + previous_words > overlap_words:
                    break
                tail.insert(0, previous)
                tail_words += previous_words
            if tail_words + words > max_words:
                tail, tail_words = [], 0
            current, count = tail, tail_words
        current.append(span)
        count += words
    if current:
        chunks.append(_make(text, current, len(chunks)))
    return chunks
