---
title: "LangGraphによる状態管理型AIエージェントの構築：規範評価による条件分岐"
emoji: "🕸️"
type: "tech"
topics: ["python","langgraph","llm","aiagent","logic"]
published: true
---

# はじめに

LogicKitの第13回です。Day 11ではTool Callingの入力を規範評価器へ接続し、Day 12では規範文書の検索処理を実装しました。今回は、個々の機能をどの順序で実行し、どの条件で処理を分岐させるかを管理するためにLangGraphを導入します。

規範的AIエージェントでは、許可が成立しない候補や不正な入力が、そのまま実行段階へ進まないことが重要です。今回は外部操作を行わない有限のワークフローで、この設計を明示します。

実装：[normative_ai/workflow.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/workflow.py)

# 1. ワークフローとエージェント

LLMをアプリケーションに組み込む方法にはさまざまなものがあります。処理順序や分岐条件を開発者が設計するワークフローと、モデルが次に実行する処理をある程度自律的に選択するエージェントは区別できます。

両者は排他的ではありません。LLMに候補を生成させ、候補の検証や権限管理を固定されたワークフローで行うことも可能です。

本プロジェクトでは、規範評価の結果に応じて遷移先を決定する部分を、LLMではなくPythonの関数で定義します。

# 2. グラフとしての処理

LangGraphのGraph APIでは、State、Node、Edgeなどを用いて処理を表現します。

| 概念 | 本実装における役割 |
| --- | --- |
| State | 候補の引数、評価結果、最終判断 |
| Node | 入力を受け取り状態更新を返す関数 |
| Edge | ノード間の処理順序 |
| Conditional Edge | 状態を検査して次のノードを決定 |
| START / END | 処理の開始点と終了点 |

今回のワークフローは次の構造です。

```mermaid
flowchart TD
    S[START] --> A[assess]
    A -->|強い許可が成立| R[review]
    A -->|非許可または不正入力| X[stop]
    R --> E[END]
    X --> E
```

reviewに到達することは人間の承認が完了したことではありません。人間による確認が必要という結果を返して終了します。stopも論理的な禁止を表すのではなく、アプリケーションが処理を保留するという方針です。

# 3. 状態の定義

```python
from typing import TypedDict

class State(TypedDict, total=False):
    arguments: str
    assessment: dict
    decision: str
```

TypedDictは辞書のキーと値の型を記述するための型です。total=Falseを指定しているため、初期状態にすべてのキーを含める必要はありません。

初期状態ではargumentsだけを与え、評価ノードがassessment、分岐先のノードがdecisionを追加します。型ヒントだけでは実行時に外部データが検証されないため、実際の引数検証は既存のPydanticモデルに委ねます。

# 4. 規範評価ノード

```python
from .tool_router import dispatch

def assess_node(state, evaluator):
    try:
        return {
            "assessment": dispatch(
                "assess_action",
                state["arguments"],
                evaluator,
            )
        }
    except (ValueError, KeyError):
        return {
            "assessment": {
                "error": "invalid_candidate",
                "executed": False,
            }
        }
```

Day 11で実装した関数を再利用し、正常な入力を規範評価へ渡します。不正なJSONや未知のラベルなどの場合はエラーを記録し、実行を行わない状態を返します。

ノード関数は元の状態を直接変更せず、更新する項目を辞書として返します。この構造はノードを独立に検証するうえで有用です。

# 5. 条件分岐の定義

```python
def route(state):
    if state.get("assessment", {}).get("permitted") is True:
        return "review"
    return "stop"

def review_node(state):
    return {"decision": "human_review_required"}

def stop_node(state):
    return {"decision": "withhold_simulation"}
```

ここで条件はpermittedが明示的にTrueであることです。値が欠けている場合やエラーの場合もstopへ遷移します。

この方針を形式的に記述すれば、評価結果を状態s、遷移先をf(s)として、

$$
f(s)=
\begin{cases}
review & P(X)\text{ が明示的に成立する場合}\\
stop & \text{それ以外}
\end{cases}
$$

と表せます。これはアプリケーションの制御規則です。OWPそのものの新しい推論規則を提案しているわけではありません。

# 6. LangGraphを使わない参照実装

グラフライブラリの導入以前に、遷移の意味を通常のPythonコードで表現できます。

```python
def run_local(arguments, evaluator):
    state = {"arguments": arguments}
    state.update(assess_node(state, evaluator))
    state.update(
        review_node(state)
        if route(state) == "review"
        else stop_node(state)
    )
    return state
```

この関数はLangGraphをインポートせずに動作します。ワークフローの意味とライブラリ依存の実行機構を分けることで、両者の挙動を比較するための参照実装として利用できます。

# 7. LangGraphによる実装

公式Graph APIに基づいて、同じノードと遷移をStateGraphへ登録します。

```python
from langgraph.graph import END, START, StateGraph

def build_graph(evaluator):
    graph = StateGraph(State)
    graph.add_node(
        "assess",
        lambda state: assess_node(state, evaluator),
    )
    graph.add_node("review", review_node)
    graph.add_node("stop", stop_node)
    graph.add_edge(START, "assess")
    graph.add_conditional_edges(
        "assess", route,
        {"review": "review", "stop": "stop"},
    )
    graph.add_edge("review", END)
    graph.add_edge("stop", END)
    return graph.compile()
```

compileは定義されたグラフを実行可能なオブジェクトへ変換します。invokeに初期状態を渡すことでワークフローを実行できます。

```bash
python -m pip install -r requirements-phase3.txt
```

これはPhase 3用のオプション依存関係です。依存関係の完全な固定はまだ行っていません。

# 8. 動作例

```python
from normative_ai.core import FiniteModel
from normative_ai.agent import OWPEvaluator
from normative_ai.workflow import run_local

evaluator = OWPEvaluator(FiniteModel(
    frozenset({"review", "redact", "raw_send"}),
    frozenset({"review", "redact"}),
))

for raw in [
    '{"action":"review"}',
    '{"action":"raw_send"}',
    'invalid',
]:
    print(run_local(raw, evaluator)["decision"])
```

ローカルで確認した遷移は以下のとおりです。

| 入力 | 判定 | 最終状態 |
| --- | --- | --- |
| review | 強い許可が成立 | human_review_required |
| raw_send | 強い許可が不成立 | withhold_simulation |
| invalid | 入力検証エラー | withhold_simulation |

LangGraphが導入された環境では次のように同じ初期状態を渡せます。

```python
from normative_ai.workflow import build_graph

app = build_graph(evaluator)
print(app.invoke({"arguments": '{"action":"review"}'}))
```

このLangGraph側の実行は執筆環境では未検証です。参照実装と一致することを確認する追加テストを用意しています。

# 9. 状態管理と動的認識論理の違い

本プロジェクトでは将来的に、情報の追加や規範違反に応じて規範状態そのものを更新する仕組みを検討しています。

例えば、情報漏洩がまだ発生していない状態と、既に発生したことが判明した状態では、考慮すべき義務が異なる可能性があります。こうした問題には、状態遷移を利用した規範の意味論的更新が必要になります。

ただし、LangGraphで状態を保持してノードを実行できることは、動的認識論理を実装したことを意味しません。前者は処理の制御機構であり、後者は情報更新の論理的構造を定める理論です。

今回の有限モデルは固定されており、理想集合の更新はまだ行っていません。

# 10. テストと今後の拡張

```bash
python -m pytest -q quality_tests/test_phase3.py -k 'workflow or graph'
```

今回のローカル再構成環境では参照実装の3件が成功しました。LangGraphのSDKが導入されていないため、グラフ実行との一致を確認する1件はスキップされました。

将来はRAGノード、複数候補の比較、再提案、人間による承認、明示的な停止条件、チェックポイントなどを導入する予定です。循環を持つグラフでは、無限ループを避けるために最大反復回数や失敗時の処理を設計する必要があります。

現段階のグラフは一度の評価で終了し、外部操作や承認待ちの永続化を行いません。

# おわりに

今回は、規範評価の結果による条件分岐を明示したワークフローを実装しました。LLMにすべての判断を任せるのではなく、明示的な制御機構と組み合わせることが、今後の機械倫理の実装につながります。

記事とコードはChatGPTの開発支援を受けて作成しました。Pythonの参照実装の検証結果と、未実施のLangGraph本体の実行検証を区別しています。

# 参考資料

- [LangGraph: Graph API overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Python: TypedDict](https://docs.python.org/3/library/typing.html#typing.TypedDict)
