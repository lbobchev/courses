import math
import re
from collections import Counter

_TOKEN = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*")


def tokenize(text):
    return _TOKEN.findall(text.lower())


class BM25:
    def __init__(self, documents, k1=1.2, b=0.75):
        self.k1 = k1
        self.b = b
        self.tokens = [tokenize(document) for document in documents]
        self.counts = [Counter(tokens) for tokens in self.tokens]
        self.lengths = [len(tokens) for tokens in self.tokens]
        self.average_length = sum(self.lengths) / len(self.lengths) if self.lengths else 0.0
        self.document_frequency = Counter()
        for counts in self.counts:
            self.document_frequency.update(counts.keys())

    def idf(self, term):
        # TODO(2): log(1 + (N - n + 0.5) / (n + 0.5)) with N documents and n documents that contain the term.
        raise NotImplementedError("TODO(2)")

    def score(self, query, index):
        # TODO(2): sum over the distinct query terms: idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / average_length)).
        raise NotImplementedError("TODO(2)")

    def search(self, query, k=10):
        # TODO(2): return (index, score) pairs with score > 0, sorted by score descending, ties by index, at most k.
        raise NotImplementedError("TODO(2)")
