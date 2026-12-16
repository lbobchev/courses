import math
import unittest

from fusion import reciprocal_rank_fusion
from vectors import VectorIndex, cosine


class CosineTests(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(cosine([1, 0], [1, 0]), 1.0)
        self.assertAlmostEqual(cosine([1, 0], [0, 1]), 0.0)
        self.assertAlmostEqual(cosine([1, 0], [1, 1]), 1 / math.sqrt(2))
        self.assertAlmostEqual(cosine([1, 2], [-1, -2]), -1.0)

    def test_scale_does_not_matter(self):
        self.assertAlmostEqual(cosine([1, 2], [10, 20]), 1.0)

    def test_zero_vector(self):
        self.assertEqual(cosine([0, 0], [1, 1]), 0.0)


class VectorIndexTests(unittest.TestCase):
    def test_search_orders_by_similarity(self):
        index = VectorIndex({"a": [1, 0], "b": [0, 1], "c": [1, 1]})
        self.assertEqual([d for d, _ in index.search([1, 0.1], k=3)], ["a", "c", "b"])

    def test_k_and_tie_break_by_id(self):
        index = VectorIndex({"b": [1, 0], "a": [1, 0], "c": [0, 1]})
        self.assertEqual([d for d, _ in index.search([1, 0], k=2)], ["a", "b"])


class FusionTests(unittest.TestCase):
    def test_scores_use_one_over_k_plus_rank(self):
        fused = dict(reciprocal_rank_fusion([["a", "b"], ["c", "a"]]))
        self.assertAlmostEqual(fused["a"], 1 / 61 + 1 / 62)
        self.assertAlmostEqual(fused["b"], 1 / 62)
        self.assertAlmostEqual(fused["c"], 1 / 61)

    def test_a_document_in_both_lists_wins(self):
        fused = reciprocal_rank_fusion([["a", "b"], ["c", "a"]])
        self.assertEqual([d for d, _ in fused], ["a", "c", "b"])

    def test_ties_keep_the_first_seen_order(self):
        fused = reciprocal_rank_fusion([["a", "b", "c"], ["b", "a", "d"]])
        self.assertEqual([d for d, _ in fused], ["a", "b", "c", "d"])

    def test_one_ranking_keeps_its_order(self):
        self.assertEqual([d for d, _ in reciprocal_rank_fusion([["x", "y", "z"]])], ["x", "y", "z"])

    def test_empty_input(self):
        self.assertEqual(reciprocal_rank_fusion([]), [])

    def test_k_changes_the_scores(self):
        fused = dict(reciprocal_rank_fusion([["a"]], k=10))
        self.assertAlmostEqual(fused["a"], 1 / 11)


if __name__ == "__main__":
    unittest.main()
