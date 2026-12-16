import json
import os
import unittest

from bm25 import BM25
from fusion import reciprocal_rank_fusion
from metrics import evaluate_ranker
from vectors import VectorIndex

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as handle:
        return json.load(handle)


class FixtureRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load("corpus.json")
        cls.queries = load("queries.json")
        cls.ids = [doc["id"] for doc in cls.corpus]
        cls.bm25 = BM25([doc["text"] for doc in cls.corpus])
        cls.vectors = VectorIndex(load("vectors.json"))

    def bm25_ranking(self, query):
        return [self.ids[i] for i, _ in self.bm25.search(query["text"], 12)]

    def vector_ranking(self, query):
        return [doc_id for doc_id, _ in self.vectors.search(query["vector"], 12)]

    def hybrid_ranking(self, query):
        fused = reciprocal_rank_fusion([self.bm25_ranking(query), self.vector_ranking(query)])
        return [doc_id for doc_id, _ in fused]

    def test_fixture_shape(self):
        self.assertEqual(len(self.corpus), 12)
        self.assertEqual(len(self.queries), 8)
        self.assertEqual(set(self.vectors.vectors), set(self.ids))

    def test_bm25_finds_the_error_code_that_vectors_miss(self):
        query = self.queries[0]
        self.assertEqual(self.bm25_ranking(query)[0], "d10")
        self.assertNotIn("d10", self.vector_ranking(query)[:3])

    def test_vectors_find_the_paraphrase_that_bm25_misses(self):
        query = self.queries[2]
        self.assertEqual(self.vector_ranking(query)[0], "d01")
        self.assertNotIn("d01", self.bm25_ranking(query)[:3])

    def test_scores_of_the_three_rankers(self):
        scores = {
            name: evaluate_ranker(rank, self.queries, k=3)
            for name, rank in (("bm25", self.bm25_ranking), ("vector", self.vector_ranking), ("hybrid", self.hybrid_ranking))
        }
        self.assertEqual(round(scores["bm25"]["recall@3"], 4), 0.5625)
        self.assertEqual(round(scores["vector"]["recall@3"], 4), 0.75)
        self.assertEqual(round(scores["hybrid"]["recall@3"], 4), 0.8125)
        self.assertEqual(round(scores["bm25"]["mrr"], 4), 0.5868)
        self.assertEqual(round(scores["vector"]["mrr"], 4), 0.6468)
        self.assertEqual(round(scores["hybrid"]["mrr"], 4), 0.6875)

    def test_hybrid_beats_each_single_ranker_on_every_metric(self):
        scores = {
            name: evaluate_ranker(rank, self.queries, k=3)
            for name, rank in (("bm25", self.bm25_ranking), ("vector", self.vector_ranking), ("hybrid", self.hybrid_ranking))
        }
        for metric in ("recall@3", "mrr", "ndcg@3"):
            self.assertGreater(scores["hybrid"][metric], scores["bm25"][metric])
            self.assertGreater(scores["hybrid"][metric], scores["vector"][metric])


if __name__ == "__main__":
    unittest.main()
