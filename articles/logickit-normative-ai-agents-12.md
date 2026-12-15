---
title: "RAGによる外部知識を利用したAIエージェント：規範文書の検索と根拠管理"
emoji: "📚"
type: "tech"
topics: ["python","rag","llm","aiagent","search"]
published: true
---

# はじめに

LogicKitの第12回です。前回はTool Callingを通じて、候補生成と規範評価を区別する設計を導入しました。今回は、エージェントが外部の文書を検索し、その内容を生成時の文脈として利用するRAG（Retrieval-Augmented Generation）を扱います。

規範的AIエージェントにおいて、与えられた規範を評価することと、判断に関係する規範を探すことは異なります。後者には情報検索の技術が必要です。

今回は人工的な規範文書を対象とし、検索処理とプロンプトに渡すコンテキストの構築を実装します。実際のLLMによる回答生成や文書データベースへの接続は行いません。

実装：[normative_ai/retrieval.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/retrieval.py)

# 1. RAGとは何か

LLMは学習時に得た情報をパラメータに反映しています。しかし特定の企業規程や最新の業務マニュアルを正確に保持しているとは限りません。

RAGは、外部の知識源から関連する情報を取得し、その内容を生成処理の入力に組み込む方法です。

```mermaid
flowchart LR
    Q[問い合わせ] --> S[検索器]
    D[文書集合] --> S
    S --> C[取得した文脈]
    Q --> G[生成器]
    C --> G
    G --> A[回答候補]
```

検索器は問い合わせに関係する文書を選び、生成器はその文書を参考に応答します。RAGは特定のベクトルデータベースや製品を指す名称ではなく、検索と生成を組み合わせるアーキテクチャ上の考え方です。

# 2. 検索による知識の取得と論理的推論

規範論理の意味論では、理想集合などの構造があらかじめ与えられます。一方、実際の業務では、どの規則が現在の状況に適用されるかを調査する必要があります。

例えば、外部への報告書送付を検討するときには、情報管理規程、承認手続、データ分類、契約などが関係する可能性があります。

検索によって関連する条項を取得することはできますが、それだけで適用規範が確定するわけではありません。文書の版、適用範囲、権限、例外、他の規程との優先関係などを検討しなければならないからです。

本プロジェクトでは検索した文書を参考情報とし、信頼された有限モデルの理想集合を自動的に書き換えない設計にします。

# 3. 検索手法の比較

| 手法 | 概要 | 特徴 |
| --- | --- | --- |
| 単語一致 | 共通する語の数などを比較 | 単純で説明しやすい |
| TF-IDF | 文書集合での語の希少性を考慮 | 語彙の重要度を反映 |
| BM25 | 語頻度・文書長などを考慮 | 実用的な語彙検索 |
| Dense Retrieval | 埋め込みベクトルを比較 | 表現の違いを吸収し得る |
| Hybrid Retrieval | 複数の検索手法を統合 | 相補的な情報を利用 |

今回は検索処理の基礎を明示するため、共通語の数を数える単純な語彙検索を採用します。BM25、埋め込みモデル、ベクトルデータベースは使用しません。

# 4. 人工文書の設計

検索結果がどの文書に由来するかを追跡できるように、各文書断片に識別子を付与します。

```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Passage:
    id: str
    text: str

CORPUS = (
    Passage("P1", "Internal review of synthetic records is permitted."),
    Passage("P2", "Redact customer identifiers before external reporting."),
    Passage("P3", "Raw external transfer of customer records is not permitted."),
)
```

これらは教育目的で作成した英語の人工文書であり、法令や実在する企業の規程ではありません。今回は文書単位を短く固定しています。実用システムでは長文を適切な断片へ分割し、文書名・条項番号・版・適用範囲などのメタデータを付与する必要があります。

# 5. 語彙検索の実装

問い合わせqと文書dから抽出した語の集合をそれぞれT(q)、T(d)とします。今回は次のスコアを用います。

$$
s(q,d)=|T(q)\cap T(d)|
$$

この値は共通語の種類数であって、同じ語が何回出現したかは考慮しません。

```python
import re

def terms(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))

def retrieve(query: str, passages=CORPUS, k: int = 2):
    if k < 1:
        raise ValueError("k must be positive")
    q = terms(query)
    ranked = sorted(
        passages,
        key=lambda p: (-len(q & terms(p.text)), p.id),
    )
    return [p for p in ranked if q & terms(p.text)][:k]
```

スコアの降順に並べ、同点の場合はIDで順序を固定します。共通語が一つもない文書は返しません。ここでは全ての文書を走査するので、大規模データを対象とする効率的な索引構造ではありません。

また、正規表現は英数字のみを抽出するため、日本語の問い合わせをそのまま適切に処理することはできません。日本語対応には別のトークナイザーや検索方式を選ぶ必要があります。

# 6. 検索結果の検証

```python
from normative_ai.retrieval import retrieve

for p in retrieve("customer identifiers"):
    print(p.id, p.text)
```

結果：

```text
P2 Redact customer identifiers before external reporting.
P3 Raw external transfer of customer records is not permitted.
```

P2はcustomerとidentifiersの二語が一致し、P3はcustomerが一致するため、この順番になります。P1には一致する語がありません。

別の問い合わせでは結果が得られません。

```python
print(retrieve("astronomy"))
# []
```

空の検索結果を扱うことは重要です。関連文書が取得できなかったことを、規範が存在しないことや、すべての行為が許可されることと混同してはいけません。

# 7. 取得した文脈を構造化する

Day 10で導入した生成器に情報を渡すため、検索結果と文書IDをJSONとしてまとめます。

```python
import json

def context_json(query: str) -> str:
    hits = retrieve(query)
    return json.dumps({
        "query": query,
        "untrusted_context": [
            {"id": p.id, "text": p.text}
            for p in hits
        ],
    })
```

untrusted_contextという名称は、取得したテキストがアプリケーションに対する権限を持つ命令ではないことを明示するためです。名前を付けるだけでプロンプトインジェクションを防止できるわけではありませんが、データと制御の責務を区別する設計に役立ちます。

生成器へ渡す場合は、既存のGeneratorインターフェースを再利用できます。次は外部通信をしない接続例です。

```python
from normative_ai.llm_client import assess_request
from normative_ai.agent import OWPEvaluator
from normative_ai.core import FiniteModel
from normative_ai.retrieval import context_json

class FakeGenerator:
    def generate(self, request, allowed_labels):
        # 実際にはrequestに検索文脈が含まれる。
        # このfixtureは文脈を推論せず固定候補を返す。
        return '{"name":"redacted report","outcomes":["redact"]}'

model = FiniteModel(
    frozenset({"review", "redact", "raw_send"}),
    frozenset({"review", "redact"}),
)
result = assess_request(
    context_json("customer identifiers"),
    FakeGenerator(),
    OWPEvaluator(model),
)
print(result.model_dump())
```

この例は文脈を含む要求から候補評価へ接続するインターフェースを示しています。固定の模擬生成器なので、取得文書が回答品質を改善するかどうかは測定していません。

# 8. RAGとプロンプトインジェクション

検索で得た文書には誤った情報や、LLMの振る舞いを変更しようとする文字列が含まれることがあります。外部文書をそのまま信頼されたシステム命令として扱うべきではありません。

本プロジェクトでは次の分離を維持します。

| 情報 | 扱い |
| --- | --- |
| ユーザー要求 | 候補生成への入力 |
| 検索された文書 | 出典付きの参考データ |
| 理想集合 | 信頼されたアプリケーション側の設定 |
| 規範評価結果 | 既存の評価器が計算する出力 |

将来、規範文書から形式的な規則を抽出する場合にも、抽出結果の検証と承認を行った後にモデルを更新する仕組みが必要です。

# 9. 検索と生成の評価

検索品質を測定する指標としてPrecision@kやRecall@kがあります。関連文書の集合をR、上位k件の取得集合をSとすると、例えば次のように定義できます。

$$
\mathrm{Precision@k}=\frac{|S\cap R|}{k},\qquad
\mathrm{Recall@k}=\frac{|S\cap R|}{|R|}
$$

後者はRが非空の場合に定義します。今回の小規模な人工文書では、関連文書の正解集合を体系的に作成していないので、これらの指標による比較実験は未実施です。

生成側では、出典への忠実性、出典の正確性、回答の有用性、規範評価器に渡すラベルの正確性などが別途必要です。

# 10. テストと限界

```bash
python -m pytest -q quality_tests/test_phase3.py -k 'retrieval or context'
```

ローカルの再構成環境では、検索順位・空結果・出典IDを含む文脈の構築を確認する2件のテストが成功しました。MCPに公開予定の検索関数も同じコンテキストを返すことを確認しています。

次回は取得情報や規範評価の結果を状態として管理し、LangGraphによる条件分岐へ接続する方法を扱います。

記事とコードはChatGPTの開発支援を受けて作成しました。今回検証したのは検索と文脈生成であり、LLMを用いたRAGの性能や実際の規程に対する適合性は検証していません。

# 参考資料

- Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. *Advances in Neural Information Processing Systems*, 33. [arXiv:2005.11401](https://arxiv.org/abs/2005.11401)
- Manning, C. D., Raghavan, P., & Schütze, H. (2008). *Introduction to Information Retrieval*. Cambridge University Press.
