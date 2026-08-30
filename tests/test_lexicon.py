import tempfile
import unittest
from pathlib import Path

from jp2latin.lexicon import load_lexicon, LexiconError


class LoadLexicon(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def _write(self, text: str) -> Path:
        path = Path(self._tmp.name) / "w.tsv"
        path.write_text(text, encoding="utf-8")
        return path

    def test_reads_entries(self):
        path = self._write("# comment\n\ncorpus\tからだ\ncorvus\tカラス\n")
        entries = load_lexicon(path)
        self.assertEqual([e.word for e in entries], ["corpus", "corvus"])
        self.assertEqual(entries[0].phonemes, ("k", "o", "r", "p", "u", "s"))
        self.assertEqual(entries[0].gloss, "からだ")

    def test_missing_gloss_raises_with_lineno(self):
        path = self._write("corpus\n")
        with self.assertRaises(LexiconError) as ctx:
            load_lexicon(path)
        self.assertIn("1 行目", str(ctx.exception))

    def test_empty_headword_raises(self):
        path = self._write("\tからだ\n")
        with self.assertRaises(LexiconError):
            load_lexicon(path)

    def test_all_comments_raises(self):
        path = self._write("# only comment\n\n")
        with self.assertRaises(LexiconError):
            load_lexicon(path)

    def test_missing_file_raises(self):
        with self.assertRaises(LexiconError):
            load_lexicon(Path(self._tmp.name) / "nope.tsv")

    def test_bundled_lexicon(self):
        entries = load_lexicon()
        self.assertGreaterEqual(len(entries), 150)
        self.assertTrue(all(e.phonemes for e in entries))
        words = {e.word for e in entries}
        for expected in ("corpus", "corvus", "corona", "amor", "amare"):
            self.assertIn(expected, words)


if __name__ == "__main__":
    unittest.main()
