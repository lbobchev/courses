import unittest

from chunker import chunk_text

TEXT = "One two three. Four five six. Seven eight nine. Ten eleven twelve."


class ChunkerTests(unittest.TestCase):
    def test_splits_on_sentence_boundaries_within_the_word_limit(self):
        chunks = chunk_text(TEXT, max_words=6)
        self.assertEqual([c.text for c in chunks], ["One two three. Four five six.", "Seven eight nine. Ten eleven twelve."])

    def test_one_chunk_when_the_text_fits(self):
        chunks = chunk_text(TEXT, max_words=100)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].text, TEXT)

    def test_overlap_repeats_the_last_sentence(self):
        chunks = chunk_text(TEXT, max_words=7, overlap_words=3)
        self.assertEqual(
            [c.text for c in chunks],
            ["One two three. Four five six.", "Four five six. Seven eight nine.", "Seven eight nine. Ten eleven twelve."],
        )

    def test_overlap_is_dropped_when_it_would_not_leave_room(self):
        chunks = chunk_text("a b c. d e f g h.", max_words=6, overlap_words=3)
        self.assertEqual([c.text for c in chunks], ["a b c.", "d e f g h."])

    def test_start_offsets_and_indexes(self):
        chunks = chunk_text(TEXT, max_words=7, overlap_words=3)
        self.assertEqual([c.index for c in chunks], [0, 1, 2])
        for chunk in chunks:
            self.assertEqual(TEXT[chunk.start : chunk.start + len(chunk.text)], chunk.text)

    def test_a_long_sentence_becomes_its_own_chunk(self):
        text = "Short one. " + "word " * 10 + "end. Short two."
        chunks = chunk_text(text, max_words=5)
        self.assertEqual(len(chunks), 3)
        self.assertGreater(len(chunks[1].text.split()), 5)

    def test_text_without_final_punctuation(self):
        chunks = chunk_text("First part. Last part without a dot", max_words=3)
        self.assertEqual(chunks[-1].text, "Last part without a dot")

    def test_empty_text(self):
        self.assertEqual(chunk_text("   \n  "), [])

    def test_whitespace_between_sentences_is_kept_inside_a_chunk(self):
        chunks = chunk_text("Alpha beta.\n\nGamma delta.", max_words=10)
        self.assertEqual(chunks[0].text, "Alpha beta.\n\nGamma delta.")

    def test_invalid_arguments(self):
        for kwargs in ({"max_words": 0}, {"max_words": 5, "overlap_words": 5}, {"max_words": 5, "overlap_words": -1}):
            with self.assertRaises(ValueError):
                chunk_text(TEXT, **kwargs)


if __name__ == "__main__":
    unittest.main()
