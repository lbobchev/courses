import math


def recall_at_k(retrieved, relevant, k):
    # TODO(5): share of the relevant documents in the first k results. Raise ValueError if relevant is empty.
    raise NotImplementedError("TODO(5)")


def reciprocal_rank(retrieved, relevant):
    # TODO(5): 1 / rank of the first relevant document, or 0.0.
    raise NotImplementedError("TODO(5)")


def ndcg_at_k(retrieved, relevant, k):
    # TODO(5): binary gain, discount 1 / log2(rank + 1), divide by the ideal DCG. Raise ValueError if relevant is empty.
    raise NotImplementedError("TODO(5)")


def evaluate_ranker(rank, queries, k=3):
    recalls, ranks, ndcgs = [], [], []
    for query in queries:
        retrieved = rank(query)
        relevant = query["relevant"]
        recalls.append(recall_at_k(retrieved, relevant, k))
        ranks.append(reciprocal_rank(retrieved, relevant))
        ndcgs.append(ndcg_at_k(retrieved, relevant, k))
    count = len(queries)
    return {
        f"recall@{k}": sum(recalls) / count,
        "mrr": sum(ranks) / count,
        f"ndcg@{k}": sum(ndcgs) / count,
    }
