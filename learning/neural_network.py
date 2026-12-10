"""Day 07: binary classification on a synthetic XOR dataset."""
import torch
from torch import nn


def experiment(seed: int = 42):
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    x = torch.rand(800, 2) * 2 - 1
    y = (x[:, 0] * x[:, 1] > 0).float().unsqueeze(1)
    train_x, test_x = x[:640], x[640:]
    train_y, test_y = y[:640], y[640:]
    model = nn.Sequential(nn.Linear(2, 16), nn.ReLU(), nn.Linear(16, 1))
    loss_fn = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.03)
    initial = loss_fn(model(train_x), train_y).item()
    model.train()
    for _ in range(200):
        optimizer.zero_grad()
        loss = loss_fn(model(train_x), train_y)
        loss.backward()
        optimizer.step()
    model.eval()
    with torch.inference_mode():
        train_loss = loss_fn(model(train_x), train_y).item()
        accuracy = ((model(test_x) >= 0) == test_y.bool()).float().mean().item()
    return initial, train_loss, accuracy


if __name__ == "__main__":
    initial, final, accuracy = experiment()
    print(f"initial_bce={initial:.4f} train_bce={final:.4f} test_accuracy={accuracy:.4f}")
