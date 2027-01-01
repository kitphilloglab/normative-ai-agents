"""Finite, two-player Prisoner's Dilemma with explicit feasible strategies."""
from fractions import Fraction
from itertools import product
from collections.abc import Iterable, Mapping

STRATEGIES = frozenset({"C", "D"})
PAYOFF = {("C", "C"): (3, 3), ("C", "D"): (0, 5),
          ("D", "C"): (5, 0), ("D", "D"): (1, 1)}


def feasible(options: Iterable[str]) -> tuple[str, ...]:
    actions = frozenset(options)
    if not actions or not actions <= STRATEGIES:
        raise ValueError("Expected nonempty subset of C, D")
    return tuple(sorted(actions))


def equilibria(allowed_a=STRATEGIES, allowed_b=STRATEGIES) -> tuple[tuple[str, str], ...]:
    """Pure Nash equilibria relative to the specified feasible deviations."""
    a_options, b_options = feasible(allowed_a), feasible(allowed_b)
    return tuple(
        (a, b) for a, b in product(a_options, b_options)
        if all(PAYOFF[a, b][0] >= PAYOFF[x, b][0] for x in a_options)
        and all(PAYOFF[a, b][1] >= PAYOFF[a, y][1] for y in b_options)
    )


def best_responses(player: int, belief: Mapping[str, Fraction],
                   allowed=STRATEGIES) -> tuple[str, ...]:
    """Expected-payoff maximizers against a supplied subjective distribution."""
    if type(player) is not int or player not in (0, 1):
        raise ValueError("Player must be 0 or 1")
    if (set(belief) != STRATEGIES
        or any(not isinstance(p, Fraction) or p < 0 for p in belief.values())
        or sum(belief.values()) != 1):
        raise ValueError("Belief must be an exact probability distribution")
    options = feasible(allowed)
    scores = {
        a: sum(p * PAYOFF[(a, b) if player == 0 else (b, a)][player]
               for b, p in belief.items())
        for a in options
    }
    best = max(scores.values())
    return tuple(a for a in options if scores[a] == best)
