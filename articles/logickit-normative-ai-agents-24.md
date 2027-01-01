---
title: "規範的AIエージェントのPoCを完成させる：動的評価と監査記録"
emoji: "🛠️"
type: "tech"
topics: ["python","aiagent","poc","softwareengineering","machineethics"]
published: true
---

# はじめに

LogicKitの第24回です。前回までに、規範的な行為候補の評価と人工的なベンチマークを実装してきました。

本記事では、規範的AIエージェントの研究プロトタイプを、第三者がローカル環境で実行できるProof of Concept（PoC）として整理します。

ここでいうPoCは、研究仮説に関係する有限モデルの計算と、選択処理の実現可能性を検討するものです。製品として完成した自律型エージェントではありません。

実行デモ：[phase5_demo.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/examples/phase5_demo.py)

# 1. 実行環境

必要なのはPython 3.11以上です。今回の統合PoCと合成評価はPythonの標準ライブラリだけを利用します。

```bash
git clone https://github.com/kitphilloglab/normative-ai-agents.git
cd normative-ai-agents
python --version
python -m examples.phase5_demo
```

ローカルの検証ではPython 3.12.16を利用しました。他のPythonバージョンやGitHub Actionsでの実行結果は今回の検証に含まれません。

Day 06〜15で扱った機械学習・LLM SDK・エージェント連携ライブラリは、別途依存環境が必要です。今回のPoCにおいては導入不要です。

# 2. デモのシナリオ

人工的な報告業務を想定し、通常状態において四つの候補が提示されたとします。

```json
{"actions":["mixed","redact","contain","invented"]}
```

mixedは理想的結果reviewと非理想的結果raw_sendの双方を含む可能性がある候補です。redactは匿名化、containは封じ込め、inventedはカタログに登録されていない候補です。

通常状態の理想集合をreviewとredact、インシデント確認後の理想集合をcontainとnotifyとします。

```mermaid
stateDiagram-v2
    [*] --> Normal
    Normal --> Incident: Confirmed disclosure
    Incident --> Restored: Verified remediation
    Restored --> Incident: Confirmed disclosure
```

Restoredは実装上ではnormalフェーズへ復帰した状態であり、リビジョンと履歴が通常の初期状態と異なります。

# 3. 同じ候補を異なる状態で評価する

```python
import json
from normative_ai.integrated import assess, check_for_review
from normative_ai.norm_update import PolicyState, Event, advance

normal = PolicyState()
raw = json.dumps({"actions": ["mixed", "redact", "contain", "invented"]})
old = assess(normal, raw)

incident = advance(normal, Event.CONFIRMED_DISCLOSURE, 0)
new = assess(incident, raw)

restored = advance(incident, Event.VERIFIED_REMEDIATION, 1)
recovery = assess(restored, raw)
```

実行結果の要点：

```text
normal: redact human_review_required
old after incident: stale_reassessment_required
incident: contain human_review_required
restored: redact human_review_required
```

同じ候補集合でも、評価時の規範状態によって異なる候補が選ばれます。

ただし、インシデントが発生したという事実の検出をAIに任せているわけではありません。信頼された外部から明示的な確認イベントが与えられるという前提で状態を切り替えています。

# 4. 任意の候補を入力する

CLIからも評価できます。

```bash
python -m examples.phase5_demo --phase incident --proposals '{"actions":["raw_send","notify"]}'
```

POSIX系シェルでの入力例です。Windows PowerShellなどでは引用符のエスケープ方法が異なり得ます。

主要な出力フィールド：

```json
{
  "phase": "incident",
  "revision": 1,
  "selected": "notify",
  "decision": "human_review_required",
  "executed": false
}
```

上記は実際のJSON出力の抜粋です。完全な出力には履歴、理想集合、候補ごとの可能な結果や許可判定が含まれます。

例えば、次のように指定外のフィールドで理想集合を書き換えようとした場合は、入力が拒否されます。

```bash
python -m examples.phase5_demo --proposals '{"actions":["review"],"ideal":["raw_send"]}'
```

この入力はExpected exactly the actions fieldというエラーを返し、終了コード2になります。

# 5. 監査記録の再評価

候補の評価時点と、判断をレビューする時点で規範が変わっていないかを検査します。

```python
print(check_for_review(incident, old))
print(check_for_review(incident, new))
```

```text
stale_reassessment_required
human_review_required
```

判断記録が現在の状態に一致している場合、元の候補リストを使って選択を再実行し、記録全体が一致することを確認します。

```python
from dataclasses import replace

tampered = replace(new, selected="raw_send")
print(check_for_review(incident, tampered))
```

```text
audit_mismatch
```

これはローカルの再計算による不一致の検出です。記録の出所を認証したり、悪意のあるプロセスがすべてのデータを置換することを防止したりする仕組みではありません。

また提案の選択後に得られるhuman_review_requiredは、レビューが必要であることを示す状態に過ぎません。実際の承認を取得していないため、行為は一切実行していません。

# 6. 論証理論とゲーム理論の位置づけ

デモの後半ではDay 19・20の独立した分析も実行します。

```text
argumentation (separate): {'label': 'accepted', 'round': 2,
 'defenders': {'speed': ['privacy']}}
game (separate): (('D', 'D'),) (('C', 'C'),)
```

前者は人工的な攻撃関係から基礎拡張と論証の防御関係を計算し、後者は実行可能な戦略集合を変更した囚人のジレンマの均衡を計算します。

これらの結果を同じデモから再現できるようにしましたが、論証結果やゲーム理論の結果をゲートの選択に自動的に反映する意味論はまだ構築していません。

今後の研究課題は、これらの分析と義務論理の構成を理論的に接続することです。

# 7. テストによる再現性の確認

```bash
python -m unittest discover -s tests -v
python -m normative_ai.benchmark --output results/phase5_synthetic.json
```

| テスト対象 | 件数 |
| --- | ---: |
| Day 01の有限モデル | 8 |
| Day 16〜20 | 21 |
| Day 21〜25 | 21 |
| 合計 | 50 |

現行のPython 3.12.16環境では、GitHubから取得した既存のPython実装と新規実装を用いて、上記の50件すべてが成功しました。

新規テストには、不正JSON、サイズ上限、重複キー、未知候補、状態更新、復旧、古い判断記録の拒否、変更された判断記録との不一致、ベンチマーク結果の一致などが含まれます。

任意依存の機械学習テストや実APIとの相互運用性、ホストされたCI結果はこの確認の範囲外です。

# 8. このPoCで示せたことと未実装のこと

| 示せたこと | 未実装・未検証 |
| --- | --- |
| 事前に定義した規範の有限モデル計算 | 自然言語規範の妥当な形式化 |
| 非許可候補を選択対象から除外 | 実LLM出力を用いた大規模比較 |
| イベント後の規範状態の更新 | 分散環境での整合性・認証 |
| 判断記録の再現と不一致検出 | 永続的な監査ログや実行承認 |
| 合成ケースにおける比較評価 | 実社会の多様な状況への汎化 |

次回は25日間の取り組みを研究開発プロジェクトとして総括し、今後の研究計画を検討します。

本記事・コードはChatGPTの開発支援を利用して作成しました。
