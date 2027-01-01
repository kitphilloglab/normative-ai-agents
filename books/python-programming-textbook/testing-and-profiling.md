---
title: "テスト・デバッグ・性能測定"
---

## 学習目標

期待値を検証するテストと、速度を測定する実験を区別します。

## テストの設計

テストは、具体的な入力に対する期待される動作を機械的に検証するものです。通常の入力だけでなく、空入力、境界値、不正な入力を設計します。バグの修正後に同じ問題が起こらないことを確認するテストを回帰テストと呼びます。

コードカバレッジは実行された行や分岐の割合を調べる指標です。高いカバレッジは有益ですが、期待値の正しさやすべての入力での正しさを保証しません。テスト結果と仕様・不変条件を組み合わせて評価しましょう。

## 実装：重複しない研究タグの件数

リストに既出の要素があるかを確認する方法と、集合を利用する方法を比較します。どちらも結果の同一性をまずテストします。

```python
import random
import timeit
import unittest


def unique_slow(tags: list[str]) -> int:
    seen = []
    for tag in tags:
        if tag not in seen:
            seen.append(tag)
    return len(seen)


def unique_fast(tags: list[str]) -> int:
    return len(set(tags))


class TestUnique(unittest.TestCase):
    def test_cases(self):
        cases = [([], 0), (["a"], 1), (["a", "a", "b"], 2)]
        for tags, expected in cases:
            with self.subTest(tags=tags):
                self.assertEqual(unique_slow(tags), expected)
                self.assertEqual(unique_fast(tags), expected)

    def test_equivalence(self):
        rng = random.Random(42)
        for _ in range(100):
            tags = [str(rng.randrange(20)) for _ in range(50)]
            self.assertEqual(unique_slow(tags), unique_fast(tags))


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestUnique)
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    tags = [str(i) for i in range(1000)] * 2
    for func in (unique_slow, unique_fast):
        samples = timeit.repeat(lambda: func(tags), repeat=3, number=5)
        print(func.__name__, min(samples) / 5, "秒/回")
```

## 測定結果を読む

`timeit.repeat` は測定を複数回繰り返し、各回に5回実行した合計秒数を返します。ここでは最小値を5で割った値を表示します。実行環境によって秒数は変化します。入力の生成を測定区間の外に置くことで、集計処理自体を比較します。

リストを使う方法は全要素が異なる場合、既出リストの探索が累積して O(n²) になります。集合を使う方法は一般的なハッシュ分布のもとで平均的に O(n) と考えられます。メモリ消費やハッシュのコストも評価の対象です。

関数単位の累積時間を調べるには、次を実行します。

```shell
python -m cProfile -s cumulative testing_and_profiling.py
```

これはスクリプト全体（テスト・測定処理を含む）のプロファイルです。目的の関数に絞りたい場合は、その関数だけを呼ぶ別スクリプトを用意します。

## 演習と解答の方針

1. 全タグが同じ入力で測定する。解答：`tags = ["x"] * 2000`。リストの既出要素数が1に保たれるので二次的な増加を前提にしない。
2. 集合が順序を保存するか確認する。解答：順序を仕様に含めるなら `dict.fromkeys` など別の手段を選ぶ。
3. カバレッジ100%でも失敗する場合を考える。解答：テストした入力以外で失敗する場合や期待値自体が誤っている場合。

## まとめ

まず正しさを確かめ、次にボトルネックを測定し、改良後も同じテストを通します。

## 参考文献

- Shaw, Z. A. (2018). *Learn More Python 3 the Hard Way: The Next Step for New Python Programmers*. Addison-Wesley, Exercises 3, 13–19、Part IV p. 107、Part V pp. 120–121（S0003）。本章の説明・例題は独自に構成。
