---
title: "規範的AIエージェントの統合アーキテクチャ：生成と推論を分離する"
emoji: "🏗️"
type: "tech"
topics: ["python","aiagent","llm","architecture","machineethics"]
published: true
---

# はじめに

LogicKitの第21回です。これまで、Pythonの開発環境、機械学習とLLM、エージェント間通信、義務論理、規範の更新、形式的論証、戦略的合理性を段階的に扱ってきました。今回から最終段階であるPhase 5へ進みます。

本プロジェクトの研究課題は、LLMの推論や行為の提案に対して、明示的に検証できる規範的推論の層をどのように設けることができるかというものです。まずはローカルで動作する最小限の統合アーキテクチャを構築します。

実装：[integrated.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/integrated.py)

# 1. 生成することと許可すること

LLMは自然言語の要求に基づいて候補を生成できます。しかし生成された候補が正しいことや、倫理的に許容できることは、候補の生成自体からは導かれません。

そのため、本プロジェクトでは以下の役割を分離します。

| 層 | 責務 |
| --- | --- |
| Proposal | 行為候補IDを提案する |
| Validation | 入力形式とサイズを検査する |
| Catalog | 候補IDから信頼された結果集合・効用を得る |
| Normative reasoning | 強い許可と義務を判定する |
| Selection | 許可が成立した候補から選択する |
| Audit | 判断根拠と規範状態を記録する |
| Review | 最新状態で再確認する（実行権限は与えない） |

提案側は非信頼境界にあるものとして設計します。今回は実際のLLMを呼び出さず、その出力を模したJSONを入力します。

```mermaid
flowchart TD
    A[候補IDのJSON] --> B[入力検証]
    B --> C[信頼された行為カタログ]
    D[規範状態と履歴] --> E[OWP評価]
    C --> E
    E --> F[許可候補のみ順位付け]
    F --> G[構造化判断記録]
    G --> H{現在の規範状態と一致}
    H -->|一致| I[レビュー要求または保留]
    H -->|不一致| J[再評価要求]
```

どの経路にも外部ツールの実行や実際の送信処理はありません。

# 2. 信頼境界を定義する

Day 17では、行為候補の名前と可能な結果の対応をカタログで管理しました。例えば、匿名化を意味するredactというIDには、あらかじめ定義された結果集合と整数効用が対応します。

```python
from normative_ai.agent import Candidate
from normative_ai.gate import ActionSpec

spec = ActionSpec(Candidate("redact", {"redact"}), 5)
```

今回の提案側に許可する入力は、次の形式のみです。

```json
{"actions": ["raw_send", "redact", "review"]}
```

提案側から結果集合、効用、理想集合、許可判定を指定することはできません。LLMが自らの提案に対してpermitted=trueという値を設定しても、その値がそのまま利用されることはありません。

これは構造化出力のスキーマ検証と、規範判断の信頼境界を別々に考える設計です。

# 3. JSONの検証

```python
from normative_ai.integrated import parse_proposals

raw = '{"actions":["review","raw_send"]}'
print(parse_proposals(raw))
```

```text
('review', 'raw_send')
```

実装ではJSONのルートをオブジェクトとし、actionsというフィールドだけを認めます。値は最大32個の空でない文字列からなるリストであり、各IDは80文字以内、入力全体は4096文字以内です。重複JSONキーも拒否します。

未知のIDはJSONの構文としては有効ですが、カタログに登録されていないため、次の規範評価段階で選択対象から除外されます。

この検証はすべてのセキュリティ上の問題を解消するものではありません。例外処理、認証、アクセス制御、ネットワーク上のリクエスト制限などは実運用に向けて別途必要となります。

# 4. 規範評価と候補選択

世界の有限集合Wと理想集合I、行為候補aの可能な結果集合X(a)を用います。強い許可は次の条件で成立します。

$$
P(X(a))\iff \varnothing\ne X(a)\subseteq I
$$

選択可能な候補は提案集合Aのうち、この条件を満たすものだけです。その中で信頼された整数効用uを最大化します。

$$
A_{adm}=\{a\in A\mid P(X(a))\}
$$

$$
a^*\in\operatorname{arg\,max}_{a\in A_{adm}}u(a)
$$

同点の場合はIDの辞書順を採用します。許可候補が存在しなければ保留します。

Day 16・17の実装を再利用しているので、この統合によって新しい義務論理の意味論が追加されたわけではありません。

# 5. 規範状態と判断記録

```python
from normative_ai.integrated import assess
from normative_ai.norm_update import PolicyState

state = PolicyState()
audit = assess(state, '{"actions":["raw_send","redact","invented"]}')

print(audit.selected)
print(audit.decision)
print(audit.executed)
print(audit.to_json())
```

主要な出力：

```text
redact
human_review_required
False
```

判断記録Auditは、次のデータを持ちます。

- スキーマ版、規範状態、リビジョン、更新の履歴。
- 現在の理想集合と入力された候補ID。
- 各候補の結果集合、効用、強い許可、義務、判定理由。
- 選択された候補と最終判断。
- 判断手続に対応した定型説明とexecutedフラグ。

未知IDの結果集合や効用にはNoneを記録します。評価不能な候補について、禁止を証明したと主張しない設計です。

# 6. 動的な規範状態への接続

Day 18で実装した状態遷移を統合アーキテクチャから利用します。

```python
from normative_ai.norm_update import Event, advance
from normative_ai.integrated import check_for_review

incident = advance(state, Event.CONFIRMED_DISCLOSURE, 0)
print(check_for_review(incident, audit))
```

```text
stale_reassessment_required
```

違反が確認される前の評価を、そのまま違反後の状態で利用しないようにします。リビジョン、フェーズ、履歴、理想集合を比較し、一致した場合でも判断記録を再計算して照合します。

ただし、この照合は同じプロセスの信頼された状態に基づく再計算です。電子署名、改ざん防止付きの永続ログ、分散トランザクション、実際の人間による承認処理は実装していません。

# 7. 実装の範囲と検証

```bash
python -m examples.phase5_demo
python -m unittest discover -s tests -p test_phase5.py -v
```

Day 21〜25で追加した21件のテストは、Python 3.12.16のローカル再構成環境ですべて成功しました。入力検証、通常状態とインシデント状態の選択、古い判断の拒否、記録の一致判定、後述する合成比較実験を検証しています。

現在の統合PoCは標準ライブラリだけで動きます。LangGraph、MCP、A2Aによる先行例は独立した技術検証として保持し、今回は直接接続しません。形式的論証とゲーム理論についても、独立した分析モジュールとして扱います。

# おわりに

規範的AIエージェントの設計には、生成能力そのものを高めるという問題と、生成された候補を評価する規則を適切に構成するという問題があります。今回実装したのは後者を切り出した有限モデルに基づく判断パイプラインです。

次回は、規範評価の層を備える場合と備えない場合の違いを、人工的な提案データによって比較します。

本記事・コードはChatGPTの開発支援を利用して作成しました。実際のLLM性能や実世界での安全性を検証したものではありません。
