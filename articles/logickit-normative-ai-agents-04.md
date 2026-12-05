---
title: "Pydanticによる構造化データと状態管理：AIエージェントの入力検証"
emoji: "📦"
type: "tech"
topics: ["python","pydantic","json","llm","aiagent"]
published: true
---

# はじめに

LogicKitの第4回です。前回は、行為候補を表すCandidateと、規範評価器OWPEvaluatorを導入しました。今回は、外部から受け取るJSONデータをPydanticで検証し、型付きの内部モデルへ変換します。

ソースコード：[normative_ai/schemas.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/schemas.py)

# 1. LLMの生成結果とプログラムの入力

LLMが出力した文章は、そのままではアプリケーションで扱いやすいデータではありません。将来的にLLMに行為候補を生成させる場合、次のようなJSON形式を利用することが考えられます。

```json
{
  "name": "internal review",
  "outcomes": ["a"]
}
```

しかし、JSONであることは、期待したデータ構造であることを意味しません。必要なキーの欠落、誤った型、未知の属性、空文字列、未知の結果などが含まれる可能性があります。

このため、外部データと内部の規範推論機構との間に検証境界を設けます。

```mermaid
flowchart TD
    A[外部JSON] --> B[Pydanticによる構造検証]
    B --> C[Candidateへ変換]
    C --> D[FiniteModelによる意味論的検証]
    D --> E[AssessmentOutput]
```

# 2. JSON構文と意味的な妥当性

検証を三つの水準に分けます。

| 水準 | 問い | 例 |
| --- | --- | --- |
| 構文 | JSONとして解析可能か | 括弧や引用符が正しいか |
| スキーマ | 期待する属性と型を持つか | outcomesが文字列の配列か |
| ドメイン | 現在のモデルにおいて意味を持つか | aが可能世界集合に属するか |

Pydanticは主に構文・スキーマ検証を担います。特定の有限モデルの妥当性に関わる判定は、既存のFiniteModelに委ねます。

# 3. Pydanticの導入

Day 02のpyproject.tomlではPydantic 2系を依存関係として設定しました。

```bash
uv sync
uv run python -c "import pydantic; print(pydantic.__version__)"
```

本記事の検証に利用した環境ではPydantic 2.13.5が導入されていました。以下のコードはPydantic v2のAPIを使用します。

# 4. 入力スキーマを定義する

```python
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonBlank = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1)
]

class CandidateInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: NonBlank
    outcomes: list[NonBlank] = Field(min_length=1)
```

BaseModelを継承して入力モデルを定義します。nameは空白を除いた後も1文字以上、outcomesは少なくとも1要素を持つ文字列のリストであることを要求します。

strict=Trueは不必要な型変換を抑えるための設定です。厳密モードの詳細は型やPython入力・JSON入力の違いによって異なるため、すべての変換が排除されると理解するべきではありません。

extra="forbid"は定義されていない属性を拒否します。例えば次の入力は拒否されます。

```json
{
  "name": "proposal",
  "outcomes": ["c"],
  "permitted": true
}
```

外部からpermittedという評価結果を受け取らないことは、設計上重要です。許可の判定は候補生成側ではなく、独立した評価器が行います。

# 5. 内部モデルへの変換

```python
from .agent import Candidate

class CandidateInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: NonBlank
    outcomes: list[NonBlank] = Field(min_length=1)

    def to_domain(self) -> Candidate:
        return Candidate(self.name, frozenset(self.outcomes))
```

外部インターフェースではJSONの配列に対応するlistを使いますが、内部の意味論では集合を使います。frozensetに変換することで順序と重複を無視し、変更不能な集合として評価できます。

この変換は、今回の外延的モデルの意味条件に依存しています。もし結果の順序や出現回数に意味があるタスクを扱う場合には、同じ変換をそのまま採用できません。

また、Day 01の意味論では空の真理集合を評価すること自体は可能です。今回の入力スキーマは、具体的な候補提出のインターフェースとして空の候補を拒否します。意味論の定義を変更しているわけではありません。

# 6. 評価結果の構造化

```python
from .agent import OWPEvaluator

class AssessmentOutput(BaseModel):
    name: str
    permitted: bool
    obligatory: bool

def evaluate_json(raw: str, evaluator: OWPEvaluator) -> AssessmentOutput:
    candidate = CandidateInput.model_validate_json(raw).to_domain()
    assessment = evaluator.assess(candidate)
    return AssessmentOutput(
        name=candidate.name,
        permitted=assessment.permitted,
        obligatory=assessment.obligatory,
    )
```

model_validate_jsonはJSONを読み取り、スキーマに従って検証します。検証後の候補はOWPEvaluatorに渡され、既存の有限モデルに従って許可と義務が計算されます。

# 7. 実行例

```python
from normative_ai.core import FiniteModel
from normative_ai.agent import OWPEvaluator
from normative_ai.schemas import evaluate_json

model = FiniteModel(
    frozenset({"a", "b", "c"}),
    frozenset({"a", "b"}),
)
evaluator = OWPEvaluator(model)
raw = '{"name":"review","outcomes":["a"]}'
print(evaluate_json(raw, evaluator).model_dump_json())
```

出力例：

```json
{"name":"review","permitted":true,"obligatory":false}
```

不正な入力に対しては、スキーマ検証の場合にValidationError、未知の結果ラベルに対しては有限モデルのValueErrorが発生します。

```python
from pydantic import ValidationError

try:
    evaluate_json('{"name":"x","outcomes":[1]}', evaluator)
except ValidationError as exc:
    print(exc.errors(include_input=False))
```

運用環境のログに不正な入力の内容をそのまま記録すると、機密情報が含まれる可能性があります。上の例ではエラー情報から入力値を省いています。それでもエラーメッセージやログの取り扱いは用途に応じて精査する必要があります。

# 8. 状態管理への発展

現段階では、一つの入力に対して一つの有限モデルを用いる構成です。エージェントの状態を時系列で管理し、情報の追加によって規範が変化する仕組みはまだありません。

将来的には、現在の状況、候補の履歴、規範のバージョン、評価結果、承認状態などを明示的な状態として表現することを検討します。例えば、規範違反が発生した場合に状況を更新し、次善の義務を計算するには、状態間の遷移を定義する必要があります。

ただし、状態をPydanticのモデルとして記述するだけで、動的認識論理や義務更新の意味論が実装されたことにはなりません。構造化されたデータと、その状態を変化させる論理的規則は区別します。

# 9. 構造検証は安全性の十分条件ではない

正しい形式のJSONでも、記述された事実が真である保証はありません。LLMが誤って許容可能なラベルへ行為を割り当てれば、形式的評価器は誤った入力を評価することになります。

したがって、スキーマ検証は必要な防御の一つですが、規範遵守や安全性をそれだけで保証するものではありません。候補と実際のツール操作の対応、実行直前の再検証、人間による承認などを今後の設計課題とします。

# おわりに

今回は、JSONの構造検証と規範の意味論的評価を分離しました。次回はこれらの境界を自動テストで検証し、継続的インテグレーションへ組み込みます。

本記事とコードはAIの開発支援を受けて作成しています。Python 3.13.5、Pydantic 2.13.5で正常入力・不正入力を含むテストを実施しました。LLM APIとの実際の通信や動的な状態更新は未実装です。

# 参考資料

- [Pydantic: Models](https://docs.pydantic.dev/latest/concepts/models/)
- [Pydantic: Strict Mode](https://docs.pydantic.dev/latest/concepts/strict_mode/)
- [Pydantic: Fields](https://docs.pydantic.dev/latest/concepts/fields/)
