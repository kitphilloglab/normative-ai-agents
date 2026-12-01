---
title: "探索・整列と計算量"
---

## 学習目標

線形探索・二分探索・整列の違いを理解し、入力サイズと処理コストの関係を説明します。

## 計算量の考え方

入力の大きさを n とするとき、処理回数の増え方を漸近的に記述する方法がビッグO記法です。線形探索は最悪の場合に全要素を検査します。一方、整列済みのデータに対する二分探索は、候補範囲を半分ずつ狭めます。最悪時間計算量はそれぞれ O(n)、O(log n) です。

整列は探索の前処理として有用ですが、整列自体にも時間が必要です。検索を一度しか行わないなら、前処理なしの線形探索が適する場合もあります。

## 実装：昇順の論文IDから目的のIDを探索する

重複する値がある場合には最初の一致位置を返し、存在しなければ `None` とします。入力は昇順であることを前提とし、各探索で整列済みかを検査しない設計です。

```python
def first_index(values: list[int], target: int) -> int | None:
    left, right = 0, len(values)
    while left < right:
        mid = (left + right) // 2
        if values[mid] < target:
            left = mid + 1
        else:
            right = mid
    if left < len(values) and values[left] == target:
        return left
    return None


def insertion_sort(values: list[int]) -> list[int]:
    result = values.copy()
    for i in range(1, len(result)):
        item, j = result[i], i
        while j > 0 and result[j - 1] > item:
            result[j] = result[j - 1]
            j -= 1
        result[j] = item
    return result


if __name__ == "__main__":
    ids = [12, 4, 9, 4, 20]
    ordered = insertion_sort(ids)
    assert ordered == sorted(ids)
    assert ids == [12, 4, 9, 4, 20]
    assert first_index(ordered, 4) == 0
    assert first_index(ordered, 5) is None
    assert first_index([], 4) is None
    print(ordered, first_index(ordered, 9))
```

## アルゴリズムの比較

| アルゴリズム | 最悪時間計算量 | 特徴 |
|---|---|---|
| バブルソート | O(n²) | 隣接する値の交換 |
| 挿入ソート | O(n²) | 整列済み部分に挿入 |
| マージソート | O(n log n) | 分割した結果を併合 |
| クイックソート | O(n²) | ピボットで分割、平均的には O(n log n)（一般的な条件下） |

標準の `sorted` は安定な整列を提供します。比較可能なデータに対し、実務ではまず標準機能を利用し、学習のために各アルゴリズムを実装します。

二分探索のループでは、`left` より前の値は目標より小さく、`right` 以降の値は目標以上です。反復のたびに未確定の区間が縮小するので停止します。`first_index` はこの境界が目標と一致するかを最後に確認します。

## 演習と解答の方針

1. `[2, 2, 2]` から2を探索する。解答：0。
2. 挿入ソートが既に整列された入力でどのように動くか。解答：内側の反復に入らず O(n) 時間（コピーも含む）。
3. 整列済みデータで目標以上の最初の位置を返す。解答：存在確認の前に `left` を返す（標準の `bisect_left` と同様）。

## 発展

接尾辞配列は文字列の接尾辞を辞書順に整理するデータ構造です。三分探索木は文字単位の分岐を使う探索構造です。これらの全文検索への応用は後の章で詳述します。

## まとめ

計算量と実測時間を区別し、前提条件を満たすアルゴリズムを選びます。

## 参考文献

- Shaw, Z. A. (2018). *Learn More Python 3 the Hard Way: The Next Step for New Python Programmers*. Addison-Wesley, Exercises 16, 18–24（S0003）。本章の説明・例題は独自に構成。
