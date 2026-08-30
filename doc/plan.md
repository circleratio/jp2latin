# 実装計画

`doc/spec.md` を入力とした実装ステップ。上から順に実施する。
テスト実行は `PYTHONPATH=src python -m unittest discover -s tests` を基本とする。

## 依存関係の概要

```
S1 (雛形) ─┬─ S2 (kana) ──────────┐
           ├─ S3 (latin) ─┬─ S4 (lexicon) ─┐
           │              └─ S5 (match) ────┼─ S6 (cli) ─ S7 (packaging) ─ S8 (手動確認) ─ S9 (最終確認)
           └──────────────────────────────┘
```

- S2 と S3 は並行実装可能（互いに独立）。
- S4 は S3 に依存（読み込み時に `latin_to_phonemes` を呼ぶ）。
- S5 は S3・S4 の型があれば書ける（音素列と `LexEntry` のみ利用）。
- S6 は S2・S4・S5 すべてに依存。
- S7（パッケージング）は S1 で最小限を用意し、S6 完了後に仕上げる。

---

## S1. プロジェクト雛形

**やること**
- `src/jp2latin/__init__.py`（`__version__ = "0.1.0"`）、`__main__.py`（`from .cli import main; raise SystemExit(main())`）を作成。
- 各モジュールの空ファイル（`cli.py` `kana.py` `latin.py` `lexicon.py` `match.py`）と `data/` ディレクトリを作成。
- `tests/` に空の `test_*.py` を作成。
- 最小限の `pyproject.toml`（`setuptools`、src レイアウト、dynamic version、`project.scripts`、`package-data`）を作成。

**完了条件**
- `PYTHONPATH=src python -c "import jp2latin; print(jp2latin.__version__)"` が `0.1.0` を出力。
- `PYTHONPATH=src python -m unittest discover -s tests` が 0 件テストで正常終了（エラーなし）。

---

## S2. かな→音素変換（`kana.py`）

**やること**
- `NotHiraganaError` を定義。
- `validate_hiragana(text)`: 空文字列・ひらがな以外（U+3041–U+3096、長音符「ー」、繰り返し記号以外）で送出。
- `_KANA_TABLE`（清音・濁音・半濁音・拗音）を定義。
- `kana_to_phonemes(text)`: 拗音・促音（次子音を重ねる／語末は無視）・撥音（`n`）・長音（「ー」および「おう」→`o:`、「えい」→`e:`）を処理。

**完了条件**
- `test_kana.py` が全項目パス（`doc/spec.md` テスト方針の `test_kana.py` 行）。
  - 例: `kana_to_phonemes("きゃ") == ["k","j","a"]`、`kana_to_phonemes("こるぷす") == ["k","o","r","u","p","u","s","u"]`、`kana_to_phonemes("こう") == ["k","o",":"]`。
  - `validate_hiragana("コルプス")` / `("漢字")` / `("abc")` / `("")` で `NotHiraganaError`、`("こるぷす")` で例外なし。

---

## S3. ラテン語綴り→音素変換（`latin.py`）

**やること**
- `latin_to_phonemes(spelling)`: 小文字化・マクロン正規化のうえ、`doc/spec.md` の規則表を上から順に適用。
- 実装は「多文字パターン（`qu` `ae` `ph` `th` `ch` `ngu` など）を先に走査 → 単字フォールバック」の走査ループ。
- `l`→`r`、`h`→削除、語末 `m`→`n`、重子音→連続、`y`→`i`、`x`→`k s`、母音間 `i`→`j` を実装。

**完了条件**
- `test_latin.py` が全項目パス。
  - 例: `latin_to_phonemes("corpus") == ["k","o","r","p","u","s"]`、`("corvus") == ["k","o","r","w","u","s"]`、`("caelum") == ["k","a","i","r","u","n"]`、`("aqua") == ["a","k","w","a"]`、`("maior") == ["m","a","j","o","r"]`、`("philosophia")` の先頭が `["f","i","r",...]`。

---

## S4. 単語リスト（`lexicon.py` ＋ `data/latin_words.tsv`）

**やること**
- `data/latin_words.tsv` に古典ラテン語の頻出語を手作業でキュレーションし 200 語程度収録（`見出し語<TAB>語釈`、`#` コメント可）。`doc/requirement.md` の使いかた例に出てくる語（`corpus` `corvus` `corona` `amor` `amare` など）を必ず含める。
- `LexEntry` dataclass、`LexiconError`、`DEFAULT_LEXICON_PATH`（`importlib.resources.files`）を定義。
- `load_lexicon(path=None)`: 空行・`#` 行を無視、列不足・見出し語空で `LexiconError`（行番号付き）、各行で `latin_to_phonemes` を実行して `phonemes` を確定。

**完了条件**
- `test_lexicon.py` が全項目パス。
  - 一時ファイルの正常 TSV を読める、`#`・空行が無視される、列不足で行番号入り `LexiconError`。
  - `load_lexicon()`（同梱データ）が 150 行以上を返し、全 `LexEntry.phonemes` が非空。
- `PYTHONPATH=src python -c "from jp2latin.lexicon import load_lexicon; print(len(load_lexicon()))"` が想定語数を出力。

---

## S5. 類似度と検索（`match.py`）

**やること**
- `phoneme_distance(a, b)`: 重み付き Levenshtein（DP）。置換コストは spec の規則（完全一致 0／`:` 差 0.25／母音同士 0.5／近い子音群 0.5／その他 1.0）。
- `similarity(a, b)`: `1 - dist / max(len)`、0..1 クランプ。
- `Match` dataclass、`search(query, lexicon, limit, min_score)`: 全件スコア計算 → `min_score` 以上を降順、同点は見出し語昇順、先頭 `limit` 件。

**完了条件**
- `test_match.py` が全項目パス。
  - `similarity(x, x) == 1.0`、範囲 0..1、`[a]`vs`[a:]` の距離 < `[a]`vs`[e]` の距離。
  - `search` が降順ソート・件数 `limit`・`min_score` 未満除外・同点安定。

---

## S6. CLI（`cli.py`）

**やること**
- `build_parser()`: `words`（`nargs="+"`）、`--limit`（`type=int`、1 以上を検証）、`--min-score`（`type=float`、0.0–1.0 を検証）、`--version`（`action="version"`）。
- `--version` 文字列は `importlib.metadata.version` 優先・`__version__` フォールバック。
- `run_one` / `format_matches` / `main(argv=None)` を実装。出力整形（1 語＝見出しなし、複数語＝`# 語`＋空行区切り、行は `word\tscore\tgloss`、score は `.2f`）。
- 例外→終了コード変換（`doc/spec.md` エラーハンドリング表のとおり）。非ひらがな語で即コード 2、候補 0 件はコード 1（残りの語は継続）。

**完了条件**
- `test_cli.py` が全項目パス。
  - `main(["こるぷす"])` がコード 0・タブ区切り結果行を出力。
  - `--limit 1` で 1 行、複数語で `#` 見出しと語間空行。
  - `main(["コルプス"])` がコード 2 かつ stderr に `入力はひらがなで指定してください`。
  - 候補なし条件でコード 1、`--version` / `--help` がコード 0、`--limit 0` がコード 2。

---

## S7. パッケージング仕上げ

**やること**
- `pyproject.toml` を最終化（`[project]` メタデータ、`dynamic=["version"]`、`[tool.setuptools.dynamic]`、`packages.find where=["src"]`、`package-data`、`[project.scripts]`）。
- `python -m build` は環境次第で不可のため必須にしない。代わりに editable/直実行で確認。

**完了条件**
- `PYTHONPATH=src python -m jp2latin こるぷす` が結果を出力。
- 可能なら `pip install -e .` 後に `jp2latin こるぷす` が動作（`pip` 不可の環境なら本ステップはスキップし、その旨を README とユーザー報告に反映）。

---

## S8. 手動動作確認

**やること** — `doc/requirement.md`「使いかた」の各コマンドを実行し、出力・終了コードを目視で突き合わせる。

```
# 基本（結果行が3件以上、上位が corpus 系）
PYTHONPATH=src python -m jp2latin こるぷす ; echo "exit=$?"

# 候補件数
PYTHONPATH=src python -m jp2latin --limit 1 こるぷす ; echo "exit=$?"

# 複数語（# 見出しと空行区切り）
PYTHONPATH=src python -m jp2latin こるぷす あもーる ; echo "exit=$?"

# 異常系: 非ひらがな → exit 2
PYTHONPATH=src python -m jp2latin コルプス ; echo "exit=$?"

# 異常系: 候補なし → exit 1
PYTHONPATH=src python -m jp2latin ん ; echo "exit=$?"

# 付帯: help / version
PYTHONPATH=src python -m jp2latin --help ; echo "exit=$?"
PYTHONPATH=src python -m jp2latin --version ; echo "exit=$?"
```

**完了条件**
- 上記すべてで、出力形式（タブ区切り、見出し、空行）と終了コードが `doc/requirement.md` の記述と一致。
- 不一致があれば実装または `doc/requirement.md` の例（スコア値など実装依存の数値）を実態に合わせて修正。

---

## S9. 最終確認

**やること**
- `PYTHONPATH=src python -m unittest discover -s tests -v` を実行。
- `doc/requirement.md` の「要求仕様」箇条書きを 1 項目ずつ実装・テストと突き合わせるチェック。
- 生成物（`__pycache__`、`.pytest_cache` 等）を削除。

**完了条件**
- テスト全件成功（失敗・エラー 0）。
- 要求仕様の各項目に対応する実装またはテストを指し示せる。
- 作業ツリーに副産物が残っていない。
- （この後、別途 `README.md` 作成ステップへ）
