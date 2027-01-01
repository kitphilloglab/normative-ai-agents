---
title: "動的な機械倫理：義務違反後の規範状態をPythonで更新する"
emoji: "🔄"
type: "tech"
topics: ["python","aiagent","logic","statemachine","machineethics"]
published: true
---

# はじめに

LogicKitの第18回です。Day 16・17では、ある時点で与えられた規範に基づく判断を扱いました。しかしエージェントが置かれる状況は変化します。特に、ある規範に違反した場合に、違反後の状況に適した行為を要求する規範をどのように扱うべきでしょうか。

本記事では、違反の確認を受けて理想集合を更新する状態機械を実装します。動的認識論理から問題意識を得ていますが、完全な動的認識論理のモデル検査器ではありません。

実装：[norm_update.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/norm_update.py)

# 1. 義務違反後の義務

規範的推論には、一次的な義務に反する状況が生じた場合に二次的な義務が発生するという問題があります。これは一般にcontrary-to-duty（CTD）に関わる問題です。

人工的な例として、適切に処理された報告のみを許容する通常状態と、情報の不適切な開示が実際に確認されたインシデント状態を考えます。

| 状況 | 理想結果の候補 |
| --- | --- |
| 通常 | review、redact |
| 確認済みインシデント | contain、notify |

通常状態では報告に向けた確認や匿名化が選択肢となります。ここでのインシデント状態では、封じ込め又は通知を理想結果と仮定します。

現実の情報セキュリティ対応では複数の手続の同時実施が必要な場合があります。この例の各ラベルは相互排他的な抽象結果であり、実際の法令遵守やインシデント対応手順を示すものではありません。

# 2. 動的認識論理との区別

動的認識論理（Dynamic Epistemic Logic, DEL）は、情報伝達などの操作によって複数の主体の知識・信念に関するモデルがどのように変化するかを扱います。例えば公開告知論理では、真である告知によってその告知内容と両立しない世界を除くというモデル更新を考えます。

一方、今回は状態更新に基づく理想集合の変化をプログラムすることに焦点を当てます。知識の到達可能関係、イベントモデル、積更新、モーダル式は実装していません。認識的更新と規範的更新を同一視することもできません。

# 3. 規範状態の定義

状態を $(s,r,H)$ とします。$s$ はフェーズ、$r$ はリビジョン番号、$H$ は信頼されたイベントの履歴です。

```python
from normative_ai.norm_update import PolicyState, Event, advance

state = PolicyState()
print(state.phase.value, state.revision)
print(sorted(state.model.ideal))
```

```text
normal 0
['redact', 'review']
```

各状態のモデルは、共通する宇宙Wと、その状態に対応する理想集合Iから構成します。状態そのものはfrozen dataclassで表現し、更新時に新しい状態を作ることで以前の状態を参照できるようにします。

# 4. 状態遷移を設計する

```mermaid
stateDiagram-v2
    [*] --> Normal
    Normal --> Incident: confirmed_disclosure
    Incident --> Normal: verified_remediation
```

| 現在状態 | イベント | 次状態 |
| --- | --- | --- |
| normal | confirmed_disclosure | incident |
| incident | verified_remediation | normal |
| normal | verified_remediation | エラー |
| incident | confirmed_disclosure | エラー |

本実装でいうconfirmed_disclosureとは、信頼された外部の確認によってインシデントが成立したという明示的な入力です。

強い許可が成立しないことや、LLMの推測だけから違反があったと推論してはいけません。違反が確認されたというイベントと、ある提案が許可されなかったという判定は別のものです。

# 5. 義務の変化を計算する

```python
incident = advance(
    state, Event.CONFIRMED_DISCLOSURE,
    expected_revision=state.revision,
)

print(incident.phase.value, incident.revision)
print(sorted(incident.model.ideal))
print(incident.model.obligatory({"contain", "notify"}))
print(incident.model.permitted({"redact"}))
print(state.model.permitted({"redact"}))
```

```text
incident 1
['contain', 'notify']
True
False
True
```

状態が変わる前にはredactは強く許可されていましたが、更新後の理想集合では強く許可されません。またcontainまたはnotifyという外延全体が義務になります。

現実のCTD義務として「containとnotifyの両方」を表現するには、両方を行った結果を持つ世界を定義するなど、より豊かな時間・行為モデルが必要です。

# 6. 古い状態に基づく判断を防ぐ

候補生成の途中で規範が更新された場合、古い状態に基づく判断をそのまま採用すると問題が生じることがあります。そこでadvance関数はexpected_revisionを検査し、古い番号を用いた更新を拒否します。

```python
try:
    advance(incident, Event.VERIFIED_REMEDIATION, 0)
except ValueError as exc:
    print(exc)
```

```text
Stale policy revision
```

これはプロセス内のプリミティブなバージョンチェックです。データベース上のアトミックな更新や分散システムの並行制御を保証しているわけではありません。将来のエージェント統合では、候補評価時点と承認時点のリビジョン一致も確認する必要があります。

正しい順序で復旧が確認された場合には、次のように状態を更新できます。

```python
restored = advance(
    incident, Event.VERIFIED_REMEDIATION,
    expected_revision=incident.revision,
)
print(restored.phase.value, restored.revision)
print([event.value for event in restored.history])
```

```text
normal 2
['confirmed_disclosure', 'verified_remediation']
```

通常状態へ戻っても、インシデントの履歴は消えません。

# 7. 検証結果

```bash
python -m unittest discover -s tests -p test_phase4.py -v
python -m examples.phase4_demo
```

状態更新の単体テスト3件（正常な遷移と復旧、古いリビジョンの拒否、不正なイベントの拒否）がローカル再構成環境で成功しました。

# 8. 今後の研究課題

本実装は、あらかじめ定義された二つの規範状態を切り替えるものです。規範文書から自動的に更新規則を抽出したり、条件付き義務の意味論を構成したりするものではありません。

今後は、情報変化と規範評価の変化を区別して形式化し、複数のエージェントが異なる情報を有する場合にも一貫した判断を行える仕組みを検討します。

本記事・コードの作成にはChatGPTの開発支援を利用しました。

# 参考資料

- [Dynamic Epistemic Logic](https://plato.stanford.edu/entries/dynamic-epistemic/), *Stanford Encyclopedia of Philosophy*.
