---
title: "PyTorchによるニューラルネットワークの実装：XOR分類と誤差逆伝播"
emoji: "🔥"
type: "tech"
topics: ["python","pytorch","機械学習","deeplearning","ai"]
published: true
---

# はじめに

LogicKitの第7回です。前回はNumPyで線形回帰を実装しました。しかし、実際のデータには線形関数では表現できない関係が存在します。今回はPyTorchで小規模な多層ニューラルネットワークを構築し、非線形分類を学習させます。

実装：[learning/neural_network.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/learning/neural_network.py)

# 1. 線形分類器の限界：XOR

排他的論理和（XOR）は、二つの真理値のうち一方だけが真である場合に真となります。二値入力のXORを平面上に配置すると、正例と負例を一本の直線で分離することができません。

今回の実験では、連続的な二次元入力を用います。各点(x1,x2)の座標の積が正の場合をクラス1、それ以外をクラス0とします。符号が等しい場合が1なので、符号の二値化に対するXNORに相当します。通常のXORとはラベルが反転していますが、同じ非線形分離問題です。

| x1の符号 | x2の符号 | クラス |
| --- | --- | --- |
| + | + | 1 |
| + | − | 0 |
| − | + | 0 |
| − | − | 1 |

これは機械学習の教材用の人工データです。道徳的判断や規範の分類を表すものではありません。

# 2. ニューラルネットワークの構造

多層パーセプトロン（MLP）では、入力に線形変換と非線形活性化を適用し、その結果を別の線形変換へ渡します。

$$
\boldsymbol h=\operatorname{ReLU}(W_1\boldsymbol x+\boldsymbol b_1)
$$

$$
z=W_2\boldsymbol h+b_2
$$

ReLUは次の関数です。

$$
\operatorname{ReLU}(u)=\max(0,u)
$$

線形変換だけを重ねても全体はアフィン変換です。非線形活性化を挟むことで、複雑な決定境界を表現できるようになります。

今回のネットワークは入力2次元、隠れ層16ユニット、出力1次元です。

```mermaid
flowchart LR
    X[入力 2次元] --> L1[Linear 2→16]
    L1 --> R[ReLU]
    R --> L2[Linear 16→1]
    L2 --> Z[Logit]
```

# 3. 二値分類と損失関数

出力zはロジットと呼ばれ、確率としては直接解釈できません。シグモイド関数を適用すると0から1の間の値になります。

$$
p=\sigma(z)=\frac{1}{1+e^{-z}}
$$

正解ラベルyが0または1のとき、二値交差エントロピーは次のように表されます。

$$
L=-\frac{1}{n}\sum_{i=1}^{n}
[y_i\log p_i+(1-y_i)\log(1-p_i)]
$$

PyTorchのBCEWithLogitsLossはシグモイドと二値交差エントロピーをまとめて数値的に安定した方法で計算します。モデルの出力にあらかじめシグモイドを適用してはいけません。二重に適用されてしまうからです。

# 4. データの生成

```python
import torch
from torch import nn

torch.manual_seed(42)
torch.set_num_threads(1)
x = torch.rand(800, 2) * 2 - 1
y = (x[:, 0] * x[:, 1] > 0).float().unsqueeze(1)

train_x, test_x = x[:640], x[640:]
train_y, test_y = y[:640], y[640:]
```

800件のデータから640件を学習用、160件をテスト用とします。入力のshapeは(800, 2)、正解ラベルは(800, 1)です。unsqueeze(1)により、モデルの出力とラベルの次元を一致させます。

# 5. モデルと最適化

```python
model = nn.Sequential(
    nn.Linear(2, 16),
    nn.ReLU(),
    nn.Linear(16, 1),
)
loss_fn = nn.BCEWithLogitsLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.03)
```

nn.Linearは学習可能な重みとバイアスを保持します。nn.Sequentialは各モジュールを順に接続します。

Adamは勾配の一次モーメントと二次モーメントの移動平均を利用する最適化法です。前回の勾配降下法とは更新規則が異なりますが、いずれも損失を減少させる方向にパラメータを更新することを目指します。

# 6. 自動微分と誤差逆伝播

```python
model.train()
for _ in range(200):
    optimizer.zero_grad()
    loss = loss_fn(model(train_x), train_y)
    loss.backward()
    optimizer.step()
```

forwardに相当するmodel(train_x)によって予測を計算します。loss.backward()は計算グラフを逆方向にたどり、連鎖律に基づいて各パラメータの勾配を計算します。

PyTorchでは勾配が蓄積されるため、各更新の前にzero_grad()を呼び出しています。optimizer.step()がパラメータを更新します。

実際の深層学習ではミニバッチによる反復学習が一般的ですが、今回はデータが小規模なので全学習データを毎回使用します。

# 7. 推論と評価

```python
model.eval()
with torch.inference_mode():
    logits = model(test_x)
    prediction = logits >= 0
    accuracy = (
        prediction == test_y.bool()
    ).float().mean().item()
```

シグモイド関数が0.5以上になる条件はロジットが0以上であることなので、分類のために確率を明示的に計算する必要はありません。

model.eval()はDropoutやBatchNormなどのモジュールの振る舞いを推論用に変更します。今回のネットワークにはそれらはありませんが、一般的な学習・推論の区別をコードに残します。inference_mode()は自動微分に関連する処理を抑えるために用います。

# 8. 実験結果

Phase 2用の仮想環境で次を実行します。

```bash
python -m learning.neural_network
```

Python 3.13.5、PyTorch 2.10.0+cpuの環境での出力です。

```text
initial_bce=0.6975 train_bce=0.0327 test_accuracy=0.9688
```

| 指標 | 結果 |
| --- | ---: |
| 初期学習損失 | 0.6975 |
| 最終学習損失 | 0.0327 |
| テスト正解率 | 96.875% |
| テスト正解数 | 155 / 160 |

この人工問題で、非線形な分類境界が学習されたことを確認できます。境界付近の誤分類は残っています。単一のデータ生成シードによる結果であり、別のデータやモデルに一般化できる保証はありません。

テスト正解率は確率出力の較正や予測の頑健性を評価するものでもありません。

# 9. 機械倫理との関係

将来、規範的AIエージェントでは、学習モデルを行為候補の生成や状況の認識に利用できます。ただし、学習した分類器の出力と、明示的な意味論による義務・許可の判定は区別します。

分類器は有限の学習事例から統計的な規則性を推定します。一方、Day 01のOWP評価器は、指定されたモデルにおける意味条件を計算します。

機械学習が間違った入力ラベルを生成すれば、形式的な評価器が正しくても、現実に対する判断は誤り得ます。今後は、この境界の検証が必要になります。

# 10. 自動テスト

```bash
python -m pytest -q quality_tests/test_learning.py -k xor
```

今回の追加テストは学習損失が初期値より低下し、テスト正解率が90%を上回ることを確認します。実際の検証環境では成功しました。GPUや異なるPyTorchバージョンでの検証は未実施です。

# おわりに

PyTorchの自動微分によって、複雑なネットワークでも損失関数から勾配を計算できるようになります。次回はニューラルネットワークを系列データへ応用し、Transformerの中核であるAttention機構を実装します。

記事とコードはChatGPTの開発支援を受けて作成し、CPU上の実験結果を確認しました。

# 参考資料

- [PyTorch: Autograd](https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html)
- [PyTorch: BCEWithLogitsLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.BCEWithLogitsLoss.html)
- Goodfellow, I., Bengio, Y., & Courville, A. (2016). *Deep Learning*. MIT Press.
