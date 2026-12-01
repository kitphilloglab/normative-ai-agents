---
title: "抽象データ型と不変条件"
---

## 学習目標

データの論理的な振る舞いと内部表現を区別し、不変条件を利用して実装を検証します。

## 抽象データ型

抽象データ型（ADT）とは、データをどのような操作で扱えるかを規定したものです。内部で配列を使うか、連結構造を使うかは別問題です。スタックは後入れ先出し（LIFO）、キューは先入れ先出し（FIFO）を特徴とします。処理待ちの研究ジョブを先着順で扱うならキューが自然です。

Pythonの `list` は末尾の追加・取り出しを使ったスタックに適し、両端操作には `collections.deque` が便利です。ここでは内部構造を理解するために、単方向連結リストでキューを自作します。実務ではまず標準ライブラリの利用を検討してください。

## 不変条件

操作の完了時に常に成り立つべき条件を不変条件といいます。このキューでは、空なら先頭と末尾がともに `None`、空でなければ先頭から末尾に到達でき、末尾の次は `None` です。要素数と到達可能なノード数が一致することも条件に含めます。

## 実装：研究ジョブキュー

```python
from dataclasses import dataclass


@dataclass
class Node:
    value: str
    next: "Node | None" = None


class JobQueue:
    def __init__(self):
        self.head = self.tail = None
        self.size = 0

    def put(self, value: str) -> None:
        node = Node(value)
        if self.tail is None:
            self.head = node
        else:
            self.tail.next = node
        self.tail = node
        self.size += 1

    def get(self) -> str:
        if self.head is None:
            raise IndexError("空のキュー")
        value = self.head.value
        self.head = self.head.next
        self.size -= 1
        if self.head is None:
            self.tail = None
        return value

    def check_invariant(self) -> bool:
        if self.size == 0:
            return self.head is None and self.tail is None
        if self.size < 0 or self.head is None or self.tail is None:
            return False
        node, last, count = self.head, None, 0
        while node is not None and count <= self.size:
            last, node = node, node.next
            count += 1
        return node is None and last is self.tail and count == self.size


if __name__ == "__main__":
    jobs = JobQueue()
    assert jobs.check_invariant()
    for name in ("実験A", "実験B", "実験C"):
        jobs.put(name)
        assert jobs.check_invariant()
    for name in ("実験A", "実験B", "実験C"):
        assert jobs.get() == name
        assert jobs.check_invariant()
    try:
        jobs.get()
    except IndexError:
        pass
    else:
        raise AssertionError("空キューから取り出せてしまった")
```

## 内部表現と計算量

`head` と `tail` はそれぞれ最初と最後のノードを参照します。末尾の参照を維持することで、追加も先頭からの取り出しも一定回数の参照更新で済みます（O(1)）。検査関数はノードをたどるため O(n) です。通常の操作に毎回全検査を追加すると、操作全体の計算量が変わる点に注意します。

双方向連結リストでは前のノードへの参照も保持します。挿入・削除時には両方向のリンクが整合している必要があります。二分探索木は各ノードのキーの大小に基づく順序条件、ハッシュ表はキーをハッシュ値から格納位置へ対応づける仕組みが中心になります。いずれも操作の仕様と内部の不変条件を分けて考えます。

## 演習と解答の方針

1. `peek`（削除せず先頭を見る操作）を追加する。解答：空なら `IndexError`、それ以外は `self.head.value`。
2. `get` の末尾リセットを省略するとどのテストが失敗するか。解答：最後の要素を削除した直後の不変条件検査。
3. `deque` を使った同等のキューを作る。解答：追加は `append`、取り出しは `popleft`。

## まとめ

ADTは操作の意味を定め、不変条件は内部表現の正しさを支えます。

## 参考文献

- Shaw, Z. A. (2018). *Learn More Python 3 the Hard Way: The Next Step for New Python Programmers*. Addison-Wesley, Exercises 13–15, 17, 20, 23（S0003）。本章の説明・例題は独自に構成。
