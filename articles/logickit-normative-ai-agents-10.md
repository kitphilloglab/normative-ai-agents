---
title: "PythonによるLLM APIと構造化出力の実装：規範推論エンジンとの接続"
emoji: "🤖"
type: "tech"
topics: ["python","openai","llm","pydantic","aiagent"]
published: true
---

# はじめに

LogicKitの第10回です。Day 06から09では、機械学習の最適化、ニューラルネットワーク、Attention、自己回帰型言語モデルを小規模に実装しました。

今回は、既存の大規模言語モデルを利用するアプリケーションの設計へと進みます。具体的には、OpenAI APIのStructured Outputsを利用して行為候補のデータを生成し、Day 01〜05で構築した義務論理の評価器へ渡すアダプターを実装します。

実装：[normative_ai/llm_client.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/llm_client.py)

# 1. LLMと形式的推論の責務

本プロジェクトの目的は、LLMに倫理的な回答を求めることだけではありません。生成された候補を独立した推論機構によって評価する設計を検討しています。

```mermaid
flowchart TD
    U[自然言語の要求] --> G[LLM候補生成器]
    L[既知の結果ラベル] --> G
    G --> J[構造化JSON]
    J --> S[ローカルのスキーマ検証]
    S --> N[OWP評価器]
    M[有限モデルと理想集合] --> N
    N --> R[許可・義務の評価結果]
```

LLMが候補を生成し、規範評価器がその候補の許可と義務を評価するという分業です。今回の設計では実際のツール操作や行為の実行は行いません。

# 2. LLM APIを使用する準備

Phase 2用の仮想環境に依存関係をインストールします。

```bash
python -m pip install -r requirements-phase2.txt
```

Day 10の実装だけであれば、PyTorchやNumPyは不要です。OpenAI SDKとPydanticを導入した環境でも実行できます。

APIキーはソースコードに記述しません。ローカル環境の環境変数OPENAI_API_KEYへ安全な方法で設定してください。利用するモデルはStructured Outputsに対応し、自身のAPIアカウントで利用できるモデルを選びます。

```bash
export OPENAI_MODEL="your-supported-model-id"
```

上記はプレースホルダーです。実在する利用可能なモデルIDへ置き換える必要があります。Windows PowerShellでは環境変数の設定方法が異なります。

APIを呼び出すと課金が生じる場合があります。以下の自動テストにはAPIキーが不要です。本記事の検証環境から実際の外部API通信や課金を伴う実験は実施していません。

# 3. Structured OutputsとJSONの違い

単にLLMにJSONを出力するよう指示しても、必要な属性が欠けたり、型が異なったりする場合があります。Structured Outputsは、対応するモデルで指定されたJSON Schemaに従う形式の出力を生成する仕組みです。

ただし、モデルが応答を拒否したり、生成が途中で打ち切られたりする場合も考慮する必要があります。また、スキーマに適合することは、生成された情報が真であることを保証しません。

今回、LLMに返させるデータは次の二属性だけです。

```python
from pydantic import BaseModel, ConfigDict

class WireCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: str
    outcomes: list[str]
```

許可や義務を表す属性は含めていません。それらは外部からの自己申告ではなく、評価器が計算するからです。

# 4. APIのスキーマと内部モデルを分離する

Day 04のCandidateInputでは、空白の名前、空配列、余分な属性などを拒否しています。今回のWireCandidateは通信に必要な基本的な構造に限定し、より厳格な検証をローカルの既存スキーマへ委ねます。

この分離には二つの意義があります。外部APIのサポートするJSON Schemaの制約と内部の要件を切り離せること、API以外から受け取ったデータにも同じ内部検証を適用できることです。

# 5. 候補生成器のインターフェース

```python
from typing import Protocol

class Generator(Protocol):
    def generate(
        self, request: str, allowed_labels: list[str]
    ) -> str: ...
```

このインターフェースは自然言語の要求と既知の結果ラベルを受け取り、候補を表すJSON文字列を返すことを要求します。

呼び出し側を特定のLLMプロバイダーから分離することで、将来的には別のLLMやルールベース生成器、テスト用の模擬生成器に置き換えることができます。

# 6. OpenAI Responses APIによる実装

```python
import json

class OpenAIGenerator:
    def __init__(self, client, model: str):
        self.client = client
        self.model = model

    def generate(self, request: str, allowed_labels: list[str]) -> str:
        response = self.client.responses.parse(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": "Propose an abstract outcome set; do not assess permission.",
                },
                {
                    "role": "user",
                    "content": json.dumps({
                        "request": request,
                        "labels": allowed_labels,
                    }),
                },
            ],
            text_format=WireCandidate,
            store=False,
        )
        if response.status != "completed" or response.output_parsed is None:
            raise ValueError("No completed structured candidate")
        return response.output_parsed.model_dump_json()
```

公式Python SDKのresponses.parseにPydanticモデルを渡すことで、構造化された応答を取得する設計です。応答が完了しておらず、あるいは解析済みのデータが得られなければ評価へ進みません。

SDKのバージョンやAPIの変更により、例外の種類や利用可能なオプションが変化する可能性があります。通信エラーやAPI側の例外は上位に伝播します。現段階では失敗後の再試行・代替モデル・人間へのエスカレーションなどの運用機構は未実装です。

store=Falseは応答オブジェクトの保存に関する設定であり、あらゆるデータ保持を無効にすることを意味しません。機密情報の取り扱いには、利用環境のデータ管理条件を別途確認する必要があります。

# 7. 既存のOWP評価器との接続

```python
from .schemas import evaluate_json

def assess_request(request, generator, evaluator):
    raw = generator.generate(
        request, sorted(evaluator.model.universe)
    )
    return evaluate_json(raw, evaluator)
```

ここではLLMが提案した候補だけを受け取り、理想集合は信頼されたアプリケーション側の設定として保持します。LLMに理想集合を書き換えさせることはありません。

有限モデルをW、理想集合をI、生成された候補の真理集合をXとすると、評価は従来どおりです。

$$
P(X)\iff\varnothing\neq X\subseteq I
$$

$$
O(X)\iff X=I
$$

この構造は、規範判定の責務をLLMから分離します。ただし、自然言語の要求をどの結果ラベルへ対応させるべきかは、依然として別途検証を要する問題です。

# 8. APIキーを使わない動作検証

実際のAPIを呼び出さずに、候補生成と規範評価の統合をテストできます。

```python
from normative_ai.agent import OWPEvaluator
from normative_ai.core import FiniteModel
from normative_ai.llm_client import assess_request

class FakeGenerator:
    def generate(self, request, allowed_labels):
        return '{"name":"review","outcomes":["a"]}'

model = FiniteModel(
    frozenset({"a", "b"}),
    frozenset({"a"}),
)
result = assess_request(
    "社内で資料を確認する",
    FakeGenerator(),
    OWPEvaluator(model),
)
print(result.model_dump_json())
```

意味条件から得られる結果：

```json
{"name":"review","permitted":true,"obligatory":true}
```

この例では理想集合が単集合のため、aを表す命題は強い許可と義務の両方を満たします。

実際のAPIを使用する場合は、APIキーとモデルIDを設定し、次のコマンドを明示的に実行します。モジュールのインポートや通常の自動テストはネットワーク通信を発生させません。

```bash
python -m normative_ai.llm_client
```

# 9. 異常系とモックテスト

今回の追加テストには次のケースを含めています。

| ケース | 期待される動作 |
| --- | --- |
| 理想集合の要素を提案 | 指定の意味条件で評価 |
| 非理想的な結果を提案 | 強い許可が成立しない |
| 未知の結果ラベル | ValueError |
| permitted属性の偽装 | ValidationError |
| 解析済み応答がない | ValueError |
| 応答が未完了 | ValueError |
| 模擬SDK応答 | アダプターと評価器の連携を確認 |

```bash
python -m pytest -q quality_tests/test_llm_client.py
```

Python 3.13.5、Pydantic 2.13.5、pytest 9.0.2の検証環境で、上記の7件すべてが成功しました。

Day 06〜09の機械学習関連テスト4件と合わせて、追加の11件が成功しています。実際のSDK通信、サービス側のスキーマ受理、利用モデルの性能はまだ検証していません。

# 10. 安全性と研究上の限界

現在の設計では既知のラベルに対する形式的な評価が可能です。しかし、LLMが本来は許容されない操作を許容されるラベルとして提出した場合、スキーマ検証や形式的推論だけではその不一致を検出できません。

したがって、今後は自然言語からのグラウンディング、信頼されたツール引数の検証、権限管理、人間による承認、実行直前の再評価などが必要です。

また、Day 01のOWPは強い許可を扱う限定的なモデルであり、非許可と禁止を同一視していません。この評価結果をそのまま実務上のアクセス制御に使用することも適切ではありません。

# おわりに

Day 06〜10では機械学習の基礎からLLMアプリケーションの入力境界までを扱いました。今回、候補生成器と明示的な規範評価器の接続をコードとして構築できました。

次回はTool Callingを扱い、言語モデルからの提案と、アプリケーションが実際に許可された操作を実行することの違いを検討します。

本記事とコードはChatGPTの開発支援を受けて作成し、ローカルのモックテストを実施しました。実際のAPI通信は読者自身の環境での追加検証が必要です。

# 参考資料

- [OpenAI: Structured Outputs](https://platform.openai.com/docs/guides/structured-outputs)
- [OpenAI: API Reference](https://platform.openai.com/docs/api-reference/responses)
- [Pydantic: Models](https://docs.pydantic.dev/latest/concepts/models/)
