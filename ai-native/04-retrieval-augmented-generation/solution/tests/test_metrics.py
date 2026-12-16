import unittest

from metrics import evaluate_ranker, ndcg_at_k, recall_at_k, reciprocal_rank


class MetricTests(unittest.TestCase):
    def test_recall_at_k(self):
        retrieved = ["x", "r1", "y", "r2"]
        self.assertEqual(recall_at_k(retrieved, ["r1", "r2"], 3), 0.5)
        self.assertEqual(recall_at_k(retrieved, ["r1", "r2"], 4), 1.0)
        self.assertEqual(recall_at_k(retrieved, ["r1", "r2"], 1), 0.0)

    def test_reciprocal_rank(self):
        self.assertEqual(reciprocal_rank(["x", "r1", "y"], ["r1"]), 0.5)
        self.assertEqual(reciprocal_rank(["r1"], ["r1"]), 1.0)
        self.assertEqual(reciprocal_rank(["x"], ["r1"]), 0.0)

    def test_ndcg_known_value(self):
        self.assertAlmostEqual(ndcg_at_k(["x", "r1", "y", "r2"], ["r1", "r2"], 3), 0.386853, places=5)

    def test_ndcg_is_one_for_a_perfect_ranking(self):
        self.assertAlmostEqual(ndcg_at_k(["r1", "r2", "x"], ["r1", "r2"], 3), 1.0)

    def test_ndcg_prefers_higher_positions(self):
        high = ndcg_at_k(["r1", "x", "y"], ["r1"], 3)
        low = ndcg_at_k(["x", "y", "r1"], ["r1"], 3)
        self.assertGreater(high, low)

    def test_empty_relevant_set_is_an_error(self):
        with self.assertRaises(ValueError):
            recall_at_k(["a"], [], 1)
        with self.assertRaises(ValueError):
            ndcg_at_k(["a"], [], 1)

    def test_evaluate_ranker_averages_over_queries(self):
        queries = [{"id": "q1", "relevant": ["a"]}, {"id": "q2", "relevant": ["b"]}]
        results = {"q1": ["a", "b"], "q2": ["a", "b"]}
        scores = evaluate_ranker(lambda q: results[q["id"]], queries, k=1)
        self.assertEqual(scores["recall@1"], 0.5)
        self.assertEqual(scores["mrr"], 0.75)
        self.assertEqual(scores["ndcg@1"], 0.5)


if __name__ == "__main__":
    unittest.main()
