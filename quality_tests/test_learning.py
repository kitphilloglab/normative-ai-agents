import pytest

np = pytest.importorskip("numpy")
torch = pytest.importorskip("torch")


def test_linear_regression():
    from learning.linear_regression import experiment

    w, initial, train, test = experiment()
    assert np.allclose(w, [2, 1], atol=0.1)
    assert train < initial and test < 0.03


def test_xor():
    from learning.neural_network import experiment

    initial, final, accuracy = experiment()
    assert final < initial and accuracy > 0.9


def test_causal_attention():
    from learning.attention import causal_attention

    q = k = v = torch.eye(3)
    output, weights = causal_attention(q, k, v)
    assert torch.allclose(weights.sum(-1), torch.ones(3))
    assert torch.count_nonzero(weights.triu(1)).item() == 0
    assert torch.allclose(output[0], v[0])


def test_decoder_causality():
    from learning.tiny_lm import TinyDecoder

    torch.manual_seed(42)
    model = TinyDecoder(4).eval()
    with torch.inference_mode():
        a = model(torch.tensor([[0, 1, 2]]))
        b = model(torch.tensor([[0, 1, 3]]))
    assert a.shape == (1, 3, 4)
    assert torch.allclose(a[:, :2], b[:, :2], atol=1e-6)
