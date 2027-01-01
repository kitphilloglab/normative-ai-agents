---
title: "NumPyで理解する機械学習の数学的基礎：線形回帰と勾配降下法"
emoji: "📈"
type: "tech"
topics: ["python","numpy","機械学習","数学","ai"]
published: true
---

# はじめに

LogicKitの第6回です。これまでの5回では、規範論理の有限モデルと、そのモデルを利用するソフトウェア基盤を整備しました。ここからは、人工知能のもう一つの基礎である機械学習を扱います。

最終的な目的は、LLMによる候補生成と明示的な規範推論を組み合わせたシステムを構築することです。ただし、学習による予測と論理的な評価は異なる操作です。今回は線形回帰をNumPyのみで実装し、データからパラメータを学習する仕組みを理解します。

実装：[learning/linear_regression.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/learning/linear_regression.py)

# 1. 機械学習とは何か

教師あり学習では、入力と正解の組を与え、その関係を近似するモデルをデータから構築します。

例えば、ある説明変数xから目的変数yを予測する場合、線形回帰では次の関数を仮定します。

$$
\hat y = wx+b
$$

wは傾き、bは切片です。モデルの構造を指定するだけでは予測は決まりません。データからwとbを推定する必要があります。

ここで、義務論理との違いに注意しましょう。Day 01の有限モデルでは理想集合が明示的に与えられ、命題が許可されるかどうかを集合の包含関係から判定しました。線形回帰は、与えられたデータにおける統計的な関係を近似するものです。高精度な予測ができることから、その予測に従って行為すべきであることは導かれません。

# 2. ベクトルと行列による表現

n個の観測値があるとします。切片も重みの一部として扱うため、各入力に1を追加します。

$$
X = \begin{pmatrix}
x_1 & 1\\
x_2 & 1\\
\vdots & \vdots\\
x_n & 1
\end{pmatrix},\quad
\theta = \begin{pmatrix}w\\b\end{pmatrix}
$$

予測値のベクトルは次のように表されます。

$$
\hat{\boldsymbol y}=X\theta
$$

Pythonのfor文で一件ずつ計算する代わりに、NumPyでは行列積を利用できます。

```python
import numpy as np

x = np.array([-1.0, 0.0, 1.0])
X = np.column_stack((x, np.ones(len(x))))
theta = np.array([2.0, 1.0])
print(X @ theta)
# [-1.  1.  3.]
```

Xのshapeは(3, 2)、thetaのshapeは(2,)です。行列積の結果は(3,)になります。配列の次元を明示しておくと、意図しないブロードキャストによる誤りを避けやすくなります。

# 3. 損失関数と勾配

予測が正解にどれだけ近いかを測るため、平均二乗誤差（MSE）を使用します。

$$
L(\theta)=\frac{1}{n}\lVert X\theta-\boldsymbol y\rVert_2^2
$$

残差を二乗することで正負の誤差が相殺されることを防ぎます。各パラメータについて偏微分すると、勾配は次のようになります。

$$
\nabla_\theta L=\frac{2}{n}X^\top(X\theta-\boldsymbol y)
$$

勾配降下法では、この勾配の反対方向にパラメータを更新します。

$$
\theta_{t+1}=\theta_t-\eta\nabla_\theta L(\theta_t)
$$

学習率etaは更新幅を決定するハイパーパラメータです。大きすぎると最小点を飛び越え、小さすぎると収束が遅くなります。線形回帰のMSEは凸関数ですが、任意の学習率で収束するわけではありません。

# 4. 人工データの準備

今回は真の傾き2、切片1に標準偏差0.1の正規ノイズを加えた人工データを用います。

```python
rng = np.random.default_rng(42)
x = rng.uniform(-1, 1, size=(200, 1))
y = 2 * x + 1 + rng.normal(0, 0.1, size=x.shape)

design = np.column_stack((x[:, 0], np.ones(len(x))))
train, test = design[:160], design[160:]
target, held_out = y[:160, 0], y[160:, 0]
```

学習用160件とテスト用40件を分離します。人工データは独立に生成しているため、今回は先頭から分割しています。時系列データやグループ化された観測では、分割方法を問題に応じて変更する必要があります。

テストデータをパラメータ更新に使用すると、未知のデータに対する性能を適切に測定できません。

# 5. NumPyによる学習の実装

```python
w = np.zeros(2)
initial = float(np.mean((train @ w - target) ** 2))
for _ in range(300):
    grad = 2 * train.T @ (train @ w - target) / len(train)
    w -= 0.1 * grad

train_mse = np.mean((train @ w - target) ** 2)
test_mse = np.mean((test @ w - held_out) ** 2)
```

この実装は全学習データを毎回使用するバッチ勾配降下法です。学習率0.1、300回の更新を採用しています。大規模なデータではミニバッチを使うことが多く、次回のPyTorchでは勾配を自動微分で求めます。

比較のためには最小二乗法の解をnp.linalg.lstsqで求める方法もあります。ここでは最適化の仕組みを学ぶため、意図的に勾配降下法を実装しています。

# 6. 実行結果

リポジトリのルートで、Phase 2用の仮想環境を準備します。次の例はLinux/WSL2です。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-phase2.txt
python -m learning.linear_regression
```

Windows PowerShellの場合、仮想環境の有効化コマンドは環境に応じて変更してください。PyTorchの導入には容量が必要です。Day 06だけを実行する場合はNumPyのみでも動作します。

Python 3.13.5、NumPy 2.3.5の検証環境で得られた結果です。

```text
slope=2.0350 intercept=1.0028
initial_mse=2.1727 train_mse=0.0099 test_mse=0.0100
```

| 評価項目 | 結果 |
| --- | ---: |
| 真の傾き | 2.0000 |
| 推定された傾き | 2.0350 |
| 真の切片 | 1.0000 |
| 推定された切片 | 1.0028 |
| 初期の学習MSE | 2.1727 |
| 最終の学習MSE | 0.0099 |
| テストMSE | 0.0100 |

ノイズの分散は0.01なので、この人工的な条件では推定結果が生成過程と整合しています。ただし、単一シードでの結果であり、一般の回帰問題に対する性能を主張するものではありません。

# 7. 自動テストと再現性

```bash
python -m pytest -q quality_tests/test_learning.py -k linear_regression
```

追加したテストでは、推定パラメータが真値の近傍にあること、学習損失が減少すること、テストMSEが0.03未満であることを確認します。閾値はこの人工データの設定に対する回帰テストであって、実用システムの品質基準ではありません。

乱数シード、データ生成方法、学習率、反復回数をコードに明記しました。ライブラリやハードウェアによって結果が変動し得るため、厳密な再現実験では環境の固定も必要になります。

# おわりに

機械学習の基本には、モデル、損失関数、最適化、汎化性能という四つの要素があります。今回はそれらを小規模な線形回帰で確認しました。次回はPyTorchを利用し、非線形な分類問題をニューラルネットワークで解きます。

記事とコードはChatGPTの開発支援を受けて作成し、上記のローカル実行結果を確認しました。

# 参考資料

- [NumPy: Random Generator](https://numpy.org/doc/stable/reference/random/generator.html)
- [NumPy: Linear algebra](https://numpy.org/doc/stable/reference/routines.linalg.html)
- Bishop, C. M. (2006). *Pattern Recognition and Machine Learning*. Springer.
