---
title: "大規模言語モデルのアーキテクチャと推論：小さなDecoderを実装する"
emoji: "🧠"
type: "tech"
topics: ["python","pytorch","transformer","llm","nlp"]
published: true
---

# はじめに

LogicKitの第9回です。前回は因果マスク付きScaled Dot-Product Attentionを実装しました。今回はその関数を再利用し、トークン化、位置埋め込み、次トークン予測、自己回帰的生成までを小規模なDecoderモデルで確認します。

実装：[learning/tiny_lm.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/learning/tiny_lm.py)

今回のモデルは大規模言語モデルではありません。大規模言語モデルの基本的な計算構造を、CPUで実行できる教育用モデルに縮小したものです。

# 1. 言語モデルとは何か

自己回帰型言語モデルでは、トークン列の同時確率を条件付き確率の積として分解します。

$$
p(x_1,\ldots,x_T)=\prod_{t=1}^{T}p(x_t\mid x_1,\ldots,x_{t-1})
$$

既知のトークン列を条件として、次に現れるトークンの確率分布を推定します。この過程を繰り返すことで新しい系列を生成できます。

大規模なモデルでは膨大なテキスト、多層のネットワーク、数多くのパラメータを利用しますが、自己回帰的な生成という基本的な考え方は小さなモデルでも実験できます。

# 2. トークン化と語彙

一般的なLLMは文字列をサブワードなどの単位に分割し、トークンIDへ変換します。BPEなどは頻繁に現れる部分文字列をまとめる方法の一つです。

今回は文字単位の固定語彙を採用します。

```python
alphabet = "abc "
ids = torch.tensor([
    alphabet.index(c) for c in "abc " * 40
])
```

| トークン | ID |
| --- | ---: |
| a | 0 |
| b | 1 |
| c | 2 |
| 空白 | 3 |

これは実用的なトークナイザーではなく、4種類の記号からなる人工語彙です。語彙にない文字、Unicodeの処理、未知トークンの扱いなどは実装していません。

# 3. 学習データを作る

次トークン予測では入力列と正解列を一つずらします。

```python
windows = ids.unfold(0, 9, 1)
x, y = windows[:, :-1], windows[:, 1:]
```

160文字の系列から長さ9の窓を一文字ずつ移動して取得し、先頭8文字を入力、末尾8文字を正解とします。

例えば、入力がa,b,c,空白であれば、対応する正解はb,c,空白,aとなります。各位置の予測を同時に学習する場合でも、前回の因果マスクによって未来のトークンの情報を参照できないようにします。

# 4. 小規模なDecoderモデルの設計

今回は語彙サイズ4、コンテキスト長8、埋め込み次元16とします。単一のAttentionブロックを用います。

```mermaid
flowchart TD
    I[Token IDs] --> E[Token Embedding + Position Embedding]
    E --> A[Causal Attention]
    A --> R[Residual]
    E --> R
    R --> F[Feed-Forward]
    F --> R2[Residual]
    R --> R2
    R2 --> H[Vocabulary Logits]
```

主なコンポーネントの初期化は次のとおりです。

```python
class TinyDecoder(nn.Module):
    def __init__(self, vocab: int, context: int = 8, width: int = 16):
        super().__init__()
        self.context = context
        self.token = nn.Embedding(vocab, width)
        self.position = nn.Embedding(context, width)
        self.qkv = nn.Linear(width, 3 * width)
        self.norm = nn.LayerNorm(width)
        self.ff = nn.Sequential(
            nn.Linear(width, 32),
            nn.GELU(),
            nn.Linear(32, width),
        )
        self.final = nn.LayerNorm(width)
        self.head = nn.Linear(width, vocab)
```

Token EmbeddingはIDをベクトルへ写像し、Position Embeddingはその位置に対応するベクトルを加算します。

このモデルは単一ヘッドで、Attention出力の独立した射影層や多数のDecoderブロックを備えた完全なGPT系アーキテクチャではありません。仕組みの学習に必要な要素だけを実装しています。

# 5. 順伝播

```python
def forward(self, ids):
    x = self.token(ids) + self.position(
        torch.arange(ids.size(1), device=ids.device)
    )
    q, k, v = self.qkv(self.norm(x)).chunk(3, dim=-1)
    attended, _ = causal_attention(q, k, v)
    x = x + attended
    x = x + self.ff(self.final(x))
    return self.head(x)
```

入力のshapeを(B,T)とすると、埋め込み後のshapeは(B,T,16)です。Q・K・Vもそれぞれ(B,T,16)となります。最後に語彙サイズ4に射影することで、出力は(B,T,4)になります。

残差結合は入力表現を保持しながら変換結果を加える方法です。LayerNormは各位置の特徴次元に対する正規化を行います。

# 6. 次トークン予測の学習

```python
model = TinyDecoder(len(alphabet))
optimizer = torch.optim.Adam(model.parameters(), lr=0.02)
loss_fn = nn.CrossEntropyLoss()
for _ in range(80):
    optimizer.zero_grad()
    loss = loss_fn(
        model(x).reshape(-1, len(alphabet)),
        y.reshape(-1),
    )
    loss.backward()
    optimizer.step()
```

CrossEntropyLossは各位置で正解トークンに割り当てられた確率を高めるように学習します。Softmaxをモデルの出力に直接適用せず、ロジットを損失関数に渡します。

交差エントロピーの指数を取った値は、平均負対数尤度に基づくPerplexityとして解釈できます。ただし、今回の人工的な反復系列の学習損失は実際の自然言語に対するPerplexity評価とは異なります。

# 7. 自己回帰的な生成

```python
model.eval()
with torch.inference_mode():
    result = torch.tensor([[0, 1]])
    for _ in range(10):
        logits = model(
            result[:, -model.context:]
        )[:, -1, :]
        result = torch.cat(
            (result, logits.argmax(-1, keepdim=True)), dim=1
        )
    text = "".join(alphabet[i] for i in result[0].tolist())
```

初期入力はabです。最後の位置におけるロジットから最大値を取るトークンを選択し、系列の末尾に追加します。これを10回繰り返します。

この方法はGreedy Decodingと呼ばれます。TemperatureやTop-p Samplingなどを用いる方法では確率的な生成が可能になりますが、今回は決定的な生成を確認します。

コンテキスト長を超えた場合は直近8トークンのみを使用し、その窓内で位置IDを付け直します。これは教育用の簡略化で、実用モデルのKVキャッシュや長文処理を再現するものではありません。

# 8. 実行結果

```bash
python -m learning.tiny_lm
```

Python 3.13.5、PyTorch 2.10.0+cpuで得られた結果は以下のとおりです。

```text
last_train_loss=0.0000 generated='abc abc abc '
```

表示される0.0000は小数第4位までの丸め結果であり、数学的に損失が厳密に0であることを示しません。

単純な反復パターンを学習し、入力abからその続きを生成できました。しかし独立したテストデータを設けていないため、これは学習したパターンの再現を示すだけです。自然言語の理解、推論能力、未知の系列に対する汎化能力を評価したものではありません。

# 9. 因果性の検証

今回のテストでは未来の入力だけが異なる二つの系列をモデルに与えます。

```python
with torch.inference_mode():
    a = model(torch.tensor([[0, 1, 2]]))
    b = model(torch.tensor([[0, 1, 3]]))

assert torch.allclose(a[:, :2], b[:, :2], atol=1e-6)
```

最初の二つの位置のロジットが一致することを確認します。因果マスクの実装が誤っている場合、未来のトークンを変えることで過去の出力が変わる可能性があります。

この検証は一つのモデル・入力における回帰テストであり、全入力に対する形式証明ではありません。

# 10. 大規模言語モデルとの違い

実用的なLLMでは、大規模なトークナイザー、複数のAttentionヘッド、数多くのブロック、最適化された推論実装、大量の学習データなどが組み合わされます。さらに指示に従う能力や人間との対話能力を改善する追加学習が行われることがあります。

今回のモデルは、次トークン予測とTransformer系の基本構造の理解に目的を限定しています。

特に、次に続くトークンがもっともらしいことと、そこから生成される主張や行為が論理的・規範的に妥当であることは別の問題です。

# おわりに

今回は、小さな自己回帰型Decoderによってトークン化から生成までの一連の処理を実装しました。次回は大規模な既存モデルをAPI経由で利用し、構造化された候補生成と規範評価器を接続します。

記事とコードはChatGPTの開発支援を受けて作成し、ローカルの学習・推論・因果性テストを実施しました。

# 参考資料

- Vaswani, A., et al. (2017). Attention Is All You Need. [arXiv:1706.03762](https://arxiv.org/abs/1706.03762)
- [PyTorch: Embedding](https://docs.pytorch.org/docs/stable/generated/torch.nn.Embedding.html)
- [PyTorch: CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html)
