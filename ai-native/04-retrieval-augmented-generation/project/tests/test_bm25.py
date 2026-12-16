import unittest

from bm25 import BM25, tokenize


class TokenizeTests(unittest.TestCase):
    def test_lowercase_words_and_numbers(self):
        self.assertEqual(tokenize("Hello, World 42!"), ["hello", "world", "42"])

    def test_identifiers_with_a_hyphen_stay_whole(self):
        self.assertEqual(tokenize("Error E-4012 on sign-in"), ["error", "e-4012", "on", "sign-in"])

    def test_empty(self):
        self.assertEqual(tokenize(""), [])


class BM25Tests(unittest.TestCase):
    def test_known_score(self):
        index = BM25(["a b", "c"])
        self.assertAlmostEqual(index.score("a", 0), 0.609969, places=5)
        self.assertEqual(index.score("a", 1), 0.0)

    def test_idf_of_a_rare_term_is_higher(self):
        index = BM25(["common rare", "common", "common", "common"])
        self.assertGreater(index.idf("rare"), index.idf("common"))
        self.assertGreater(index.idf("common"), 0)

    def test_search_orders_by_score_and_drops_zero_scores(self):
        index = BM25(["red apple", "green pear", "apple apple pie", "blue plum"])
        result = index.search("apple")
        self.assertEqual([i for i, _ in result], [2, 0])
        self.assertTrue(all(score > 0 for _, score in result))

    def test_term_frequency_saturates(self):
        index = BM25(["x x a b", "x x x x", "q r s t"])
        two, four = index.score("x", 0), index.score("x", 1)
        self.assertGreater(four, two)
        self.assertLess(four, 2 * two)

    def test_shorter_documents_score_higher_for_the_same_term_count(self):
        index = BM25(["cat", "cat dog bird fish"])
        self.assertGreater(index.score("cat", 0), index.score("cat", 1))

    def test_ties_are_broken_by_index(self):
        index = BM25(["same words", "same words"])
        self.assertEqual([i for i, _ in index.search("same")], [0, 1])

    def test_k_limits_the_result(self):
        index = BM25(["a", "a", "a"])
        self.assertEqual(len(index.search("a", k=2)), 2)

    def test_no_match_returns_an_empty_list(self):
        self.assertEqual(BM25(["a b"]).search("zzz"), [])

    def test_repeated_query_terms_count_once(self):
        index = BM25(["a b", "c"])
        self.assertEqual(index.score("a a a", 0), index.score("a", 0))

    def test_parameters_change_the_score(self):
        low = BM25(["x x x y", "z"], k1=0.5).score("x", 0)
        high = BM25(["x x x y", "z"], k1=2.0).score("x", 0)
        self.assertNotEqual(low, high)


if __name__ == "__main__":
    unittest.main()
