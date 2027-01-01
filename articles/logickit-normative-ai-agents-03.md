---
title: "Pythonの型システムとオブジェクト指向設計：規範的AIエージェントの基礎"
emoji: "🧩"
type: "tech"
topics: ["python","typing","oop","aiagent","logic"]
published: true
---

# はじめに

LogicKitの第3回です。第1回で有限モデルによるOWPの意味論を実装し、第2回で開発環境の設定を整備しました。今回は、その推論機構をエージェントから利用するために、Pythonの型ヒント、データクラス、Protocolを用いた設計を行います。

ソースコード：[normative_ai/agent.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/agent.py)

# 1. なぜエージェントと推論機構を分離するのか

エージェントが行為候補を生成する機能と、その候補を規範に照らして評価する機能は異なります。LLMの生成能力を利用したい一方で、生成された文章をそのまま規範判定として採用することは避けたいからです。

そこで、行為候補を共通のデータ形式で表現し、別の評価器に渡す構造を導入します。

```mermaid
flowchart LR
    A[候補生成器・将来のLLM] --> B[Candidate]
    B --> C[Evaluator]
    D[FiniteModel] --> C
    C --> E[Assessment]
```

現段階ではLLMによる候補生成は未実装です。まず評価器を独立してテストできる構造を構築します。

# 2. Pythonの型ヒント

Pythonは動的型付け言語です。変数への代入時に型注釈が強制されるわけではありません。

```python
def square(value: int) -> int:
    return value * value
```

この宣言は整数を受け取り整数を返すという設計上の契約を表します。型注釈だけでは実行時に不正な値を拒否できないため、外部から受け取るデータには別途検証が必要です。

型ヒントは、コードを読む人間、IDE、静的型検査器にとって重要な情報になります。特に複数のコンポーネントが連携するAIエージェントでは、何を入力として受け取り、何を返すのかを明確にできます。

# 3. dataclassでデータを定義する

第1回の有限モデルでは、命題の真理集合をPythonの集合によって表現しました。今回は、その集合に名前を付けた候補オブジェクトを導入します。

```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Candidate:
    name: str
    outcomes: frozenset[str]

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Candidate name must not be blank")
        object.__setattr__(
            self, "outcomes", frozenset(self.outcomes)
        )
```

dataclassは初期化メソッドや等値比較などを生成します。frozen=Trueは通常の属性への再代入を防ぎ、slots=Trueは属性の構造を限定します。

frozensetを使用するのは、有限モデルの評価途中で真理集合が意図せず変更されることを避けるためです。frozen=Trueだけでは内部の可変オブジェクトまで不変になるわけではないので、集合そのものを変更不能な型に変換しています。

なお、型注釈だけでは文字列以外の要素などを完全には拒否しません。外部入力用の厳密な検証は次回に追加します。

# 4. 評価結果をオブジェクトとして表現する

評価器は単一の真偽値ではなく、許可と義務の判定を返します。

```python
@dataclass(frozen=True, slots=True)
class Assessment:
    candidate: Candidate
    permitted: bool
    obligatory: bool
```

ここで重要なのは、義務と強い許可を区別することです。Day 01の意味条件では、理想集合をI、命題の真理集合をXとすると、次が成立します。

$$
P(X) \iff \varnothing \neq X \subseteq I
$$

$$
O(X) \iff X = I
$$

したがって、非空の真部分集合に対応する候補は許可されますが、義務ではありません。二つの真偽値を一つにまとめてしまうと、この差が失われます。

# 5. Protocolによるインターフェース設計

複数の評価方式を比較するためには、呼び出し側が特定のクラスに依存しすぎない設計が望まれます。

```python
from typing import Protocol

class Evaluator(Protocol):
    def assess(self, candidate: Candidate) -> Assessment: ...
```

Protocolは構造的部分型に基づいてインターフェースを表現できます。Evaluatorを明示的に継承していなくても、対応するメソッドの型を備えたクラスは、静的な型検査においてこの契約を満たし得ます。

ただしProtocolを定義しただけで、メソッドの意味的な正しさや実行時の型適合が保証されるわけではありません。

# 6. OWP評価器の実装

既存のFiniteModelを再実装する必要はありません。評価器がモデルを保持し、その機能を呼び出すようにします。

```python
from .core import FiniteModel

@dataclass(frozen=True, slots=True)
class OWPEvaluator:
    model: FiniteModel

    def assess(self, candidate: Candidate) -> Assessment:
        return Assessment(
            candidate=candidate,
            permitted=self.model.permitted(candidate.outcomes),
            obligatory=self.model.obligatory(candidate.outcomes),
        )
```

この設計は継承ではなく合成（composition）を利用しています。OWPEvaluatorはFiniteModelの一種ではなく、FiniteModelを利用する評価器です。

さらに、複数の候補を評価する関数を用意します。

```python
def assess_all(
    evaluator: Evaluator,
    candidates: list[Candidate],
) -> list[Assessment]:
    return [evaluator.assess(c) for c in candidates]
```

将来別の評価方式を実装しても、同じ契約を満たしていればこの関数を変更せずに利用できます。比較実験のベースラインを追加するときにも有用です。

# 7. 動作例

リポジトリのルートでPythonを起動し、次のコードを実行します。

```python
from normative_ai.core import FiniteModel
from normative_ai.agent import Candidate, OWPEvaluator, assess_all

model = FiniteModel(
    frozenset({"a", "b", "c"}),
    frozenset({"a", "b"}),
)
evaluator = OWPEvaluator(model)
candidates = [
    Candidate("review", frozenset({"a"})),
    Candidate("ideal alternatives", frozenset({"a", "b"})),
    Candidate("raw send", frozenset({"c"})),
]
for result in assess_all(evaluator, candidates):
    print(result.candidate.name, result.permitted, result.obligatory)
```

意味条件から導かれる出力は次のとおりです。

```text
review True False
ideal alternatives True True
raw send False False
```

ここでのa、b、cは互いに排他的な抽象的な結果のラベルです。個々の候補が実際に同時実行可能な行為であることを仮定していません。また、許可されないことと禁止されることは同一ではありません。

# 8. 設計上の意義と限界

今回追加したのは、候補・評価結果・評価器の型付きインターフェースです。エージェントの計画、記憶、ツール利用、行為選択はまだ実装していません。

また、実際の業務上の規範から理想集合を構築する機能もありません。形式的なモデルを与えた後の判定と、現実の規範をモデルへ変換する作業は別の研究課題です。

この設計の利点は、未実装の機能を明示したまま、規範判定の中核を独立に検証できることです。今回の評価器はPython 3.13.5上でテストし、部分集合・理想集合・非理想的な結果・複数候補の処理などを確認しました。

# おわりに

オブジェクト指向設計は、必ずしも大規模なクラス階層を構築することではありません。データの責務、評価の責務、呼び出し側の責務を区別し、変更の影響を限定することが重要です。

次回はPydanticを用いて、将来的にLLMが生成するJSONを安全に受け取るための入力検証を追加します。

本記事と初期コードはChatGPTの開発支援を利用して作成し、有限モデルのテストを実行しました。静的型検査器による検査は未実施です。

# 参考資料

- [Python: typing](https://docs.python.org/3/library/typing.html)
- [Python: dataclasses](https://docs.python.org/3/library/dataclasses.html)
- [PEP 544 — Protocols](https://peps.python.org/pep-0544/)
