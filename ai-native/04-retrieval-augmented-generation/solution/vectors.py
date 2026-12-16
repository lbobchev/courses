import math


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class VectorIndex:
    def __init__(self, vectors):
        self.vectors = dict(vectors)

    def search(self, query_vector, k=10):
        scored = [(doc_id, cosine(query_vector, vector)) for doc_id, vector in self.vectors.items()]
        return sorted(scored, key=lambda item: (-item[1], item[0]))[:k]
