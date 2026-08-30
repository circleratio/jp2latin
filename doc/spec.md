# 設計

`doc/requirement.md` を入力とした `jp2latin` の実装方針。

## 全体方針

- Python 3、標準ライブラリのみ。実行時・ビルド時ともに第三者依存を持たない
  （編集距離も自前実装。`python-Levenshtein` 等は使わない）。
- 処理の流れ:
  1. CLI が引数を解釈し、各入力語について以下を実行
  2. 入力語をひらがな検証 → 音素列へ変換（`kana`）
  3. 同梱ラテン語リストを読み込み、各語を音素列へ変換（`lexicon` + `latin`、初回のみ）
  4. 入力音素列と各語の音素列の類似度を計算し、上位を選ぶ（`match`）
  5. 結果を整形して標準出力へ（`cli`）

## ディレクトリ構成

```
jp2latin/
├── doc/
│   ├── requirement.md
│   ├── spec.md
│   └── plan.md
├── src/
│   └── jp2latin/
│       ├── __init__.py        # __version__ を定義（バージョンの単一情報源）
│       ├── __main__.py        # python -m jp2latin 用。cli.main() を呼ぶ
│       ├── cli.py             # 引数解析・オーケストレーション・終了コード・出力整形
│       ├── kana.py            # ひらがな検証とかな→音素変換
│       ├── latin.py           # ラテン語の綴り→音素変換（古典ラテン語規則）
│       ├── lexicon.py         # 同梱単語リストの読み込みとエントリ表現
│       ├── match.py           # 音素列の距離・類似度・検索
│       └── data/
│           └── latin_words.tsv  # 同梱ラテン語単語リスト
├── tests/
│   ├── test_kana.py
│   ├── test_latin.py
│   ├── test_lexicon.py
│   ├── test_match.py
│   └── test_cli.py
├── pyproject.toml
└── README.md
```

## 音素インベントリ

かな側・ラテン語側の双方を、共通の簡易音素セットへ写像する。

- 母音: `a i u e o`
- 長母音: 母音の直後に `:`（例: 長い「お」＝ `o :`、ラテン語 `ā` ＝ `a :`）
  - 距離計算では `:` の有無の差は小さく扱う（下記「距離」参照）
- 子音: `p b t d k g m n r s z f h w j`
  - `j` は硬口蓋接近音（かなの「や行」、ラテン語の母音間 `i`）
  - `r` はかなの「ら行」とラテン語 `r` を同一視（区別しない）
  - 促音・二重子音は同じ子音の連続で表す（例: `k k`）
  - モーラ鼻音「ん」・ラテン語の語末 `m/n` は `n` に統一

音素列は「音素文字列のリスト」（`list[str]`）で表す。

## モジュール別の責務と主要シグネチャ

### `jp2latin/__init__.py`

```python
__version__: str  # 例 "0.1.0"
```

### `jp2latin/kana.py`

```python
class NotHiraganaError(ValueError):
    """入力にひらがな以外が含まれる。"""
    def __init__(self, text: str) -> None: ...

HIRAGANA_OK: frozenset[str]
# 許可する文字: U+3041–U+3096 のひらがな、長音符「ー」、
# 繰り返し記号「ゝ ゞ」、中黒や空白は不許可。

def validate_hiragana(text: str) -> None:
    """ひらがな以外を含めば NotHiraganaError。空文字列も不許可。"""

def kana_to_phonemes(text: str) -> list[str]:
    """ひらがな文字列を音素列へ。validate_hiragana 済みを前提とする。
    - 直音・拗音・撥音・促音・長音を処理する
    - 拗音「きゃ」→ ["k", "j", "a"]
    - 促音「っ」→ 次の子音を重ねる（語末の「っ」は無視）
    - 長音「ー」および「おう/えい」等の連母音は長母音 ":" を付与
      （簡易ルール: 「おう」→ o:、「えい」→ e:、それ以外の母音連続はそのまま）
    - 「を」→ ["o"]、「づ/ぢ」→ ["z"/"j"...] は現代仮名の音価に寄せる
    """
```

かな→音素の写像テーブルはモジュール内の定数 `_KANA_TABLE: dict[str, list[str]]`
として持つ（清音・濁音・半濁音・拗音を列挙）。

### `jp2latin/latin.py`

```python
def latin_to_phonemes(spelling: str) -> list[str]:
    """ラテン語の綴り（小文字化して処理、マクロン ā ē ī ō ū / æ œ を許容）を
    古典ラテン語の発音規則で音素列へ変換する。"""
```

適用する主な規則（上から順に適用）:

| 綴り | 音素 | 備考 |
|---|---|---|
| `ā ē ī ō ū` | 対応母音 + `:` | 長母音 |
| `ae` / `æ` | `a i` | 二重母音 |
| `oe` / `œ` | `o i` | 二重母音 |
| `au` | `a u` | 二重母音 |
| `eu` | `e u` | 二重母音 |
| `qu` | `k w` | |
| `ngu`+母音 | `n g w` | |
| `c` `k` `q` | `k` | `c` は常に /k/ |
| `g` | `g` | 常に硬音 |
| `v` | `w` | |
| 母音間の `i` | `j` | 子音的 i（例 `maior` → `m a j o r`） |
| 語頭・子音後の `i`+母音 | `j` + 母音 | |
| `x` | `k s` | |
| `ph` | `f` | |
| `th` | `t` | |
| `ch` | `k` | |
| `h` | （削除） | 弱く実現、距離への寄与を避ける |
| `y` | `i` | ギリシャ借用。/y/ は /i/ に寄せる |
| `z` | `z` | |
| 重子音 `ll` `tt` … | 同子音の連続 | |
| 語末 `m` | `n` | 鼻母音は簡易化 |
| その他 `a e i o u p b t d m n r s f l` | ほぼ字義通り（`l` は `r` と別音素にせず `r` に統一） | |

`l` の扱い: 音素セットを小さく保つため `l` は `r` に統一する
（日本語話者の音写では区別されないため）。

### `jp2latin/lexicon.py`

```python
@dataclass(frozen=True)
class LexEntry:
    word: str            # ラテン語見出し語（マクロン付きの表記を許容）
    gloss: str           # 日本語の語釈
    phonemes: tuple[str, ...]  # latin_to_phonemes(word) の結果

class LexiconError(RuntimeError):
    """単語リストの読み込み・解釈に失敗。"""

DEFAULT_LEXICON_PATH: Path  # importlib.resources 経由で data/latin_words.tsv

def load_lexicon(path: Path | None = None) -> list[LexEntry]:
    """TSV を読み、LexEntry のリストを返す。
    - 形式: 1 行 = "見出し語<TAB>語釈"、前後空白は除去
    - 空行と "#" で始まる行は無視
    - 列数不足・見出し語が空 → LexiconError（行番号付きメッセージ）
    - 各行で latin_to_phonemes を呼び phonemes を確定
    """
```

同梱データ `data/latin_words.tsv`:

- 初期収録は古典ラテン語の基本語・頻出語を手作業でキュレーションし 200 語程度。
- 名詞・動詞は代表的な 1 形（主格単数／不定法など）を見出しとする。
- 後から行を追加するだけで語彙を拡張できる。フォーマット以外の制約は課さない。
- 例:
  ```
  # headword<TAB>gloss
  corpus	からだ、身体
  corvus	カラス
  corona	冠
  amor	愛
  amare	愛する
  ```

### `jp2latin/match.py`

```python
def phoneme_distance(a: Sequence[str], b: Sequence[str]) -> float:
    """重み付き Levenshtein 距離。
    - 挿入・削除コスト 1.0
    - 置換コスト: 完全一致 0、
      「同じ基底母音で ':' の有無のみ違う」0.25、
      「母音どうし」0.5、「子音どうしで調音が近い群」0.5、その他 1.0
    - 近い子音群の例: {p,b} {t,d} {k,g} {s,z} {f,h,w} {m,n} は 0.5
    """

@dataclass(frozen=True)
class Match:
    entry: LexEntry
    score: float   # 0.0–1.0

def similarity(a: Sequence[str], b: Sequence[str]) -> float:
    """1 - phoneme_distance(a, b) / max(len(a), len(b))。0..1 にクランプ。"""

def search(query: Sequence[str], lexicon: Iterable[LexEntry],
           limit: int, min_score: float) -> list[Match]:
    """全エントリの similarity を計算し、min_score 以上を降順ソートして
    先頭 limit 件を返す。同点は見出し語の昇順で安定化。"""
```

### `jp2latin/cli.py`

```python
def build_parser() -> argparse.ArgumentParser: ...

def run_one(word: str, lexicon: list[LexEntry], limit: int,
            min_score: float) -> list[Match]:
    """1 語分の処理。NotHiraganaError はそのまま送出。
    候補 0 件なら空リストを返す（呼び出し側で no-match 扱い）。"""

def format_matches(matches: list[Match]) -> str:
    """1 行 = f"{word}\t{score:.2f}\t{gloss}" を改行連結。"""

def main(argv: list[str] | None = None) -> int:
    """終了コードを返す。例外は全てここでメッセージ＋コードに変換する。"""
```

出力仕様:

- 1 語のみ指定時: 見出し行なしで結果行だけを出力。
- 複数語指定時: 各語の前に `# <入力語>` を出力し、語の間に空行を 1 行入れる。
- 結果行はタブ区切り `word\tscore\tgloss`（`doc/requirement.md` の使いかた例に一致）。

## CLI 引数・オプション・終了コード

| 引数 / オプション | 説明 | 既定値 |
|---|---|---|
| `words`（位置引数, 1 個以上） | 調べるひらがな語。複数可 | （必須） |
| `--limit N` | 各語で出力する候補数。1 以上の整数 | `5` |
| `--min-score F` | この類似度未満の候補は出さない。0.0–1.0 | `0.5` |
| `-h`, `--help` | 使いかたを表示して終了 | — |
| `--version` | バージョンを表示して終了 | — |

| 終了コード | 条件 |
|---|---|
| `0` | すべての入力語で 1 件以上の候補を出力できた |
| `1` | いずれかの入力語で候補 0 件（該当なし）、または単語リスト読み込み失敗 |
| `2` | 引数エラー（`argparse` による解析失敗、`--limit`/`--min-score` の範囲外、ひらがな以外の入力） |

## エラーハンドリング方針

| 発生箇所 | 例外 | 変換先（`main` で処理） |
|---|---|---|
| `kana.validate_hiragana` | `NotHiraganaError` | stderr に `error: 入力はひらがなで指定してください: <語>`、コード 2 |
| `argparse` | `SystemExit(2)` | そのまま（usage は argparse が出力） |
| `--limit < 1` / `--min-score` 範囲外 | `argparse` の `type`/`choices` で弾く → `SystemExit(2)` | 同上 |
| `lexicon.load_lexicon` | `LexiconError` | stderr に `error: 単語リストの読み込みに失敗しました: <詳細>`、コード 1 |
| `search` の結果が空 | （例外なし） | stderr に `error: 該当するラテン語が見つかりませんでした`、コード 1。複数語なら他の語の結果は先に出力し、最後にコード 1 |
| 想定外の例外 | 任意 | 送出せず捕捉、stderr に `error: 予期しないエラー: <repr>`、コード 1 |

- 複数語処理では「ひらがな以外の語」に当たった時点でコード 2 を確定し、
  以降の語は処理しない（入力ミスは早期に知らせる）。
- 候補 0 件はコード 1 だが、致命的ではないので残りの語は処理を続ける。

## 標準ライブラリで完結しない箇所

- なし。かな→音素・ラテン語→音素・編集距離・データ同梱（`importlib.resources`）は
  すべて標準ライブラリで実装する。
- `importlib.resources.files("jp2latin.data")` で同梱 TSV を参照する
  （インストール後・zip 実行のいずれでも動く）。

## パッケージング方針

- `pyproject.toml`、ビルドバックエンドは `setuptools`。
- `src` レイアウト（`[tool.setuptools.packages.find] where = ["src"]`）。
- バージョンは `jp2latin/__init__.py` の `__version__` を単一情報源とし、
  `[project] dynamic = ["version"]` ＋
  `[tool.setuptools.dynamic] version = {attr = "jp2latin.__version__"}`。
- `--version` の出力は `importlib.metadata.version("jp2latin")` を優先し、
  取得失敗時は `jp2latin.__version__` にフォールバック。
- エントリポイント: `[project.scripts] jp2latin = "jp2latin.cli:main"`。
- パッケージデータ: `[tool.setuptools.package-data] jp2latin = ["data/*.tsv"]`。

## テスト方針

- フレームワークは `unittest`（標準ライブラリ）。`pytest` でも収集可能な書き方にする。
- `tests/` は `PYTHONPATH=src python -m unittest discover -s tests` で実行できる。

担保する項目:

| ファイル | 主な検証内容 |
|---|---|
| `test_kana.py` | 直音・濁音・拗音・促音・撥音・長音の音素化、「おう」→`o:`、語末「っ」無視、`validate_hiragana` が空文字列・カタカナ・漢字・英数字・記号・混在で `NotHiraganaError`、純ひらがなで通過 |
| `test_latin.py` | `c`→`k`、`v`→`w`、`ae`→`a i`、`qu`→`k w`、`x`→`k s`、母音間 `i`→`j`、`ll`→`r r`、`h` 削除、マクロン→長母音、`ph/th/ch` |
| `test_lexicon.py` | 正常 TSV の読み込み、`#`・空行の無視、列不足で `LexiconError`（行番号を含む）、同梱データが最低 1 行読める・全行 `latin_to_phonemes` が例外を出さない |
| `test_match.py` | `similarity` が 0..1、同一列で 1.0、`':'` 差の置換が母音置換より軽い、`search` が降順・件数 `limit`・`min_score` 未満を除外・同点で見出し語昇順 |
| `test_cli.py` | `main(["こるぷす"])` がコード 0 で結果行を出力、`--limit 1` で 1 行、複数語で `#` 見出しと空行、`コルプス` でコード 2 とメッセージ、候補なし条件でコード 1、`--version`／`--help` がコード 0、`--limit 0` がコード 2 |

- CLI テストは `main()` を直接呼び、`contextlib.redirect_stdout/redirect_stderr` で
  出力を捕捉する（サブプロセス起動はしない）。
- 境界値: `--limit 1`、`--limit` が語彙数を超える場合、`min_score` 境界、
  1 文字入力、長音のみ・撥音のみの入力。
