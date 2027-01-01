---
title: "LangGraphとA2Aによるマルチエージェントシステムの設計：提案・評価・協調"
emoji: "🤝"
type: "tech"
topics: ["python","langgraph","a2a","aiagent","llm"]
published: true
---

# はじめに

LogicKitの第15回です。これまでTool Calling、RAG、LangGraph、MCPを扱ってきました。今回は、異なる役割を持つエージェントが通信しながら処理を進めるマルチエージェントシステムを検討します。

特に、Agent2Agent Protocol（A2A）によるエージェント間のメッセージ交換と、LangGraphによるアプリケーション内の制御を区別し、それらを規範評価器と組み合わせる方法を学びます。

本記事ではA2A 1.0の直接メッセージ形式の一部を用いた模擬通信を実装します。実際のA2Aサーバー間の通信や、複数のLLMを使った協調実験は未実施です。

実装：[normative_ai/a2a_demo.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/a2a_demo.py)

# 1. マルチエージェントシステムとは何か

一つのエージェントがすべてのタスクを実行する代わりに、複数のエージェントが異なる知識・機能・目的を持ち、相互に情報交換しながら問題を解決する構成を考えることができます。

例えば、規範的AIエージェントの開発では、次の役割分担が考えられます。

| 役割 | 主な機能 |
| --- | --- |
| Proposer | 目的に応じた行為候補を生成する |
| Retriever | 関係する規範文書を検索する |
| Evaluator | 明示されたモデルで規範評価を行う |
| Coordinator | 評価結果に基づいて処理順序を制御する |

今回の実装はProposerを固定の模擬関数とし、EvaluatorをDay 01〜05の形式的評価器、CoordinatorをDay 13の状態遷移関数とします。Retrieverは独立した機能としてDay 12・14で実装済みですが、この通信例には統合していません。

独立した知的能力を持つ複数のLLMエージェントを実現したという意味ではなく、そのための責務分離とデータ境界の検証です。

# 2. LangGraph・MCP・A2Aの違い

| 技術 | 主に扱う問題 |
| --- | --- |
| LangGraph | アプリケーション内部の状態と処理の制御 |
| MCP | 外部ツール・リソース・コンテキストへの接続 |
| A2A | エージェント間の標準的な情報交換・タスク連携 |

LangGraphのノードがそれぞれ独立したネットワーク上のエージェントである必要はありません。また、MCPツールが必ずエージェントである必要もありません。A2Aは相手の内部実装を直接呼び出す代わりに、共通の通信形式で連携することを目指します。

実際のアプリケーションでは、LangGraphのノードからMCPツールやA2A対応エージェントを利用するなど、これらを組み合わせることが可能です。

# 3. A2Aの主要概念

A2Aでは、Agent Cardによってエージェントの能力や接続情報などを記述し、Messageによって通信を行い、継続的な仕事をTaskとして扱うことができます。Artifactはタスクから生成された成果物を表す概念です。

| 概念 | 内容 |
| --- | --- |
| Agent Card | エージェントの能力・接続先等の記述 |
| Message | 送信されるメッセージ |
| Part | テキストや構造化データ等の内容 |
| Task | 継続的な処理と状態 |
| Artifact | 処理によって得られた成果物 |

今回は仕様を限定して扱います。A2A 1.0のJSON-RPCバインディングにおけるSendMessageと直接Message応答を参照します。旧版のmessage/sendとはメソッド名や一部のデータ構造が異なるため、異なる版を混ぜないことが重要です。

実際のAgent Card取得、認証、HTTP通信、Task管理、ストリーミング、Artifactの処理は実装しません。

# 4. A2A形式のリクエスト

JSON-RPC 2.0の要求に、A2A 1.0のメッセージ構造を組み合わせます。

```python
from uuid import uuid4

def request_message(text: str, request_id: str) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "SendMessage",
        "params": {
            "message": {
                "messageId": str(uuid4()),
                "role": "ROLE_USER",
                "parts": [{"text": text}],
            }
        },
    }
```

JSON-RPCのidは要求と応答を対応付けるための識別子です。messageIdはA2Aのメッセージを識別する値です。この二つを区別します。

ここではエージェント間の通信を模した辞書を作成しています。HTTPヘッダーや接続先を設定してネットワーク送信しているわけではありません。

# 5. 模擬エージェントによる応答

今回は外部エージェントを呼び出す代わりに、固定された候補を返すfixtureを用意します。

```python
import json

def proposal_fixture(request: dict) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": request["id"],
        "result": {
            "message": {
                "messageId": str(uuid4()),
                "role": "ROLE_AGENT",
                "parts": [{
                    "text": json.dumps({"action": "redact"})
                }],
            }
        },
    }
```

この関数は問い合わせの意味を解釈せず、常にredactという候補を返します。目的は通信形式と後段の評価処理の確認です。

A2Aの通信形式を模した応答であっても、それだけで完全なA2Aサーバーや仕様準拠の実装と見なすことはできません。

# 6. 応答の検証

他のエージェントが生成した応答をそのまま信用することはできません。今回のパーサーでは最低限、JSON-RPCのバージョン、要求ID、エラーの有無、応答形式、メッセージのrole、Partの形を確認します。

```python
def parse_proposal(response, request_id):
    if (
        response.get("jsonrpc") != "2.0"
        or response.get("id") != request_id
        or "error" in response
    ):
        raise ValueError("Invalid RPC response")

    result = response.get("result")
    if not isinstance(result, dict) or "task" in result:
        raise ValueError("Only direct messages are supported")

    message = result.get("message")
    if (
        not isinstance(message, dict)
        or message.get("role") != "ROLE_AGENT"
    ):
        raise ValueError("Expected agent message")

    parts = message.get("parts")
    if (
        not isinstance(parts, list)
        or len(parts) != 1
        or not isinstance(parts[0], dict)
        or not isinstance(parts[0].get("text"), str)
    ):
        raise ValueError("Expected one text part")

    return parts[0]["text"]
```

このパーサーは、単一テキストPartを持つ直接Message応答に対応する限定的なものです。完全なA2Aのスキーマ検証ではありません。また、IDの一致は送信元の認証やメッセージの完全性を保証しません。

# 7. 規範評価器との統合

```mermaid
flowchart TD
    U[ユーザー要求] --> C[Coordinator]
    C --> A[提案側・A2A形式]
    A --> P[候補JSON]
    P --> V[応答検証]
    V --> N[OWP評価器]
    N --> D{強い許可}
    D -->|成立| H[人間による確認を要求]
    D -->|不成立・エラー| S[処理を保留]
```

A2Aメッセージから候補を取り出した後、Day 13の参照ワークフローへ渡します。

```python
from uuid import uuid4
from .workflow import run_local

def collaborate(text, evaluator, transport=proposal_fixture):
    request_id = str(uuid4())
    try:
        raw = parse_proposal(
            transport(request_message(text, request_id)),
            request_id,
        )
    except ValueError:
        return {
            "decision": "withhold_simulation",
            "assessment": {
                "executed": False,
                "error": "invalid_response",
            },
        }
    return run_local(raw, evaluator)
```

transportを引数として分離することで、模擬関数と将来の通信アダプターを交換可能にします。ただし、実際の通信を導入する場合には、通信障害、認証、タイムアウト、応答サイズなどの追加検証が必要です。

# 8. LangGraphへの接続

LangGraph版のワークフローにも、検証済みの候補JSONを渡すことができます。

```python
from normative_ai.workflow import build_graph
from normative_ai.a2a_demo import (
    request_message, proposal_fixture, parse_proposal,
)

request = request_message("Prepare a redacted report", "demo-1")
response = proposal_fixture(request)
raw = parse_proposal(response, "demo-1")

# evaluatorは信頼されたアプリケーション側で構築しておく。
graph = build_graph(evaluator)
result = graph.invoke({"arguments": raw})
```

この例はDay 13のStateGraphを再利用する設計を示します。現在の執筆環境にはLangGraph SDKが導入されていないため、実際のgraph.invokeは未検証です。今回実行したのは同じ遷移を表すrun_localです。

# 9. 動作結果

```python
from normative_ai.agent import OWPEvaluator
from normative_ai.core import FiniteModel
from normative_ai.a2a_demo import collaborate

model = FiniteModel(
    frozenset({"review", "redact", "raw_send"}),
    frozenset({"review", "redact"}),
)
evaluator = OWPEvaluator(model)

print(collaborate("Prepare a redacted report", evaluator))
```

固定の模擬エージェントがredactを返すため、評価結果は強い許可が成立し、義務は成立しないものとなります。最終状態はhuman_review_requiredです。

実行結果の要点：

```text
permitted: True
obligatory: False
executed: False
decision: human_review_required
```

別の要求IDが返る場合やエラー応答の場合には処理を保留します。いずれの場合も実際の報告書作成や送信は行いません。

# 10. マルチエージェントと戦略的合理性

機械倫理において、エージェント同士が通信できることと、合理的に協調できることは区別しなければなりません。

例えば、各エージェントの目的が異なる場合、提案の選択が個々の効用や他者の行動予測に依存することがあります。また、複数の規範が対立する場合には、単一の理想集合だけでは適切な分析が難しい可能性があります。

エージェント間の合意を、多数決や単純な応答の一致だけで判断するのではなく、認識論的ゲーム理論、形式的論証、義務論理などによって分析することが、本プロジェクトの今後の研究課題です。

今回の通信例には交渉、合意形成、利得関数、強化学習は含まれていません。

# 11. 検証結果とPhase 3の総括

```bash
python -m pytest -q quality_tests/test_phase3.py
```

Python 3.13.5のローカル再構成環境で、新規テスト15件が成功し、LangGraph本体の実行テスト1件は依存ライブラリ未導入のためスキップされました。

| 検証対象 | 結果 |
| --- | --- |
| Tool Callingのディスパッチと入力検証 | 7件成功 |
| 文書検索とMCP公開用関数 | 2件成功 |
| Pythonの参照ワークフロー | 3件成功 |
| LangGraph本体 | 1件スキップ |
| A2A形式の模擬通信と協調境界 | 3件成功 |

実際のLLM通信、MCPのstdio往復、A2Aのネットワーク通信、GitHub Actionsでの成功、全リポジトリの一括検証は確認していません。

# おわりに

Day 11〜15では、規範的AIエージェントのためのツール境界、文書検索、状態遷移、外部連携、メッセージ交換という技術を検討しました。

次のPhase 4では、義務論理の有限モデルを拡張し、許容可能性フィルタ、規範違反後の更新、形式的論証、戦略的相互作用のモデル化へ進みます。既存の機械倫理研究の理論的知見を、実際に検証可能な実装へ接続することが目標です。

本記事とコードはChatGPTの開発支援を利用して作成しました。模擬通信の検証と、実際のプロトコル相互運用性の検証を区別しています。

# 参考資料

- [A2A Protocol v1.0 Specification](https://a2a-protocol.org/v1.0.0/specification/)
- [A2A Protocol: What's New in v1.0](https://a2a-protocol.org/latest/whats-new-v1/)
- [LangGraph: Graph API overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- Boella, G., van der Torre, L., & Verhagen, H. (2006). Introduction to Normative Multiagent Systems. *Computational & Mathematical Organization Theory*, 12(2–3), 71–79.
