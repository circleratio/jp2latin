"""ラテン語の綴りを古典ラテン語の発音規則で音素列へ変換する。

音素セットは :mod:`jp2latin.kana` と共通。``l`` は日本語話者の音写で
``r`` と区別されないため ``r`` に統一し、``h`` は距離への寄与を避けるため
削除する。
"""

from __future__ import annotations

_VOWELS = frozenset("aeiou")
_VOWELS_WITH_MACRON = frozenset("aeiouāēīōū")

_MACRON: dict[str, str] = {"ā": "a", "ē": "e", "ī": "i", "ō": "o", "ū": "u"}

# 単字の写像（多文字パターンで先に処理されなかったもの）
_SINGLE: dict[str, str] = {
    "a": "a", "e": "e", "o": "o", "u": "u",
    "c": "k", "k": "k", "q": "k",
    "v": "w", "w": "w",
    "l": "r", "r": "r",
    "p": "p", "b": "b", "t": "t", "d": "d", "g": "g",
    "m": "m", "n": "n", "s": "s", "f": "f",
    "z": "z",
}


def _peek_vowel(s: str, idx: int) -> bool:
    return idx < len(s) and s[idx] in _VOWELS_WITH_MACRON


def latin_to_phonemes(spelling: str) -> list[str]:
    """ラテン語の綴り（マクロン ā ē ī ō ū、合字 æ œ を許容）を音素列へ。"""
    s = spelling.strip().lower().replace("æ", "ae").replace("œ", "oe")
    out: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        nxt = s[i + 1] if i + 1 < n else ""
        nn = s[i + 2] if i + 2 < n else ""

        # マクロン母音 → 長母音
        if c in _MACRON:
            out.append(_MACRON[c])
            out.append(":")
            i += 1
            continue

        # ngu + 母音
        if c == "n" and nxt == "g" and nn == "u" and _peek_vowel(s, i + 3):
            out.extend(["n", "g", "w"])
            i += 3
            continue

        # 二重母音
        pair = c + nxt
        if pair in ("ae", "oe"):
            out.extend([c, "i"])
            i += 2
            continue
        if pair == "au":
            out.extend(["a", "u"])
            i += 2
            continue
        if pair == "eu":
            out.extend(["e", "u"])
            i += 2
            continue

        # qu / gu + 母音
        if c == "q" and nxt == "u":
            out.extend(["k", "w"])
            i += 2
            continue
        if c == "g" and nxt == "u" and _peek_vowel(s, i + 2):
            out.extend(["g", "w"])
            i += 2
            continue

        # 気音（ギリシャ借用）
        if pair == "ph":
            out.append("f")
            i += 2
            continue
        if pair == "th":
            out.append("t")
            i += 2
            continue
        if pair == "ch":
            out.append("k")
            i += 2
            continue

        if c == "x":
            out.extend(["k", "s"])
            i += 1
            continue

        if c == "h":
            i += 1
            continue

        if c == "y":
            out.append("i")
            i += 1
            continue

        if c == "j":
            out.append("j")
            i += 1
            continue

        # 子音的 i: 語頭または母音間で、直後に母音があるとき
        if c == "i":
            prev = out[-1] if out else ""
            at_start = i == 0
            if nxt in _VOWELS and (at_start or prev in _VOWELS):
                out.append("j")
            else:
                out.append("i")
            i += 1
            continue

        if c in _SINGLE:
            out.append(_SINGLE[c])
            i += 1
            continue

        # 未知の文字（ハイフン等）は無視
        i += 1

    # 語末の m は鼻音化を簡易化して n に
    if out and out[-1] == "m":
        out[-1] = "n"

    return out
