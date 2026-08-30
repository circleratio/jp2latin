"""音素列どうしの距離・類似度と、語彙からの検索。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from .lexicon import LexEntry

_VOWELS = frozenset("aiueo")

# 調音が近い子音群（この中の置換は低コスト）
_CONSONANT_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"p", "b"}),
    frozenset({"t", "d"}),
    frozenset({"k", "g"}),
    frozenset({"s", "z"}),
    frozenset({"f", "h", "w"}),
    frozenset({"m", "n"}),
)


def _gap_cost(token: str) -> float:
    """挿入・削除コスト。長音マーカーは軽い。"""
    return 0.25 if token == ":" else 1.0


def _sub_cost(x: str, y: str) -> float:
    if x == y:
        return 0.0
    if x == ":" or y == ":":
        return 0.25
    if x in _VOWELS and y in _VOWELS:
        return 0.5
    for group in _CONSONANT_GROUPS:
        if x in group and y in group:
            return 0.5
    return 1.0


def phoneme_distance(a: Sequence[str], b: Sequence[str]) -> float:
    """重み付き Levenshtein 距離。"""
    a = list(a)
    b = list(b)
    prev = [0.0] * (len(b) + 1)
    for j in range(1, len(b) + 1):
        prev[j] = prev[j - 1] + _gap_cost(b[j - 1])
    for i in range(1, len(a) + 1):
        cur = [0.0] * (len(b) + 1)
        cur[0] = prev[0] + _gap_cost(a[i - 1])
        for j in range(1, len(b) + 1):
            cur[j] = min(
                prev[j - 1] + _sub_cost(a[i - 1], b[j - 1]),
                prev[j] + _gap_cost(a[i - 1]),
                cur[j - 1] + _gap_cost(b[j - 1]),
            )
        prev = cur
    return prev[len(b)]


def similarity(a: Sequence[str], b: Sequence[str]) -> float:
    """``1 - distance / max(len)`` を 0..1 にクランプした値。"""
    a = list(a)
    b = list(b)
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return max(0.0, min(1.0, 1.0 - phoneme_distance(a, b) / longest))


@dataclass(frozen=True)
class Match:
    entry: LexEntry
    score: float


def search(
    query: Sequence[str],
    lexicon: Iterable[LexEntry],
    limit: int,
    min_score: float,
) -> list[Match]:
    """``min_score`` 以上のエントリをスコア降順（同点は見出し語昇順）で
    最大 ``limit`` 件返す。"""
    query = list(query)
    matches = [
        Match(entry=entry, score=score)
        for entry in lexicon
        if (score := similarity(query, entry.phonemes)) >= min_score
    ]
    matches.sort(key=lambda m: (-m.score, m.entry.word))
    return matches[:limit]
