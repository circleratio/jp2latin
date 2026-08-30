import unittest

from jp2latin.latin import latin_to_phonemes


class LatinToPhonemes(unittest.TestCase):
    def test_c_is_always_k(self):
        self.assertEqual(latin_to_phonemes("corpus"), ["k", "o", "r", "p", "u", "s"])

    def test_v_is_w(self):
        self.assertEqual(latin_to_phonemes("corvus"), ["k", "o", "r", "w", "u", "s"])

    def test_ae_diphthong(self):
        self.assertEqual(latin_to_phonemes("caelum"), ["k", "a", "i", "r", "u", "n"])

    def test_qu(self):
        self.assertEqual(latin_to_phonemes("aqua"), ["a", "k", "w", "a"])

    def test_x_is_ks(self):
        self.assertEqual(latin_to_phonemes("rex"), ["r", "e", "k", "s"])

    def test_consonantal_i(self):
        self.assertEqual(latin_to_phonemes("maior"), ["m", "a", "j", "o", "r"])

    def test_double_l_becomes_r_r(self):
        self.assertEqual(latin_to_phonemes("bella"), ["b", "e", "r", "r", "a"])

    def test_h_is_dropped(self):
        self.assertEqual(latin_to_phonemes("hora"), ["o", "r", "a"])

    def test_macron_lengthens(self):
        self.assertEqual(latin_to_phonemes("lūna"), ["r", "u", ":", "n", "a"])

    def test_aspirates(self):
        self.assertEqual(latin_to_phonemes("philosophia")[:3], ["f", "i", "r"])
        self.assertEqual(latin_to_phonemes("theatrum")[0], "t")
        self.assertEqual(latin_to_phonemes("chorus")[0], "k")

    def test_final_m_is_n(self):
        self.assertEqual(latin_to_phonemes("templum")[-1], "n")

    def test_ngu_plus_vowel(self):
        self.assertEqual(latin_to_phonemes("lingua"), ["r", "i", "n", "g", "w", "a"])


if __name__ == "__main__":
    unittest.main()
