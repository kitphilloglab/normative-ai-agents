"""A deliberately small, extensional fragment of OWP semantics.

A single evaluation state is represented by its finite universe and ideal set.
Propositions are represented by their extensions (sets of outcomes).
"""
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FiniteModel:
    universe: frozenset[str]
    ideal: frozenset[str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "universe", frozenset(self.universe))
        object.__setattr__(self, "ideal", frozenset(self.ideal))
        if not self.universe or not self.ideal or not self.ideal <= self.universe:
            raise ValueError("Require a nonempty ideal set within the universe")

    def extension(self, outcomes: Iterable[str]) -> frozenset[str]:
        result = frozenset(outcomes)
        if not result <= self.universe:
            raise ValueError("Unknown outcome in proposition extension")
        return result

    def permitted(self, outcomes: Iterable[str]) -> bool:
        """Strong permission: a nonempty extension included in the ideal set."""
        ext = self.extension(outcomes)
        return bool(ext) and ext <= self.ideal

    def obligatory(self, outcomes: Iterable[str]) -> bool:
        """Weakest permission: the extension equals the ideal set."""
        return self.extension(outcomes) == self.ideal
