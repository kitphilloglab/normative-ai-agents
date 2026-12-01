---
title: "有限状態機械と状態遷移"
---

## 学習目標

状態、入力イベント、遷移規則を区別し、状態遷移を明示したプログラムを作ります。

## 状態機械とは何か

有限状態機械は有限個の状態と状態間の遷移を使ってシステムをモデル化する方法です。決定的な有限オートマトンでは、現在の状態と入力記号から次の状態が一意に定まります。実務上の状態機械では、特定のイベントに対して処理を実行したり、許可されない遷移を拒否したりすることがあります。

例として、論文の編集工程をモデル化します。草稿、審査中、確定という状態を設け、提出・差戻し・承認をイベントとします。これは言語受理用の完全なDFAではなく、許可された操作のみを記述した部分的な遷移モデルです。

| 現在の状態 | イベント | 次の状態 |
|---|---|---|
| draft | submit | review |
| review | revise | draft |
| review | approve | final |

## 実装：編集工程の制御

```python
from enum import Enum


class State(Enum):
    DRAFT = "draft"
    REVIEW = "review"
    FINAL = "final"


TRANSITIONS = {
    (State.DRAFT, "submit"): State.REVIEW,
    (State.REVIEW, "revise"): State.DRAFT,
    (State.REVIEW, "approve"): State.FINAL,
}


def transition(state: State, event: str) -> State:
    try:
        return TRANSITIONS[state, event]
    except KeyError as error:
        raise ValueError(f"{state.value}: {event} は許可されない") from error


if __name__ == "__main__":
    state = State.DRAFT
    for event in ("submit", "revise", "submit", "approve"):
        state = transition(state, event)
    assert state == State.FINAL
    for state, event in [(State.DRAFT, "approve"), (State.FINAL, "revise")]:
        try:
            transition(state, event)
        except ValueError:
            pass
        else:
            raise AssertionError("無効な遷移")
    print("状態遷移の検証完了")
```

## 状態遷移を明示する利点

分岐を表として管理すると、どの操作が許可されるかを一覧できます。ただし、状態数が増えると表も大きくなるので、必要に応じて階層的な状態や別のモデルを検討します。

状態遷移は数学的には、状態集合 Q、イベント集合 E に対する部分関数 δ: Q × E → Q とみなせます。未定義の入力に対してエラーを返すか、拒否状態に遷移させるかは仕様によります。有限オートマトンによる言語受理では、初期状態と受理状態集合も必要です。

## 演習と解答の方針

1. 審査中の論文を取り下げるイベントを追加する。解答：新状態 `WITHDRAWN` を定義し、`(State.REVIEW, "withdraw")` の遷移を登録する。
2. 状態の記録だけでは誰が承認したか分からない理由を述べる。解答：イベントの実行者は状態集合や遷移表の情報に含まれていない。
3. 初期状態から確定状態への最短経路を示す。解答：`submit`、`approve`。

## まとめ

状態遷移モデルは、システムが何を許容し何を拒否するかを明確にします。

## 参考文献

- Shaw, Z. A. (2018). *Learn More Python 3 the Hard Way: The Next Step for New Python Programmers*. Addison-Wesley, Exercise 30, pp. 122–125（S0003）。本章の説明・例題は独自に構成。
