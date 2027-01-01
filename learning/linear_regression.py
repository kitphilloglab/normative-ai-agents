"""Day 06: fit an affine model using NumPy and batch gradient descent."""
import numpy as np


def experiment(seed: int = 42):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-1, 1, size=(200, 1))
    y = 2 * x + 1 + rng.normal(0, 0.1, size=x.shape)
    design = np.column_stack((x[:, 0], np.ones(len(x))))
    train, test = design[:160], design[160:]
    target, held_out = y[:160, 0], y[160:, 0]
    w = np.zeros(2)
    initial = float(np.mean((train @ w - target) ** 2))
    for _ in range(300):
        grad = 2 * train.T @ (train @ w - target) / len(train)
        w -= 0.1 * grad
    return w, initial, float(np.mean((train @ w - target) ** 2)), float(
        np.mean((test @ w - held_out) ** 2)
    )


if __name__ == "__main__":
    w, initial, train, test = experiment()
    print(f"slope={w[0]:.4f} intercept={w[1]:.4f}")
    print(f"initial_mse={initial:.4f} train_mse={train:.4f} test_mse={test:.4f}")
