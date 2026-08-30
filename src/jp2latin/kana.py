"""ひらがなの検証と、ひらがな文字列から音素列への変換。

音素は共通の簡易セット（母音 a i u e o、長音マーカー ":"、
子音 p b t d k g m n r s z f h w j）で表す。音素列は list[str]。
"""

from __future__ import annotations

_VOWELS = frozenset("aiueo")

# 基本モーラ → 音素列
_BASE: dict[str, list[str]] = {
    "あ": ["a"], "い": ["i"], "う": ["u"], "え": ["e"], "お": ["o"],
    "か": ["k", "a"], "き": ["k", "i"], "く": ["k", "u"], "け": ["k", "e"], "こ": ["k", "o"],
    "が": ["g", "a"], "ぎ": ["g", "i"], "ぐ": ["g", "u"], "げ": ["g", "e"], "ご": ["g", "o"],
    "さ": ["s", "a"], "し": ["s", "i"], "す": ["s", "u"], "せ": ["s", "e"], "そ": ["s", "o"],
    "ざ": ["z", "a"], "じ": ["z", "i"], "ず": ["z", "u"], "ぜ": ["z", "e"], "ぞ": ["z", "o"],
    "た": ["t", "a"], "ち": ["t", "i"], "つ": ["t", "u"], "て": ["t", "e"], "と": ["t", "o"],
    "だ": ["d", "a"], "ぢ": ["z", "i"], "づ": ["z", "u"], "で": ["d", "e"], "ど": ["d", "o"],
    "な": ["n", "a"], "に": ["n", "i"], "ぬ": ["n", "u"], "ね": ["n", "e"], "の": ["n", "o"],
    "は": ["h", "a"], "ひ": ["h", "i"], "ふ": ["f", "u"], "へ": ["h", "e"], "ほ": ["h", "o"],
    "ば": ["b", "a"], "び": ["b", "i"], "ぶ": ["b", "u"], "べ": ["b", "e"], "ぼ": ["b", "o"],
    "ぱ": ["p", "a"], "ぴ": ["p", "i"], "ぷ": ["p", "u"], "ぺ": ["p", "e"], "ぽ": ["p", "o"],
    "ま": ["m", "a"], "み": ["m", "i"], "む": ["m", "u"], "め": ["m", "e"], "も": ["m", "o"],
    "や": ["j", "a"], "ゆ": ["j", "u"], "よ": ["j", "o"],
    "ら": ["r", "a"], "り": ["r", "i"], "る": ["r", "u"], "れ": ["r", "e"], "ろ": ["r", "o"],
    "わ": ["w", "a"], "ゐ": ["i"], "ゑ": ["e"], "を": ["o"],
    "ゔ": ["w", "u"],
}

# 拗音: 子音付きモーラ → その子音
_YOUON_BASE: dict[str, str] = {
    "き": "k", "ぎ": "g", "し": "s", "じ": "z", "ち": "t", "ぢ": "z",
    "に": "n", "ひ": "h", "び": "b", "ぴ": "p", "み": "m", "り": "r",
}
_SMALL_Y: dict[str, str] = {"ゃ": "a", "ゅ": "u", "ょ": "o"}
_SMALL_V: dict[str, str] = {"ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o"}

# 検証で許可する追加文字（ひらがなブロック外）
_EXTRA_OK = frozenset("ーゝゞ")


class NotHiraganaError(ValueError):
    """入力にひらがな以外の文字が含まれる（空文字列を含む）。"""

    def __init__(self, text: str) -> None:
        super().__init__(f"ひらがな以外の文字が含まれています: {text!r}")
        self.text = text


def _is_hiragana_char(ch: str) -> bool:
    return ("ぁ" <= ch <= "ゖ") or ch in _EXTRA_OK


def validate_hiragana(text: str) -> None:
    """``text`` がひらがな（＋長音符・繰り返し記号）だけでなければ
    :class:`NotHiraganaError` を送出する。空文字列も不許可。"""
    if not text:
        raise NotHiraganaError(text)
    if not all(_is_hiragana_char(ch) for ch in text):
        raise NotHiraganaError(text)


def _emit(out: list[str], mora: list[str], sokuon: bool) -> None:
    if sokuon and mora and mora[0] not in _VOWELS and mora[0] != ":":
        out.append(mora[0])
    out.extend(mora)


def kana_to_phonemes(text: str) -> list[str]:
    """ひらがな文字列を音素列へ変換する。``validate_hiragana`` 済みを前提とする。

    - 拗音「きゃ」→ ["k", "j", "a"]
    - 促音「っ」→ 次のモーラの頭子音を重ねる（語末の「っ」は無視）
    - 撥音「ん」→ ["n"]
    - 長音「ー」、および「おう」→ o:、「えい」→ e: を長母音 ":" にする
    """
    out: list[str] = []
    pending_sokuon = False
    prev_mora: tuple[str, ...] | None = None
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]

        if ch == "っ":
            pending_sokuon = True
            i += 1
            continue

        if ch == "ー":
            if out and out[-1] in _VOWELS:
                out.append(":")
            i += 1
            continue

        if ch == "ん":
            _emit(out, ["n"], pending_sokuon)
            pending_sokuon = False
            prev_mora = ("n",)
            i += 1
            continue

        if ch in ("ゝ", "ゞ"):
            if prev_mora:
                _emit(out, list(prev_mora), pending_sokuon)
                pending_sokuon = False
            i += 1
            continue

        # 拗音
        if ch in _YOUON_BASE and i + 1 < n and text[i + 1] in _SMALL_Y:
            mora = [_YOUON_BASE[ch], "j", _SMALL_Y[text[i + 1]]]
            _emit(out, mora, pending_sokuon)
            pending_sokuon = False
            prev_mora = tuple(mora)
            i += 2
            continue

        if ch in _BASE:
            mora = list(_BASE[ch])
            consumed = 1
            # 基本モーラ + 小書き母音（ふぁ, てぃ など）
            if (
                i + 1 < n
                and text[i + 1] in _SMALL_V
                and mora
                and mora[-1] in _VOWELS
            ):
                mora[-1] = _SMALL_V[text[i + 1]]
                consumed = 2

            # 長母音化: おう / えい
            if (
                consumed == 1
                and mora
                and mora[-1] in _VOWELS
                and i + 1 < n
                and (
                    (mora[-1] == "o" and text[i + 1] == "う")
                    or (mora[-1] == "e" and text[i + 1] == "い")
                )
            ):
                _emit(out, mora, pending_sokuon)
                pending_sokuon = False
                out.append(":")
                prev_mora = tuple(mora)
                i += 2
                continue

            _emit(out, mora, pending_sokuon)
            pending_sokuon = False
            prev_mora = tuple(mora)
            i += consumed
            continue

        if ch in _SMALL_V:
            _emit(out, [_SMALL_V[ch]], pending_sokuon)
            pending_sokuon = False
            i += 1
            continue

        # validate_hiragana 済みなら到達しない
        i += 1

    return out
