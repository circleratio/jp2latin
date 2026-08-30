"""同梱ラテン語単語リストの読み込みとエントリ表現。"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from .latin import latin_to_phonemes

_DATA_PACKAGE = "jp2latin.data"
_DATA_FILE = "latin_words.tsv"


@dataclass(frozen=True)
class LexEntry:
    """ラテン語 1 語のエントリ。"""

    word: str
    gloss: str
    phonemes: tuple[str, ...]


class LexiconError(RuntimeError):
    """単語リストの読み込み・解釈に失敗した。"""


def _default_lexicon_path() -> Path | None:
    try:
        return Path(str(resources.files(_DATA_PACKAGE).joinpath(_DATA_FILE)))
    except (ModuleNotFoundError, FileNotFoundError, TypeError):
        return None


DEFAULT_LEXICON_PATH: Path | None = _default_lexicon_path()


def _read_default_text() -> str:
    return (
        resources.files(_DATA_PACKAGE)
        .joinpath(_DATA_FILE)
        .read_text(encoding="utf-8")
    )


def load_lexicon(path: Path | str | None = None) -> list[LexEntry]:
    """単語リストを読み込み :class:`LexEntry` のリストを返す。

    - 形式: 1 行 = ``見出し語<TAB>語釈``。前後の空白は除去する。
    - 空行と ``#`` で始まる行は無視する。
    - 列数不足・見出し語や語釈が空・音素化不能 → :class:`LexiconError`（行番号付き）。
    """
    if path is None:
        try:
            text = _read_default_text()
        except (ModuleNotFoundError, FileNotFoundError, OSError) as exc:
            raise LexiconError(f"同梱データを読み込めません: {exc}") from exc
    else:
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError as exc:
            raise LexiconError(f"{path}: {exc}") from exc

    entries: list[LexEntry] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            raise LexiconError(f"{lineno} 行目: タブ区切りの語釈がありません: {raw!r}")
        word = parts[0].strip()
        gloss = parts[1].strip()
        if not word:
            raise LexiconError(f"{lineno} 行目: 見出し語が空です")
        if not gloss:
            raise LexiconError(f"{lineno} 行目: 語釈が空です")
        phonemes = tuple(latin_to_phonemes(word))
        if not phonemes:
            raise LexiconError(f"{lineno} 行目: 音素化できません: {word!r}")
        entries.append(LexEntry(word=word, gloss=gloss, phonemes=phonemes))

    if not entries:
        raise LexiconError("有効な単語が 1 つもありません")
    return entries
