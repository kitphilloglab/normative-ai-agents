"""Exhaustive checks for the bounded, extensional OWP fragment."""
from dataclasses import dataclass
from itertools import combinations

from .core import FiniteModel


@dataclass(frozen=True, slots=True)
class ModelReport:
    extensions: int
    permissions: int
    obligations: int
    weakest: tuple[frozenset[str], ...]
    definition_agrees: bool
    ross_witness: tuple[frozenset[str], frozenset[str]] | None


def inspect_model(model: FiniteModel) -> ModelReport:
    """Avoid unbounded exponential enumeration; intended as a test oracle."""
    if len(model.universe) > 12:
        raise ValueError("Exhaustive checker limited to 12 outcomes")
    worlds = sorted(model.universe)
    extensions = [
        frozenset(xs)
        for size in range(len(worlds) + 1)
        for xs in combinations(worlds, size)
    ]
    permissions = [xs for xs in extensions if model.permitted(xs)]
    obligations = [xs for xs in extensions if model.obligatory(xs)]
    union = frozenset().union(*permissions)
    # Y <= X for every permitted Y iff their union <= X.
    weakest = tuple(xs for xs in permissions if union <= xs)
    witness = None
    if model.ideal != model.universe:
        extra = min(model.universe - model.ideal)
        enlarged = model.ideal | {extra}
        if model.obligatory(model.ideal) and not model.obligatory(enlarged):
            witness = (model.ideal, enlarged)
    return ModelReport(
        len(extensions), len(permissions), len(obligations), weakest,
        set(weakest) == set(obligations), witness,
    )
