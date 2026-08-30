import unittest

from jp2latin.kana import NotHiraganaError, kana_to_phonemes, validate_hiragana


class ValidateHiragana(unittest.TestCase):
    def test_pure_hiragana_ok(self):
        validate_hiragana("こるぷす")
        validate_hiragana("あもーる")
        validate_hiragana("がっこう")

    def test_empty_rejected(self):
        with self.assertRaises(NotHiraganaError):
            validate_hiragana("")

    def test_katakana_rejected(self):
        with self.assertRaises(NotHiraganaError):
            validate_hiragana("コルプス")

    def test_kanji_rejected(self):
        with self.assertRaises(NotHiraganaError):
            validate_hiragana("漢字")

    def test_ascii_rejected(self):
        with self.assertRaises(NotHiraganaError):
            validate_hiragana("abc")
        with self.assertRaises(NotHiraganaError):
            validate_hiragana("こる123")

    def test_symbol_or_space_rejected(self):
        with self.assertRaises(NotHiraganaError):
            validate_hiragana("こ る")
        with self.assertRaises(NotHiraganaError):
            validate_hiragana("こ・る")

    def test_error_keeps_text(self):
        with self.assertRaises(NotHiraganaError) as ctx:
            validate_hiragana("コルプス")
        self.assertEqual(ctx.exception.text, "コルプス")


class KanaToPhonemes(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(
            kana_to_phonemes("こるぷす"),
            ["k", "o", "r", "u", "p", "u", "s", "u"],
        )

    def test_youon(self):
        self.assertEqual(kana_to_phonemes("きゃ"), ["k", "j", "a"])
        self.assertEqual(kana_to_phonemes("しょ"), ["s", "j", "o"])

    def test_long_vowel_ou(self):
        self.assertEqual(kana_to_phonemes("こう"), ["k", "o", ":"])

    def test_long_vowel_ei(self):
        self.assertEqual(kana_to_phonemes("せい"), ["s", "e", ":"])

    def test_chouonpu(self):
        self.assertEqual(
            kana_to_phonemes("あもーる"), ["a", "m", "o", ":", "r", "u"]
        )

    def test_sokuon_doubles_next_consonant(self):
        self.assertEqual(
            kana_to_phonemes("がっこう"), ["g", "a", "k", "k", "o", ":"]
        )

    def test_trailing_sokuon_ignored(self):
        self.assertEqual(kana_to_phonemes("あっ"), ["a"])

    def test_moraic_n(self):
        self.assertEqual(kana_to_phonemes("ほん"), ["h", "o", "n"])

    def test_dakuten(self):
        self.assertEqual(
            kana_to_phonemes("がぎぐ"), ["g", "a", "g", "i", "g", "u"]
        )

    def test_small_vowel_combo(self):
        self.assertEqual(kana_to_phonemes("ふぁ"), ["f", "a"])


if __name__ == "__main__":
    unittest.main()
