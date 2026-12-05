"""Validate untrusted JSON before invoking the finite-model evaluator."""
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .agent import Candidate, OWPEvaluator

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CandidateInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: NonBlank
    outcomes: list[NonBlank] = Field(min_length=1)

    def to_domain(self) -> Candidate:
        return Candidate(self.name, frozenset(self.outcomes))


class AssessmentOutput(BaseModel):
    name: str
    permitted: bool
    obligatory: bool


def evaluate_json(raw: str, evaluator: OWPEvaluator) -> AssessmentOutput:
    candidate = CandidateInput.model_validate_json(raw).to_domain()
    assessment = evaluator.assess(candidate)
    return AssessmentOutput(
        name=candidate.name,
        permitted=assessment.permitted,
        obligatory=assessment.obligatory,
    )
