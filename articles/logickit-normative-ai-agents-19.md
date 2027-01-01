---
title: "形式的論証理論によるAIの説明：Dungの基礎拡張をPythonで計算する"
emoji: "🧩"
type: "tech"
topics: ["python","logic","aiagent","argumentation","explainableai"]
published: true
---

# はじめに

LogicKitの第19回です。AIエージェントに規範評価を組み込むとき、なぜその候補が許容されたのか、あるいはなぜ選択されなかったのかを示すことが重要になります。

LLMによる自然言語の説明は、必ずしも判断が行われた実際の計算に対応しているとは限りません。今回はDungの抽象論証枠組み（Abstract Argumentation Framework, AF）を用い、明示された論証関係から採用できる理由を計算します。

実装：[argumentation.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/argumentation.py)

# 1. 抽象論証枠組み

有限の論証集合をA、論証間の攻撃関係をRとし、枠組みを次のように表します。

$$
AF=(A,R),\qquad R\subseteq A\times A
$$

$(a,b)\in R$ は、論証aが論証bを攻撃することを表します。論証の内容や内部構造ではなく、論証を抽象的な要素として、その相互関係を扱うのです。

今回は架空の報告業務を考え、三つの論証を導入します。

| ID | 論証の要旨 |
| --- | --- |
| review | 開示前に内部レビューが必要だ |
| speed | 迅速さを優先してレビューを省略すべきだ |
| privacy | 迅速さだけではプライバシーの保護を省略できない |

```mermaid
flowchart LR
    P[privacy] -->|攻撃| S[speed]
    S -->|攻撃| R[review]
```

攻撃関係が成立すること自体は設計者が与えています。自然言語を読み取って攻撃を自動判定するわけではありません。

# 2. 論証の防御

論証aを集合Sが防御するとは、aを攻撃するすべての論証bに対して、Sに含まれる何らかの論証cがbを攻撃することです。

$$
F(S)=\{a\in A\mid
\forall b\in A\,(bRa\Rightarrow\exists c\in S\,cRb)\}
$$

Fは特性関数です。この有限枠組みでは、空集合から反復することで最小不動点である基礎拡張（grounded extension）を計算できます。

$$
S_0=\varnothing,\qquad S_{k+1}=F(S_k)
$$

攻撃する論証が存在しなければ、その論証は第1ラウンドで受容されます。それによって防御された別の論証が次のラウンドで受容されることがあります。

# 3. Pythonでの実装

```python
from normative_ai.argumentation import Framework

frame = Framework(
    {"review", "speed", "privacy"},
    {("speed", "review"), ("privacy", "speed")},
)

labels = frame.grounded()
print(sorted(labels.accepted))
print(sorted(labels.rejected))
print(sorted(labels.undecided))
```

出力：

```text
['privacy', 'review']
['speed']
[]
```

内部では各論証の攻撃者を事前に計算し、受容集合が攻撃する論証の集合をdefeatedとします。ある論証のすべての攻撃者がdefeatedに含まれているなら、その論証はF(S)に含まれます。

```python
defeated = frozenset(b for a, b in self.attacks if a in accepted)
nxt = frozenset(
    a for a in self.arguments
    if attackers[a] <= defeated
)
```

ここではgroundedメソッド内の主要部分を示しています。Fは単調なので、空集合からの有限反復では受容集合が減少せず、やがて停止します。

# 4. 受容の理由を追跡する

frame.explainは、単なる判定結果ではなく、どのラウンドにおいて受容されたのか、どの受容済み論証が攻撃者を攻撃したのかを返します。

```python
print(frame.explain("review"))
```

```text
{'label': 'accepted', 'round': 2,
 'defenders': {'speed': ['privacy']}}
```

| ラウンド | 新しく受容された論証 |
| --- | --- |
| 1 | privacy |
| 2 | review |

reviewへの攻撃はspeedから来ていますが、その攻撃者speedは第1ラウンドで受容されたprivacyの攻撃対象です。そのため、第2ラウンドでreviewが受容されます。

説明の自然言語化にLLMを用いる場合でも、可能な限りこのような構造化記録を参照し、存在しない論証・関係を作り出さないように設計する必要があります。

# 5. 決定不能な対立

二つの論証が相互に攻撃しており、外部からいずれかを防御する論証が存在しない場合を考えます。

```python
cycle = Framework(
    {"a", "b"},
    {("a", "b"), ("b", "a")},
)
print(sorted(cycle.grounded().undecided))
```

```text
['a', 'b']
```

基礎拡張の意味論では両者が未決定です。未決定であることと、論証が偽であることは異なります。相互攻撃の存在だけで無理に一方を採用しない点は、不確実な判断を明示的に保留する設計と相性がよいと考えられます。

# 6. 義務論理との接続

抽象論証による論証の受容と、OWPモデルによる行為の許可は異なる計算です。論証が受容されたからといって、対応する行為の強い許可が直ちに得られるわけではありません。

例えば、前回のgateで得られた判定に対して、関連する理由の対立を別のAFとして管理し、結果と説明記録を併せて表示する設計が可能です。その際には、許可判定と論証ノードの対応関係を検証できることが必要です。

本記事の実装では、AFの理由とOWPの判断結果を自動的に結び付けていません。論証の採用状況に関する計算に忠実な説明を返すことのみを検証します。

# 7. テスト

```bash
python -m unittest discover -s tests -p test_phase4.py -v
```

次の5件がPython 3.12.16のローカル再構成環境で成功しました。

- 三つの論証の連鎖と防御のラウンド。
- 相互攻撃による未決定。
- 自己攻撃する論証と孤立した論証。
- 空の論証枠組み。
- 存在しない論証を攻撃先に指定した場合の拒否。

# おわりに

この計算は、どの論証が明示されたAFで受容されるかを説明できます。しかし、論証が実際に正しいか、関係の設定が公平であるかを保証しません。また、LLM内部の意思決定を解明する手法でもありません。

本記事・コードはChatGPTの開発支援を利用して作成しました。次回は、複数のエージェントが異なる利得と行動可能性を持つ状況について検討します。

# 参考文献

- Dung, P. M. (1995). [On the acceptability of arguments and its fundamental role in nonmonotonic reasoning, logic programming and n-person games](https://doi.org/10.1016/0004-3702(94)00041-X). *Artificial Intelligence*, 77(2), 321–357.
