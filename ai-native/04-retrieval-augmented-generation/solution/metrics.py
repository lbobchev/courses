import math


def recall_at_k(retrieved, relevant, k):
    if not relevant:
        raise ValueError("relevant must not be empty")
    return len(set(retrieved[:k]) & set(relevant)) / len(set(relevant))


def reciprocal_rank(retrieved, relevant):
    for position, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            return 1.0 / position
    return 0.0


def ndcg_at_k(retrieved, relevant, k):
    if not relevant:
        raise ValueError("relevant must not be empty")
    gain = sum(1.0 / math.log2(position + 1) for position, doc_id in enumerate(retrieved[:k], start=1) if doc_id in relevant)
    ideal = sum(1.0 / math.log2(position + 1) for position in range(1, min(len(set(relevant)), k) + 1))
    return gain / ideal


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
