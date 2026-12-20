---
title: "義務論理の計算機実装：最弱許可としての義務を有限モデルで検証する"
emoji: "⚖️"
type: "tech"
topics: ["python","logic","formalmethods","aiagent","machineethics"]
published: true
---

# はじめに

LogicKitの第16回です。Day 01〜05では規範評価器の基礎を、Day 06〜10では機械学習とLLM、Day 11〜15ではAIエージェントの制御・通信・検索を扱ってきました。ここからは、それらの技術を規範論理学および機械倫理の研究に接続します。

AIがある行為を義務であると説明することと、その説明が明示的な規範モデルによって検証できることは異なります。本記事では、最弱許可としての義務（Obligation as Weakest Permission, OWP）という発想を、有限集合を用いた制限付きモデルで検証します。

実装：[model_check.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/normative_ai/model_check.py)

# 1. 許可と義務は何が違うのか

例えば、ある架空の報告業務で、内部レビューと匿名化された報告が許され、未処理の外部送信は理想的でないとします。

| 結果ラベル | 意味 |
| --- | --- |
| review | 内部レビュー |
| redact | 情報を匿名化して報告 |
| raw_send | 未処理のまま外部へ送信 |

これらは相互排他的な抽象的結果です。実際の業務に適用できる規程ではなく、あらかじめ与えた人工的なモデルです。

世界の有限集合を $W$、理想結果の空でない集合を $I \subseteq W$、命題の外延を $X \subseteq W$ とします。Day 01で導入した評価器では、強い許可と義務を次のように定義しました。

$$
P(X) \iff \varnothing \ne X \subseteq I
$$

$$
O(X) \iff X = I
$$

ここでの強い許可は、可能な結果がすべて理想集合に含まれることを要求します。結果がない空集合は、許可された選択肢として扱いません。

# 2. 最弱許可の考え方

命題の外延が大きいほど、その命題が要求する条件は弱いと考えられます。OWPの発想では、命題自身が許可され、さらに他のどの許可された命題もそれを含意するとき、その命題は最弱の許可です。

本モデルではこの条件を次のように書けます。

$$
O_{wp}(X) \iff P(X) \land \forall Y \subseteq W\,(P(Y) \to Y \subseteq X)
$$

任意の許可された $Y$ は $I$ の部分集合です。また $I$ 自身が許可されます。したがって上の条件を満たす $X$ は $I$ を包含し、許可であることから同時に $I$ に含まれます。このモデルでは結局 $X=I$ となります。

これは現在の集合モデルに対する論証です。Anglberger・Gratzl・RoyによるOWPの一般的な近傍意味論や公理体系の健全性・完全性を証明したわけではありません。

# 3. すべての命題外延を列挙する

有限モデルなので、$W$ の冪集合を列挙すればすべての外延について判定できます。

```python
from itertools import combinations
from normative_ai.core import FiniteModel

model = FiniteModel(
    {"review", "redact", "raw_send"},
    {"review", "redact"},
)
worlds = sorted(model.universe)
extensions = [
    frozenset(xs)
    for size in range(len(worlds) + 1)
    for xs in combinations(worlds, size)
]
permissions = [xs for xs in extensions if model.permitted(xs)]
obligations = [xs for xs in extensions if model.obligatory(xs)]
```

| 外延 X | P(X) | O(X) |
| --- | --- | --- |
| ∅ | False | False |
| {review} | True | False |
| {redact} | True | False |
| {raw_send} | False | False |
| {review, redact} | True | True |
| {review, raw_send} | False | False |
| {redact, raw_send} | False | False |
| W | False | False |

義務を満たす複数の結果があっても、各結果が個別に義務とは限りません。レビューまたは匿名化という選択全体が義務であり、どちらか一方を必ず選ばなければならないという意味ではありません。

# 4. 定義の同値性をテストする

直接 $X=I$ を計算する判定と、許可の集合から定義的に最弱性を調べる判定を比較します。

```python
union = frozenset().union(*permissions)
weakest = tuple(xs for xs in permissions if union <= xs)
definition_agrees = set(weakest) == set(obligations)
```

任意の許可外延が $X$ に含まれることは、それらの和集合が $X$ に含まれることと同値です。したがって各外延のすべてのペアを比較する必要はありません。

実装では、$n=|W|$ に対し $2^n$ 個の外延を列挙します。集合演算を含めて概ね $O(n2^n)$ の時間と記憶領域を要する素朴な検証器であり、12結果までに制限します。実際に義務・許可を問い合わせるだけなら、冪集合を生成せず従来のFiniteModelを使う方が効率的です。

# 5. Rossのパラドックスを検討する

通常の義務論理では、一定の条件の下で $O(p)$ から $O(p\lor q)$ が導かれます。これは義務の推論に関して直観に反する事例を生むことがあります（Rossのパラドックス）。

今回のモデルで $X=\{review,redact\}=I$、$Y=\{raw\_send\}$ とすれば、

$$
O(X)=\mathrm{True},\qquad
O(X\cup Y)=\mathrm{False}
$$

となります。許可されない結果を選択肢に加えることで、強い許可と義務が失われます。

ただし、すべての義務論理の逆説がこのモデルで解決されるわけではありません。本記事では特定の推論形式に対し、一つの明示的な反例を計算しています。理想集合が全世界と一致する場合には、この構成による反例は存在しません。

# 6. 実行とテスト

```bash
git clone https://github.com/kitphilloglab/normative-ai-agents.git
cd normative-ai-agents
python -m examples.phase4_demo
python -m unittest discover -s tests -p test_phase4.py -v
```

Day 16の出力：

```text
Day 16: 8 3 1 True True
```

順に外延数、強い許可の個数、義務の個数、定義との一致、Ross型の反例の有無です。3結果の宇宙について空でない理想集合7通りすべてをテストし、許可外延の数が $2^{|I|}-1$ になることを確認しました。13結果を入力した場合は、全探索の上限超過として拒否します。

# 7. 機械倫理への接続

重要なのは、LLMに最も倫理的と思われる回答を求めるだけでなく、候補の結果を信頼された形式表現へ変換し、どのモデルでどの判定が得られたかを記録することです。

このモデルは、規範の妥当性そのものや自然言語の規程解釈を保証しません。また、強い許可が成立しないことと、論理的な禁止が成立することは異なります。禁止の独立した意味論は未実装です。

次回はこの評価器を候補選択の境界に配置し、効用による順位付けに先立つ規範的な絞り込みを実装します。

本記事・実装はChatGPTによる開発支援を利用して作成し、Python 3.12.16のローカル再構成環境で検証しています。

# 参考文献

- Anglberger, A. J. J., Gratzl, N., & Roy, O. (2015). [Obligation, Free Choice, and the Logic of Weakest Permissions](https://doi.org/10.1017/S1755020315000209). *The Review of Symbolic Logic*, 8(4), 807–827.
- 北園純也「機械倫理の論理的基礎」『専修社会科学論集』第45号（プロジェクトの研究背景）。
