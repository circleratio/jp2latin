import contextlib
import io
import unittest

from jp2latin.cli import main


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


class Cli(unittest.TestCase):
    def test_basic(self):
        code, out, _ = run(["こるぷす"])
        self.assertEqual(code, 0)
        lines = out.strip().splitlines()
        self.assertTrue(lines)
        cols = lines[0].split("\t")
        self.assertEqual(len(cols), 3)
        self.assertRegex(cols[1], r"^\d\.\d\d$")
        self.assertNotIn("#", out)

    def test_limit(self):
        code, out, _ = run(["--limit", "1", "こるぷす"])
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 1)

    def test_multiple_words_have_headers_and_blank_line(self):
        code, out, _ = run(["こるぷす", "あもーる"])
        self.assertEqual(code, 0)
        self.assertIn("# こるぷす", out)
        self.assertIn("# あもーる", out)
        self.assertIn("\n\n", out)

    def test_non_hiragana_exit_2(self):
        code, _, err = run(["コルプス"])
        self.assertEqual(code, 2)
        self.assertIn("ひらがなで指定してください", err)

    def test_limit_zero_exit_2(self):
        with self.assertRaises(SystemExit) as ctx:
            run(["--limit", "0", "こるぷす"])
        self.assertEqual(ctx.exception.code, 2)

    def test_min_score_out_of_range_exit_2(self):
        with self.assertRaises(SystemExit) as ctx:
            run(["--min-score", "2", "こるぷす"])
        self.assertEqual(ctx.exception.code, 2)

    def test_version(self):
        with self.assertRaises(SystemExit) as ctx:
            run(["--version"])
        self.assertEqual(ctx.exception.code, 0)

    def test_help(self):
        with self.assertRaises(SystemExit) as ctx:
            run(["--help"])
        self.assertEqual(ctx.exception.code, 0)

    def test_no_match_exit_1(self):
        code, out, err = run(["--min-score", "1.0", "こるぷす"])
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "")
        self.assertIn("見つかりませんでした", err)

    def test_multi_word_partial_no_match_exit_1(self):
        code, out, err = run(["--min-score", "1.0", "あもーる", "こるぷす"])
        self.assertEqual(code, 1)
        self.assertIn("# あもーる", out)
        self.assertIn("(該当なし)", out)


if __name__ == "__main__":
    unittest.main()
