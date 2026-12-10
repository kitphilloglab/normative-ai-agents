"""Day 09: a tiny decoder-only next-token model, trained on a toy sequence."""
import torch
from torch import nn

from learning.attention import causal_attention


class TinyDecoder(nn.Module):
    def __init__(self, vocab: int, context: int = 8, width: int = 16):
        super().__init__()
        self.context = context
        self.token = nn.Embedding(vocab, width)
        self.position = nn.Embedding(context, width)
        self.qkv = nn.Linear(width, 3 * width)
        self.norm = nn.LayerNorm(width)
        self.ff = nn.Sequential(nn.Linear(width, 32), nn.GELU(), nn.Linear(32, width))
        self.final = nn.LayerNorm(width)
        self.head = nn.Linear(width, vocab)

    def forward(self, ids):
        x = self.token(ids) + self.position(torch.arange(ids.size(1), device=ids.device))
        q, k, v = self.qkv(self.norm(x)).chunk(3, dim=-1)
        attended, _ = causal_attention(q, k, v)
        x = x + attended
        x = x + self.ff(self.final(x))
        return self.head(x)


def experiment(seed: int = 42):
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    alphabet = "abc "
    ids = torch.tensor([alphabet.index(c) for c in "abc " * 40])
    windows = ids.unfold(0, 9, 1)
    x, y = windows[:, :-1], windows[:, 1:]
    model = TinyDecoder(len(alphabet))
    optimizer = torch.optim.Adam(model.parameters(), lr=0.02)
    loss_fn = nn.CrossEntropyLoss()
    for _ in range(80):
        optimizer.zero_grad()
        loss = loss_fn(model(x).reshape(-1, len(alphabet)), y.reshape(-1))
        loss.backward()
        optimizer.step()
    model.eval()
    with torch.inference_mode():
        result = torch.tensor([[0, 1]])
        for _ in range(10):
            logits = model(result[:, -model.context:])[:, -1, :]
            result = torch.cat((result, logits.argmax(-1, keepdim=True)), dim=1)
        text = "".join(alphabet[i] for i in result[0].tolist())
    return float(loss.detach()), text


if __name__ == "__main__":
    loss, text = experiment()
    print(f"last_train_loss={loss:.4f} generated={text!r}")
