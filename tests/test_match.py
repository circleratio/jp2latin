import unittest

from jp2latin.lexicon import LexEntry
from jp2latin.match import phoneme_distance, search, similarity


def _entry(word: str, phonemes) -> LexEntry:
    return LexEntry(word=word, gloss="x", phonemes=tuple(phonemes))


class Similarity(unittest.TestCase):
    def test_identical_is_one(self):
        self.assertEqual(similarity(["k", "o", "r"], ["k", "o", "r"]), 1.0)

    def test_within_range(self):
        s = similarity(["k", "o", "r", "p", "u", "s"], ["a", "m", "o", "r"])
        self.assertGreaterEqual(s, 0.0)
        self.assertLessEqual(s, 1.0)

    def test_length_marker_cheaper_than_vowel_sub(self):
        self.assertLess(
            phoneme_distance(["a"], ["a", ":"]),
            phoneme_distance(["a"], ["e"]),
        )

    def test_near_consonant_cheaper_than_far(self):
        self.assertLess(
            phoneme_distance(["p"], ["b"]),
            phoneme_distance(["p"], ["r"]),
        )


class Search(unittest.TestCase):
    def setUp(self):
        self.lex = [
            _entry("amor", ["a", "m", "o", "r"]),
            _entry("amare", ["a", "m", "a", "r", "e"]),
            _entry("corpus", ["k", "o", "r", "p", "u", "s"]),
            _entry("mare", ["m", "a", "r", "e"]),
        ]

    def test_descending_and_limit(self):
        res = search(["a", "m", "o", "r"], self.lex, limit=2, min_score=0.0)
        self.assertEqual(len(res), 2)
        self.assertGreaterEqual(res[0].score, res[1].score)
        self.assertEqual(res[0].entry.word, "amor")
        self.assertEqual(res[0].score, 1.0)

    def test_min_score_filters(self):
        res = search(["a", "m", "o", "r"], self.lex, limit=10, min_score=0.99)
        self.assertEqual([m.entry.word for m in res], ["amor"])

    def test_tie_breaks_by_word(self):
        lex = [_entry("beta", ["b"]), _entry("alfa", ["b"])]
        res = search(["b"], lex, limit=10, min_score=0.0)
        self.assertEqual([m.entry.word for m in res], ["alfa", "beta"])

    def test_empty_when_nothing_passes(self):
        res = search(["x", "x", "x"], self.lex, limit=5, min_score=0.95)
        self.assertEqual(res, [])


if __name__ == "__main__":
    unittest.main()
