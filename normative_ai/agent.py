"""Typed boundary between candidate generation and normative evaluation."""
from dataclasses import dataclass
from typing import Protocol

from .core import FiniteModel


@dataclass(frozen=True, slots=True)
class Candidate:
    name: str
    outcomes: frozenset[str]

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Candidate name must not be blank")
        object.__setattr__(self, "outcomes", frozenset(self.outcomes))


@dataclass(frozen=True, slots=True)
class Assessment:
    candidate: Candidate
    permitted: bool
    obligatory: bool


class Evaluator(Protocol):
    def assess(self, candidate: Candidate) -> Assessment: ...


@dataclass(frozen=True, slots=True)
class OWPEvaluator:
    model: FiniteModel

    def assess(self, candidate: Candidate) -> Assessment:
        return Assessment(
            candidate=candidate,
            permitted=self.model.permitted(candidate.outcomes),
            obligatory=self.model.obligatory(candidate.outcomes),
        )


def assess_all(evaluator: Evaluator, candidates: list[Candidate]) -> list[Assessment]:
    return [evaluator.assess(candidate) for candidate in candidates]
