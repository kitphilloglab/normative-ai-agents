"""Day 08: scaled dot-product attention for equal-length sequences."""
import math

import torch


def causal_attention(q, k, v):
    scores = q @ k.transpose(-2, -1) / math.sqrt(q.size(-1))
    length = q.size(-2)
    mask = torch.ones(length, length, dtype=torch.bool, device=q.device).triu(1)
    weights = torch.softmax(scores.masked_fill(mask, float("-inf")), dim=-1)
    return weights @ v, weights


if __name__ == "__main__":
    q = k = torch.tensor([[1., 0.], [0., 1.], [1., 1.]])
    v = torch.tensor([[10., 0.], [0., 10.], [5., 5.]])
    output, weights = causal_attention(q, k, v)
    print(weights)
    print(output)
