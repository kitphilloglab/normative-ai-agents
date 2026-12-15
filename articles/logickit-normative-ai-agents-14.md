---
title: "MCPによるAIエージェントと外部システムの接続：規範文書検索サーバーの設計"
emoji: "🔌"
type: "tech"
topics: ["python","mcp","llm","aiagent","protocol"]
published: true
---

# はじめに

LogicKitの第14回です。前回はLangGraphによる状態管理型ワークフローの設計を行いました。今回はModel Context Protocol（MCP）を取り上げ、AIアプリケーションと外部の機能・データを接続するための仕組みを学びます。

Day 12で実装した人工的な規範文書の検索機能を、MCPのツールとして公開する小さなサーバーとクライアントを用意します。ここでは外部データの更新、ファイル操作、ネットワーク公開などを行う必要はありません。

実装：[normative_ai/mcp_demo.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/mcp_demo.py)

# 1. MCPとは何か

LLMを利用するアプリケーションが社内文書、データベース、検索機能などを利用する場合、それぞれのシステムに対する接続方法を実装する必要があります。

MCPは、こうした外部機能や情報をアプリケーションへ提供するための標準化されたプロトコルです。個別の連携機能をすべて独自形式で実装するのではなく、対応するクライアントとサーバー間で共通の操作を利用できます。

MCPを導入すれば、すべての外部操作が安全になるわけではありません。接続先の信頼性、認証・認可、ツールの権限、渡すデータ、応答の検証などは引き続き重要です。

# 2. ホスト・クライアント・サーバー

MCPでは、AIアプリケーションが外部機能を利用する構造を次のように整理できます。

```mermaid
flowchart LR
    H[AIアプリケーション・ホスト] --> C[MCPクライアント]
    C <-->|MCP| S[MCPサーバー]
    S --> D[文書検索・外部機能]
```

ホストはLLMやアプリケーションの状態を管理し、クライアントはサーバーとの通信を担います。サーバーは利用可能な機能や情報を公開します。

MCPの代表的な機能には、次のものがあります。

| 機能 | 役割 |
| --- | --- |
| Tools | 呼び出し可能な機能 |
| Resources | 文書やデータなどのコンテキスト |
| Prompts | 再利用可能なプロンプト |

今回実装するのはToolsの小さな例です。ResourcesやPrompts、認証付きリモート接続は扱いません。

# 3. バージョンの選択

MCP Python SDKには複数の世代が存在します。2026年12月時点で公式ドキュメントはv2を現行の安定版として案内し、v1はメンテナンス系として区別しています。v1の初期化・セッションを利用するコードと、v2のClient/MCPServerを利用するコードを混ぜないことが重要です。

今回の記事では既存のFastMCPとClientSessionの実装パターンを明示的に学ぶため、v1系を選びます。最新版を採用したという意味ではありません。

```bash
python -m pip install "mcp>=1.28,<2"
```

requirements-phase3.txtにもこのバージョン範囲を記載しています。完全なバージョン固定とv2への移行検証は今後の課題です。

# 4. MCPで公開する検索機能

Day 12では、人工的な規範文書に対する語彙検索を実装しました。MCPを導入するために検索アルゴリズムそのものを書き換える必要はありません。

```python
def search_policy(query: str) -> str:
    from .retrieval import context_json

    return context_json(query)
```

この関数は問い合わせを受け取り、文書IDと本文をJSON文字列として返します。副作用を伴う処理はありません。今回のコーパスはコード内の三つの人工文書であり、実際の社内文書やユーザー情報は扱いません。

このようにドメインロジックを独立させておけば、通常のPython関数としてもMCPサーバー経由でも利用できるように設計できます。

# 5. サーバーの実装

MCP Python SDK v1のFastMCPを利用し、検索関数をツールとして登録します。

```python
def serve() -> None:
    from mcp.server.fastmcp import FastMCP

    server = FastMCP("logickit-policy-demo")
    server.tool()(search_policy)
    server.run(transport="stdio")
```

search_policyの型情報から、ツールの引数形式が構成されます。stdioは標準入力・標準出力を介して通信する方式です。今回の例ではネットワーク上に公開するサーバーを立ち上げるのではなく、クライアントからローカルの子プロセスとして起動します。

stdioを用いるサーバーでは、プロトコルメッセージと無関係なログを標準出力へ混在させないよう注意します。

# 6. クライアントの実装

v1のクライアントでは、通信路とClientSessionを開き、初期化した後にツール一覧を取得し、指定したツールを呼び出します。

```python
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def demo_client():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "normative_ai.mcp_demo", "serve"],
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print([t.name for t in tools.tools])

            result = await session.call_tool(
                "search_policy",
                {"query": "customer identifiers"},
            )
            if result.isError:
                raise RuntimeError("MCP tool failed")
            print(result.content)
```

async withは非同期リソースの管理に用います。通信終了時には子プロセスやセッションが適切に終了するよう、コンテキストマネージャーを使っています。

call_toolの結果は単なる文字列とは限りません。SDKの結果型に従ってエラーやコンテンツを確認する必要があります。

# 7. 実行方法

リポジトリのルートで、オプション依存関係を導入したうえで実行します。

```bash
python -m normative_ai.mcp_demo
```

クライアントが子プロセスとしてサーバーを起動し、search_policyを呼び出す設計です。SDKが導入された環境での追加検証が必要です。

今回の執筆環境ではMCP SDKが未導入であったため、実際のstdio通信は実行していません。検索関数自体の挙動は次の方法で確認しました。

```python
from normative_ai.mcp_demo import search_policy
import json

result = json.loads(search_policy("customer identifiers"))
print([p["id"] for p in result["untrusted_context"]])
```

結果：

```text
['P2', 'P3']
```

これはDay 12の検索結果と一致します。検索関数の動作確認はプロトコル通信の検証とは区別する必要があります。

# 8. Tool Callingとの関係

Day 11で扱ったTool Callingは、モデルが関数利用の要求を生成し、アプリケーションが実際の関数呼び出しを処理する仕組みでした。

MCPは外部のツールやコンテキストを標準的な方法で利用するための通信・連携の層として機能します。両者は組み合わせることが可能ですが、MCPサーバーを接続しただけでモデルがすべてのツールを安全に利用できるわけではありません。

例えば、MCPから公開されたツールの説明や応答は外部データとして扱い、アプリケーション側でツールの利用範囲を決めます。未知のツールを自動的に実行対象に追加しないことも重要です。

# 9. 機械倫理の実装における役割

規範的AIエージェントでは、規範文書の検索、現在の状況の取得、行為候補の評価など、さまざまな機能を外部化することが考えられます。

しかし、規範文書の提供元が信頼できること、文書が正しい版であること、取得した情報が適用可能であることは、通信プロトコルだけでは保証されません。

本実装では、MCPサーバーは検索結果を返すだけで、有限モデルの理想集合を変更する権限も、外部への送信を実行する権限も持ちません。アプリケーション側の規範評価機構との責務の分離を維持します。

# 10. テストと今後の課題

```bash
python -m pytest -q quality_tests/test_phase3.py -k context
```

検索コンテキストとMCP公開用関数の結果が一致することを確認しました。ただし、SDKの起動・初期化・list_tools・call_toolの一連の通信は未検証です。

次の段階では、SDKを導入した環境における接続テスト、バージョン固定、通信エラーやタイムアウト、ツール出力の検証などが必要です。v2への移行についても別途検討します。

# おわりに

MCPはAIアプリケーションと外部機能を接続するための重要な技術です。今回のように既存の機能を独立したサーバーとして公開できるように設計すると、アプリケーションとデータ提供側の責務を整理できます。

次回は、外部機能への接続とは異なる問題として、エージェント同士の通信を扱うA2Aを取り上げます。

本記事とコードはChatGPTの開発支援を受けて作成しました。公式のv1ドキュメントを参照し、未検証の通信処理を明記しています。

# 参考資料

- [MCP Python SDK v1](https://py.sdk.modelcontextprotocol.io/v1/)
- [MCP Python SDK v1: Writing Clients](https://py.sdk.modelcontextprotocol.io/v1/client/)
- [MCP Python SDK: Migration Guide](https://py.sdk.modelcontextprotocol.io/migration/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
