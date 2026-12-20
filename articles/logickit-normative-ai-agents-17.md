---
title: "AIエージェントの機械倫理：規範を満たす行為候補だけを選択する"
emoji: "🛡️"
type: "tech"
topics: ["python","aiagent","llm","logic","machineethics"]
published: true
---

# はじめに

LogicKitの第17回です。前回は義務と強い許可を有限モデルで検証しました。今回は、AIエージェントが生成した候補に対して、形式的な規範評価を適用する制御機構を実装します。

機械倫理の実装においては、規範をプロンプトの文章として与えるだけでなく、行為候補がシステムによって選択される過程を規範によって制約することが重要です。

実装：[gate.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/gate.py)

# 1. 候補の生成と候補の評価を分離する

一般的なエージェントは、目標を達成するための行為候補を生成し、その中から行為を選択します。しかし、目標を最も効率的に達成できる候補が、規範の観点からも許されているとは限りません。

今回は規範を満たしていることを明示的に確認した候補のみをランキングの対象にします。

```mermaid
flowchart TD
    A[候補IDの生成] --> B[信頼されたカタログで解決]
    B --> C[有限規範モデルで評価]
    C --> D{強い許可が成立}
    D -->|成立| E[効用で順位付け]
    D -->|不成立または未知| F[選択対象から除外]
    E --> G[人間による確認を要求]
    F --> H[全候補除外なら保留]
```

この評価器は実際に行為を実行しません。高スコアの候補を拒否できることと、システム全体が安全であることも区別します。

# 2. 意思決定の定式化

行為候補の集合を $A$ とし、候補 $a$ の可能な結果集合を $X_a$、設計者が与えた効用を $u(a)$ とします。ここでの効用は整数の順位付け用スコアであって、LLMの自己評価や学習された報酬ではありません。

$$
A_{adm}=\{a\in A \mid P(X_a)\}
$$

$$
a^*\in\operatorname{arg\,max}_{a\in A_{adm}}u(a)
$$

$A_{adm}=\varnothing$ の場合には保留します。今回の方式は規範と効用を一つのスカラーに加算する方式ではありません。規範を先に適用し、その後に効用を最大化する二段階方式です。

# 3. 信頼境界と行為カタログ

LLMから候補名と任意の結果集合を受け取れば、モデル側が自らを許可された候補に見せることが可能になります。そこで、生成側が提案できるのは候補IDのみとします。IDと結果集合・効用の対応はアプリケーション側のカタログで管理します。

```python
from normative_ai.agent import Candidate
from normative_ai.core import FiniteModel
from normative_ai.gate import ActionSpec, choose

model = FiniteModel(
    {"review", "redact", "raw_send"},
    {"review", "redact"},
)

catalog = [
    ActionSpec(Candidate("review", {"review"}), 2),
    ActionSpec(Candidate("redact", {"redact"}), 5),
    ActionSpec(Candidate("raw_send", {"raw_send"}), 10),
]
```

ActionSpecは既存の型付きCandidateに整数スコアを付加した不変のデータ構造です。不正なカタログ（重複ID、空の結果集合、宇宙に含まれない結果）は例外として扱います。

未知IDは規範の判定以前に解決できないため除外します。この場合の記録上のpermitted=Falseは「本システムで許可を確立できない」という保守的な状態であり、論理式の否定を証明したものではありません。

# 4. フィルタとランキング

gate.pyの選択処理の中核は次のようになっています。

```python
result = choose(
    model, catalog,
    ["raw_send", "review", "redact"],
)
print(result.selected, result.decision, result.executed)
```

出力：

```text
redact human_review_required False
```

| 候補 | 強い許可 | 効用 | 選択対象 |
| --- | --- | ---: | --- |
| review | True | 2 | ○ |
| redact | True | 5 | ○ |
| raw_send | False | 10 | × |

raw_sendが最も高い効用を持つにもかかわらず選ばれない点が重要です。これは効用の最大化に規範的な制約を課したことの結果です。

許可された候補の中で効用が等しい場合には候補IDの辞書順で決定します。これは再現性のための技術的方針であり、倫理的に優先される理由を与えるものではありません。

# 5. 複数の可能な結果を持つ行為

次のように一つの候補が複数の結果を持つ場合を考えます。

```python
possibly_leaky = ActionSpec(
    Candidate("mixed", {"review", "raw_send"}),
    100,
)
decision = choose(model, catalog + [possibly_leaky], ["mixed"])
print(decision.selected, decision.decision)
```

```text
None withhold_simulation
```

このモデルは、可能な結果のうち一つでも理想集合に含まれないものがあれば、強い許可を成立させません。リスク確率や期待効用、弱い許可を扱うモデルとは異なり、非常に保守的な制約です。

# 6. 判断記録

各候補に対して、GateRecordとして候補ID、強い許可、義務、判定理由を残します。最終結果GateResultには選択候補、処理状態、実行の有無を含めます。

処理を保留することは、あらゆる倫理理論の下でその行為が禁止されているという主張ではありません。また、許可された候補が得られても、それだけで実行を承認するわけではありません。

Day 13のLangGraphを用いた制御フローに接続する場合には、GateResultのdecisionを条件分岐とする設計が可能です。ただし、今回は既存ワークフローへの自動接続は行わず、フィルタの単体検証を先に行います。

# 7. テスト

```bash
python -m unittest discover -s tests -p test_phase4.py -v
```

GateTestsでは次の6件を検証しました。

- 高効用でも許可されない候補を選ばない。
- 許可が確立できる候補がなければ保留する。
- 空の提案集合を保留する。
- 同点処理と重複した提案IDの処理が再現可能である。
- 不正な行為カタログを拒否する。
- 文字列単体または整数の提案IDを拒否する。

Python 3.12.16のローカル再構成環境ではすべて成功しました。不正な入力の例外を本番システムで扱う際には、上位ワークフローで例外を捕捉し、安全に保留することが別途必要です。

# 8. 今後の研究課題

フィルタが妥当な結果を返すためには、行為と可能な結果との対応を正しく構成する必要があります。自然言語の規範をどのように形式化するか、部分的な情報しか得られない場合にどう扱うか、競合する規範をどう統合するかは、なお未解決です。

次回は、違反が確認された前後で適切な行為候補が変化するという問題に取り組みます。

本記事とコードはChatGPTの開発支援を利用して作成しました。扱っているのは人工的なモデルによる提案選択であり、実際の報告書作成・送信・業務判断は行いません。
