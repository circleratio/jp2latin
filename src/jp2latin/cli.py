"""コマンドラインインターフェース。"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .kana import NotHiraganaError, kana_to_phonemes, validate_hiragana
from .lexicon import LexEntry, LexiconError, load_lexicon
from .match import Match, search


def _version_string() -> str:
    try:
        from importlib.metadata import PackageNotFoundError, version

        try:
            return version("jp2latin")
        except PackageNotFoundError:
            return __version__
    except Exception:  # pragma: no cover - 予期しない環境差異
        return __version__


def _limit_type(value: str) -> int:
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"整数を指定してください: {value!r}")
    if n < 1:
        raise argparse.ArgumentTypeError("1 以上を指定してください")
    return n


def _score_type(value: str) -> float:
    try:
        x = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"数値を指定してください: {value!r}")
    if not 0.0 <= x <= 1.0:
        raise argparse.ArgumentTypeError("0.0〜1.0 の範囲で指定してください")
    return x


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jp2latin",
        description="日本語（ひらがな）の読みに近い響きのラテン語を探す。",
    )
    parser.add_argument(
        "words", nargs="+", metavar="ひらがな", help="調べる語。複数指定できる。"
    )
    parser.add_argument(
        "--limit", type=_limit_type, default=5, metavar="N",
        help="各語で出力する候補数（既定: 5）",
    )
    parser.add_argument(
        "--min-score", dest="min_score", type=_score_type, default=0.5, metavar="F",
        help="この類似度未満の候補は出さない（既定: 0.5）",
    )
    parser.add_argument(
        "--version", action="version", version=f"jp2latin {_version_string()}"
    )
    return parser


def run_one(
    word: str, lexicon: list[LexEntry], limit: int, min_score: float
) -> list[Match]:
    """1 語分の検索。``NotHiraganaError`` はそのまま送出する。"""
    validate_hiragana(word)
    return search(kana_to_phonemes(word), lexicon, limit, min_score)


def format_matches(matches: list[Match]) -> str:
    return "\n".join(
        f"{m.entry.word}\t{m.score:.2f}\t{m.entry.gloss}" for m in matches
    )


def _run(args: argparse.Namespace) -> int:
    try:
        lexicon = load_lexicon()
    except LexiconError as exc:
        print(f"error: 単語リストの読み込みに失敗しました: {exc}", file=sys.stderr)
        return 1

    multi = len(args.words) > 1
    blocks: list[str] = []
    missing = False

    for word in args.words:
        try:
            matches = run_one(word, lexicon, args.limit, args.min_score)
        except NotHiraganaError as exc:
            if blocks:
                print("\n\n".join(blocks))
            print(
                f"error: 入力はひらがなで指定してください: {exc.text}",
                file=sys.stderr,
            )
            return 2

        if matches:
            body = format_matches(matches)
        else:
            missing = True
            body = "(該当なし)"

        blocks.append(f"# {word}\n{body}" if multi else body)

    if not multi and missing:
        print("error: 該当するラテン語が見つかりませんでした", file=sys.stderr)
        return 1

    print("\n\n".join(blocks))
    if missing:
        print(
            "error: 該当するラテン語が見つからなかった語があります", file=sys.stderr
        )
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - 最後の砦
        print(f"error: 予期しないエラー: {exc!r}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
