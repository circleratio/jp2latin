# jp2latin

日本語（ひらがな）の読みに近い響きのラテン語を探す CLI ツール。

入力したひらがなを音素列に変換し、同梱のラテン語単語リスト（各語を古典ラテン語の
発音規則で音素化したもの）と音素単位で比較して、音が近い順に候補を出力する。

```
$ jp2latin こるぷす
corpus	0.75	からだ、身体
corvus	0.62	カラス
lupus	0.62	狼
cervus	0.56	鹿
clarus	0.56	明るい、有名な
```

各行は `ラテン語<TAB>スコア<TAB>意味`。スコアは 0.00〜1.00（1.00 が完全一致方向）。

## 必要環境

- Python 3.10 以上（標準ライブラリのみ。第三者パッケージ不要）

## インストール

`pip` が使える環境:

```
pip install .
```

インストール後は `jp2latin` コマンドが使える。

`pip` が使えない環境では、リポジトリを取得して `src` を `PYTHONPATH` に通し、
モジュールとして実行する:

```
PYTHONPATH=src python3 -m jp2latin こるぷす
```

以下の使用例では `jp2latin` と表記するが、上記の `PYTHONPATH=src python3 -m jp2latin`
で読み替えられる。

## 使いかた

### 候補件数を変える（既定は 5 件）

```
$ jp2latin --limit 1 こるぷす
corpus	0.75	からだ、身体
```

### 複数語をまとめて調べる

語ごとに `# 入力語` の見出しが付き、空行で区切られる。

```
$ jp2latin こるぷす あもーる
# こるぷす
corpus	0.75	からだ、身体
corvus	0.62	カラス
lupus	0.62	狼
cervus	0.56	鹿
clarus	0.56	明るい、有名な

# あもーる
amare	0.79	愛する
amor	0.79	愛
mori	0.71	死ぬ
agere	0.62	行う、駆り立てる
habere	0.62	持つ
```

### 候補のしきい値を変える

類似度が `--min-score`（既定 0.5）未満の候補は表示しない。

```
$ jp2latin --min-score 0.7 こるぷす
corpus	0.75	からだ、身体
```

### ヘルプ・バージョン

```
$ jp2latin --help
$ jp2latin --version
```

## 終了コード

| コード | 意味 |
|---|---|
| `0` | すべての入力語で 1 件以上の候補を出力できた |
| `1` | 候補が 1 件も見つからなかった、または単語リストの読み込みに失敗した |
| `2` | 引数エラー（ひらがな以外の入力、`--limit` / `--min-score` の範囲外など） |

```
$ jp2latin コルプス
error: 入力はひらがなで指定してください: コルプス
$ echo $?
2
```

## 語彙の追加

ラテン語の語彙は `src/jp2latin/data/latin_words.tsv` にある。
`見出し語<TAB>日本語の語釈` の形式で行を追加すれば語彙が増える
（空行と `#` 行は無視される）。音素は読み込み時に綴りから自動生成されるため、
発音情報を書く必要はない。

## 開発者向け

### テスト

標準ライブラリの `unittest` で実行する:

```
PYTHONPATH=src python3 -m unittest discover -s tests
```

`pytest` が入っていれば `pytest` でも実行できる。

### ドキュメント

- [doc/requirement.md](doc/requirement.md) — 要求仕様
- [doc/spec.md](doc/spec.md) — 設計（モジュール構成・音素規則・エラー方針）
- [doc/plan.md](doc/plan.md) — 実装計画
