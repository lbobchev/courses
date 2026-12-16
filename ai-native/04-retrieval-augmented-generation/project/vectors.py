import math


def cosine(a, b):
    # TODO(3): dot product divided by the product of the lengths. Return 0.0 for a zero vector.
    raise NotImplementedError("TODO(3)")


class VectorIndex:
    def __init__(self, vectors):
        self.vectors = dict(vectors)

    def search(self, query_vector, k=10):
        # TODO(3): return (id, cosine) pairs sorted by score descending, ties by id, at most k.
        raise NotImplementedError("TODO(3)")
