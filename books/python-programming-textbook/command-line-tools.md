---
title: "コマンドラインとテキスト処理"
---

## 学習目標

コマンドライン引数、ファイル入力、標準出力、終了状態の関係を理解します。

## インターフェースとしてのコマンド

GUIではボタンなどで操作しますが、コマンドラインでは文字列で処理を指示します。コマンドはシェルから起動され、引数を受け取ります。引数には処理対象を示す位置引数と、動作を変更するオプションがあります。

Pythonの `argparse` は引数を解析してヘルプや不正入力の通知を生成します。`pathlib.Path` はファイルへのパスをオブジェクトとして扱います。小さなツールを組み合わせる設計では、通常の結果を標準出力に、異常の説明を標準エラー出力に送ると、他のプログラムからも使いやすくなります。

## 実装：ノートの検索結果を集計する

研究ノートの各行に指定語が含まれるか調べ、該当行数を返します。大きなファイルを想定して1行ずつ読みます。文字コードはUTF-8と明示します。

```python
import argparse
from pathlib import Path
import sys


def count_matching(path: Path, keyword: str, ignore_case=False) -> int:
    if ignore_case:
        keyword = keyword.casefold()
    with path.open(encoding="utf-8") as stream:
        return sum(keyword in (line.casefold() if ignore_case else line)
                   for line in stream)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="ノートの該当行数を数える")
    parser.add_argument("file", type=Path)
    parser.add_argument("keyword")
    parser.add_argument("-i", "--ignore-case", action="store_true")
    args = parser.parse_args(argv)
    if not args.keyword:
        parser.error("検索語は空にできません")
    try:
        print(count_matching(args.file, args.keyword, args.ignore_case))
    except (OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## 実行方法

`command_line_tools.py` として保存し、UTF-8の `notes.txt` に `Python`、`Logic`、`python` の3行を書きます。

```shell
python command_line_tools.py notes.txt python -i
```

出力は `2` です。オプションを外すと `1` です。`with` は読み込み後にファイルを閉じます。`casefold` は大文字小文字を区別しない比較に利用できますが、Unicode正規化を行う機能ではありません。

## 応用への見取り図

| 処理 | Pythonで使う道具 | 注意点 |
|---|---|---|
| ディレクトリの探索 | `Path.rglob` | 巨大なツリーやアクセス権 |
| 列データの抽出 | `csv.reader` | 引用符と区切り文字 |
| パターン検索 | `re` | リテラル検索との違い |
| 並べ替え | `sorted` | 文字列順と数値順 |
| 重複の処理 | `set`、`dict` | 順序や隣接性の要件 |
| ファイル差分 | `difflib` | 比較単位の定義 |
| 外部プログラムとの連携 | `subprocess.run` | 信頼できない入力をシェルに渡さない |

## 演習と解答の方針

1. ファイルが存在しない場合の終了状態を調べる。解答：エラーを標準エラーに出し、1を返す。
2. 検索に該当する行番号を返す関数に変更する。解答：`enumerate(stream, start=1)` とリストへの追加を用いる。
3. 行数ではなく出現回数を集計する。解答：各行の `str.count` の値を足す。重なりを数える仕様なら別実装が必要。

## まとめ

ファイルの読み書き、引数解析、例外処理は、自動化ツールの基本的な構成要素です。

## 参考文献

- Shaw, Z. A. (2018). *Learn More Python 3 the Hard Way: The Next Step for New Python Programmers*. Addison-Wesley, Exercises 4–12, 25–29（S0003）。本章の説明・例題は独自に構成。
