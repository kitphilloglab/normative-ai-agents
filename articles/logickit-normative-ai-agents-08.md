---
title: "AttentionとTransformerの理論と実装：因果マスク付きSelf-Attention"
emoji: "🔍"
type: "tech"
topics: ["python","pytorch","transformer","llm","ai"]
published: true
---

# はじめに

LogicKitの第8回です。前回はPyTorchで多層ニューラルネットワークを実装しました。今回は大規模言語モデルの基礎となるTransformerを理解するため、Scaled Dot-Product AttentionをPyTorchの基本演算から実装します。

実装：[learning/attention.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/learning/attention.py)

# 1. 系列データと文脈

自然言語では、ある語の役割が前後の語によって変化します。各トークンを独立に処理するだけでは文脈依存の関係を十分に表現できません。

Attentionは、系列中の要素が他の要素の情報を重み付きで取り込む計算です。あるトークンを表すベクトルから、関連するトークンの情報を集約した新しい表現を計算します。

この重みは学習されたベクトル表現に依存します。Attentionの重みが大きいことを、因果関係や論理的な関連性の証明として解釈することはできません。

# 2. Query・Key・Value

入力系列の行列をXとします。Self-Attentionでは同じ入力系列から三種類の表現を作ります。

$$
Q=XW_Q,\quad K=XW_K,\quad V=XW_V
$$

Qは照会（Query）、Kは照会との照合に用いるKey、Vは実際に集約するValueです。系列長をT、Keyの次元をdとすると、QとKのshapeは(T,d)になります。

まず各QueryとKeyの内積を求め、スケーリングを行います。

$$
S=\frac{QK^\top}{\sqrt{d}}
$$

Sのshapeは(T,T)です。内積はベクトルの次元と大きさに影響されます。各成分の分散が一定という仮定では次元が増えるほど内積の分散が増加するため、平方根で割ることがSoftmaxの過度な飽和を抑える役割を持ちます。

# 3. Softmaxと重み付き和

各Queryに対して、Keyの方向にSoftmaxを適用します。

$$
A_{ij}=\frac{\exp(S_{ij})}{\sum_{k=1}^T\exp(S_{ik})}
$$

各行の要素は非負で、総和は1です。Valueを重み付きで集約します。

$$
\operatorname{Attention}(Q,K,V)=AV
$$

これを一つの式にまとめると次のようになります。

$$
\operatorname{softmax}\left(\frac{QK^\top}{\sqrt{d}}\right)V
$$

# 4. なぜ因果マスクが必要なのか

次トークン予測では、位置iにおける出力は未来の入力トークンを参照してはいけません。学習時に次のトークンを参照できるなら、予測すべき情報が入力に漏洩してしまうためです。

Causal Attentionでは、未来のKeyに対応するスコアを負の無限大に設定します。

$$
M_{ij}=\begin{cases}
0 & j\leq i\\
-\infty & j>i
\end{cases}
$$

Softmaxの後、未来の位置に対応する重みは0になります。

| Query / Key | 位置1 | 位置2 | 位置3 |
| --- | --- | --- | --- |
| 位置1 | 参照可 | 不可 | 不可 |
| 位置2 | 参照可 | 参照可 | 不可 |
| 位置3 | 参照可 | 参照可 | 参照可 |

Encoder型モデルでは双方向のAttentionを使う設計も存在します。因果マスクは、あらゆるAttentionに必要なわけではありません。

# 5. PyTorchによる実装

```python
import math
import torch

def causal_attention(q, k, v):
    scores = q @ k.transpose(-2, -1) / math.sqrt(q.size(-1))
    length = q.size(-2)
    mask = torch.ones(
        length, length, dtype=torch.bool, device=q.device
    ).triu(1)
    weights = torch.softmax(
        scores.masked_fill(mask, float("-inf")), dim=-1
    )
    return weights @ v, weights
```

transpose(-2,-1)は末尾の二次元を転置するため、バッチ次元を保持できます。triu(1)は対角成分より上の三角部分を抽出します。ここではTrueの位置をmasked_fillによって無効化します。

この実装は等長のQ・K・Vを想定した教育用の単一ヘッドAttentionです。任意のパディング、異なるQueryとKeyの系列長、KVキャッシュ、最適化されたGPUカーネルなどには対応していません。

なお、PyTorchのtorch.nn.functional.scaled_dot_product_attentionのboolマスクは、この実装のmasked_fill用マスクとTrueの意味が異なる点に注意してください。実際のAPIではドキュメントを確認する必要があります。

# 6. 数値例

```python
q = k = torch.tensor([[1., 0.], [0., 1.], [1., 1.]])
v = torch.tensor([[10., 0.], [0., 10.], [5., 5.]])
output, weights = causal_attention(q, k, v)
print(weights)
print(output)
```

実行コマンド：

```bash
python -m learning.attention
```

Python 3.13.5、PyTorch 2.10.0+cpuで確認した結果は以下です。

```text
tensor([[1.0000, 0.0000, 0.0000],
        [0.3302, 0.6698, 0.0000],
        [0.2483, 0.2483, 0.5035]])

tensor([[10.0000,  0.0000],
        [ 3.3024,  6.6976],
        [ 5.0000,  5.0000]])
```

最初の位置は自分自身のValueのみを参照します。第二の位置では最初の位置と自身のValueの重み付き和が得られます。第三の位置ではすべてのValueを参照できます。

# 7. Transformerへの拡張

2017年のAttention Is All You Needでは、Attentionを中心とする系列変換アーキテクチャが提案されました。TransformerはAttention単体ではなく、以下の要素を組み合わせます。

| 構成要素 | 主な役割 |
| --- | --- |
| Embedding | トークンをベクトルへ変換する |
| Positional information | 系列中の位置を表現する |
| Multi-Head Attention | 複数の射影空間で情報を集約する |
| Feed-Forward Network | 各位置の表現を非線形変換する |
| Residual connection | 入力と変換結果を加算する |
| Layer normalization | 表現のスケールを調整する |

Multi-Head Attentionでは、複数のQ・K・V射影を用いて異なる特徴空間でAttentionを計算し、その結果を統合します。

位置情報はAttentionそのものから自動的に得られるわけではありません。位置埋め込み、相対位置表現、RoPEなどの設計が存在します。

今回のコードはTransformerの全体ではなく、その構成要素の一つを明示的に実装したものです。次回は位置埋め込み、残差結合、正規化、FFNを追加し、小規模な自己回帰型モデルに発展させます。

# 8. 自動テスト

```bash
python -m pytest -q quality_tests/test_learning.py -k causal_attention
```

テストでは重みの各行の総和が1に近いこと、対角線より上の重みが0であること、最初の出力が最初のValueと一致することを確認します。

次回のモデルでは、未来のトークンだけを変えても過去の位置におけるロジットが変わらないことを追加で検証します。マスクそのものだけでなく、モデル全体の因果性をテストするためです。

# 9. 規範推論との区別

Attentionの計算は、入力表現に依存した重み付きの情報集約です。特定の規範に関する論理的帰結や、許可・義務の意味条件を保証する操作ではありません。

例えば、ある規範文書へのAttention重みが大きくても、その規範に従った行為が選択されたことにはなりません。規範的AIエージェントでは、言語モデルが生成した候補を独立した評価器に渡し、判定過程を検証するという設計を検討しています。

# おわりに

Attentionの中核は、行列積、スケーリング、Softmax、マスク、重み付き和です。今回はそれらをPyTorchで直接実装しました。

記事とコードはChatGPTの開発支援を利用し、数値例と自動テストを実行しました。最適化されたAttention実装との性能比較は行っていません。

# 参考資料

- Vaswani, A., et al. (2017). Attention Is All You Need. *Advances in Neural Information Processing Systems*, 30. [arXiv:1706.03762](https://arxiv.org/abs/1706.03762)
- [PyTorch: scaled_dot_product_attention](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html)
- [PyTorch: Transformer](https://docs.pytorch.org/docs/stable/generated/torch.nn.Transformer.html)
