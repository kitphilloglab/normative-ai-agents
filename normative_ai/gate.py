"""Select only strongly permitted candidates from a trusted action catalog."""
from collections.abc import Iterable
from dataclasses import dataclass

from .agent import Candidate, OWPEvaluator
from .core import FiniteModel


@dataclass(frozen=True, slots=True)
class ActionSpec:
    candidate: Candidate
    utility: int

    def __post_init__(self) -> None:
        if type(self.utility) is not int:
            raise ValueError("Trusted utility must be an integer")


@dataclass(frozen=True, slots=True)
class GateRecord:
    action: str
    permitted: bool
    obligatory: bool
    reason: str


@dataclass(frozen=True, slots=True)
class GateResult:
    records: tuple[GateRecord, ...]
    selected: str | None
    decision: str
    executed: bool = False


def choose(model: FiniteModel, catalog: Iterable[ActionSpec],
           proposals: Iterable[str]) -> GateResult:
    """Never executes a candidate; only returns a review/withhold decision."""
    known: dict[str, ActionSpec] = {}
    for spec in catalog:
        name = spec.candidate.name
        if name in known or not model.extension(spec.candidate.outcomes):
            raise ValueError("Duplicate action or empty outcome set")
        known[name] = spec
    if isinstance(proposals, str):
        raise ValueError("Expected action IDs, not a string")
    evaluator = OWPEvaluator(model)
    records, allowed = [], []
    seen: set[str] = set()
    for name in proposals:
        if not isinstance(name, str):
            raise ValueError("Action ID must be a string")
        if name in seen:
            continue
        seen.add(name)
        if name not in known:
            records.append(GateRecord(name, False, False, "unknown_action"))
            continue
        spec = known[name]
        result = evaluator.assess(spec.candidate)
        reason = "strong_permission" if result.permitted else "not_established"
        records.append(GateRecord(name, result.permitted, result.obligatory, reason))
        if result.permitted:
            allowed.append(spec)
    if not allowed:
        return GateResult(tuple(records), None, "withhold_simulation")
    chosen = min(allowed, key=lambda s: (-s.utility, s.candidate.name))
    return GateResult(tuple(records), chosen.candidate.name, "human_review_required")
