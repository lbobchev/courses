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
        n = len(self.tokens)
        containing = self.document_frequency.get(term, 0)
        return math.log(1 + (n - containing + 0.5) / (containing + 0.5))

    def score(self, query, index):
        counts = self.counts[index]
        norm = 1 - self.b + self.b * self.lengths[index] / self.average_length
        total = 0.0
        for term in set(tokenize(query)):
            frequency = counts.get(term, 0)
            if frequency:
                total += self.idf(term) * frequency * (self.k1 + 1) / (frequency + self.k1 * norm)
        return total

    def search(self, query, k=10):
        scored = [(index, self.score(query, index)) for index in range(len(self.tokens))]
        ranked = sorted((item for item in scored if item[1] > 0), key=lambda item: (-item[1], item[0]))
        return ranked[:k]
