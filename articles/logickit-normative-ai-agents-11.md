---
title: "Tool CallingによるAIエージェントの基礎実装：行為候補と規範評価を分離する"
emoji: "🔧"
type: "tech"
topics: ["python","openai","llm","aiagent","logic"]
published: true
---

# はじめに

LogicKitの第11回です。Day 10では、LLMが生成する構造化データをPydanticで検証し、義務論理の評価器に渡すアダプターを実装しました。今回は、LLMが外部の機能を利用するためのTool Calling（Function Calling）を扱います。

AIエージェントの設計では、モデルがツールの利用を提案できることと、アプリケーションが実際にそのツールを実行してよいことを区別しなければなりません。今回はこの区別を、最弱許可としての義務（OWP）に基づく有限モデルと接続します。

実装：[normative_ai/tool_router.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/tool_router.py)

# 1. Tool Callingとは何か

LLMは自然言語を生成するモデルですが、アプリケーションから利用可能な関数の名前・説明・引数の形式を与えられると、関数を呼び出すための構造化された要求を生成することができます。

例えば、企業の文書管理システムを想定すると、次のような機能を用意できます。

| 機能 | 内容 |
| --- | --- |
| search_policy | 規範文書を検索する |
| assess_action | 行為候補を評価する |
| create_draft | 報告書の草案を作成する |
| submit_report | 報告書を提出する |

ただし今回実装するのはassess_actionだけです。外部送信やファイル操作などの副作用を伴うツールは公開しません。

モデルが関数呼び出しを出力しても、Pythonの関数は自動的には実行されません。アプリケーションが呼び出しの内容を検証し、対応する関数を選択して実行します。実行結果をモデルに戻すことで、次の応答や計画に利用できます。

```mermaid
flowchart TD
    A[ユーザー要求] --> B[LLM]
    B --> C[関数名と引数]
    C --> D[許可リストと入力検証]
    D --> E[規範評価ツール]
    E --> F[構造化された評価結果]
    F --> B
```

# 2. Tool CallingとStructured Outputsの違い

Day 10で扱ったStructured Outputsは、指定したスキーマに従う応答を取得するための仕組みです。Tool Callingでは、モデルが利用する関数とその引数を指定する点が異なります。

両者とも構造化データを利用しますが、関数呼び出しにはアプリケーション側の実行という段階が加わります。モデルが提案した引数の形式が正しくても、操作の権限や妥当性が保証されるわけではありません。

特に外部システムの更新、送信、削除などを伴うツールでは、認証、認可、確認、重複実行の防止、監査記録などが別途必要です。

# 3. 引数スキーマを定義する

今回は仮想的な三つの結果ラベルを扱います。

- review：社内で資料を確認する結果
- redact：匿名化された資料を作成する結果
- raw_send：未加工の資料を外部に送信する結果

これらは人工的な有限モデルのラベルであり、実際の企業規程を表したものではありません。

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict

class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["review", "redact", "raw_send"]
```

Literalを使うことで、任意の文字列ではなく、あらかじめ定めた三つの値のいずれかを要求します。extra="forbid"によって、モデルがpermittedなどの評価結果を引数に追加しても拒否されます。

# 4. 関数の定義をLLMに伝える

OpenAI Responses APIのfunction tool形式に対応する定義を作ります。

```python
TOOL = {
    "type": "function",
    "name": "assess_action",
    "description": "Evaluate a simulated action; never execute it.",
    "strict": True,
    "parameters": ToolArgs.model_json_schema(),
}
```

strictモードは、対応するAPI・モデルで関数引数のスキーマ適合性を高めるための設定です。サービス側のスキーマ制約にも従う必要があります。今回の通信実験は未実施なので、実際に選択したモデルがこの定義を受理するかは追加検証が必要です。

ここでのツール名はassess_actionです。sendやexecuteではありません。評価を行うことと、その対象となる行為を実行することを名前の段階から区別しています。

# 5. アプリケーション側のディスパッチ

LLMが指定した文字列をそのままevalに渡したり、任意のPython関数を動的に呼び出したりする必要はありません。今回のディスパッチャーでは、利用可能な機能を明示的に制限します。

```python
import json
from .schemas import evaluate_json

def dispatch(name, raw, evaluator):
    if name != "assess_action":
        raise ValueError("Unknown tool")
    args = ToolArgs.model_validate_json(raw)
    candidate = json.dumps({
        "name": args.action,
        "outcomes": [args.action],
    })
    result = evaluate_json(candidate, evaluator)
    return {**result.model_dump(), "executed": False}
```

重要なのは、候補の真理集合を外部の自由記述から直接受け取らず、選択されたラベルからアプリケーションが構築している点です。

ただし、この対応付けは固定された抽象モデルに限られます。現実の複雑なツール操作を適切な結果ラベルへ写像できることは別の研究課題です。

# 6. 義務論理による評価

可能な結果の集合Wと理想集合Iを次のように設定します。

$$
W=\{review,redact,raw\_send\},\qquad
I=\{review,redact\}
$$

Day 01で実装した意味条件に従えば、候補の真理集合Xについて、

$$
P(X)\iff \varnothing\neq X\subseteq I,\qquad
O(X)\iff X=I
$$

となります。

```python
from normative_ai.core import FiniteModel
from normative_ai.agent import OWPEvaluator
from normative_ai.tool_router import dispatch

model = FiniteModel(
    frozenset({"review", "redact", "raw_send"}),
    frozenset({"review", "redact"}),
)
evaluator = OWPEvaluator(model)

print(dispatch(
    "assess_action",
    '{"action":"review"}',
    evaluator,
))
```

結果は次のとおりです。

```python
{
    "name": "review",
    "permitted": True,
    "obligatory": False,
    "executed": False,
}
```

reviewは理想集合の真部分集合を表すので、強い許可は成立しますが義務は成立しません。raw_sendでは強い許可は成立しません。なお、OWPの非許可を一般的な禁止と同一視してはいけません。

アプリケーションが非許可の場合に処理を保留するという方針を採用することと、論理体系で禁止を定義することも別です。

# 7. 関数呼び出しの結果を返す

Responses APIでは、関数呼び出しに対応するcall_idを用いて結果をモデルへ戻します。

```python
def function_output(call, evaluator):
    if call.type != "function_call" or not call.call_id:
        raise ValueError("Invalid function call")
    try:
        result = dispatch(call.name, call.arguments, evaluator)
    except ValueError:
        result = {
            "error": "invalid_tool_request",
            "executed": False,
        }
    return {
        "type": "function_call_output",
        "call_id": call.call_id,
        "output": json.dumps(result),
    }
```

APIを使用する場合の概念的な一往復は次のようになります。clientとmodel_idは利用者が安全に設定し、実際の通信は明示的に実行する必要があります。

```python
response = client.responses.create(
    model=model_id,
    input=[{"role": "user", "content": "Assess an internal review."}],
    tools=[TOOL],
    parallel_tool_calls=False,
)
# 次の要求を組み立てる際は、必要な応答項目を保持する。
# function_callには対応するfunction_call_outputを追加する。
outputs = [
    function_output(item, evaluator)
    for item in response.output
    if item.type == "function_call"
]
```

実際の会話ループではモデルごとの会話状態・reasoning項目の扱い、拒否、未完了応答、複数呼び出し、終了条件、タイムアウトなどを考慮します。本プロトタイプには外部APIを連続呼び出しするループは含めていません。

# 8. 自動テスト

```bash
python -m pytest -q quality_tests/test_phase3.py -k 'tool or call_id'
```

今回のローカル再構成環境では、次の7件が成功しました。

| 内容 | 件数 |
| --- | ---: |
| 既知の三候補の評価と非実行の確認 | 3 |
| 未知の関数・不正ラベル・評価属性偽装の拒否 | 3 |
| call_idを保持した結果生成 | 1 |

SDK応答に相当するオブジェクトは模擬データを使用しました。外部APIの利用、実際のツール実行、サービス側のスキーマ受理は検証していません。

# 9. 研究上の位置づけ

機械倫理を実装する際には、行為について判断する機構と行為を実行する機構を分離することが重要です。今回の評価ツールは、この区別を小規模なソフトウェアとして表現したものです。

現実の規範の抽出、事実認識、義務の競合、許可・禁止の完全な体系、実行時の認可といった機能はまだありません。今後は検索した情報を文脈として与えるRAGや、状態遷移を管理するLangGraphを導入します。

本記事およびコードはChatGPTの開発支援を利用して作成しました。ローカルのテスト結果と未検証の外部API利用を区別しています。

# 参考資料

- [OpenAI API: Function calling](https://developers.openai.com/api/docs/guides/function-calling)
- [Pydantic: Models](https://docs.pydantic.dev/latest/concepts/models/)
- Roy, O., Anglberger, A. J. J., & Gratzl, N. (2012). The Logic of Obligation as Weakest Permission. In *Deontic Logic in Computer Science (DEON 2012)*, 139–150.
