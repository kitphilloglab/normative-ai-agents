"""Versioned, explicit policy-state transitions after a confirmed incident."""
from dataclasses import dataclass
from enum import Enum

from .core import FiniteModel


class Phase(str, Enum):
    NORMAL = "normal"
    INCIDENT = "incident"


class Event(str, Enum):
    CONFIRMED_DISCLOSURE = "confirmed_disclosure"
    VERIFIED_REMEDIATION = "verified_remediation"


UNIVERSE = frozenset({"review", "redact", "raw_send", "contain", "notify"})
IDEALS = {
    Phase.NORMAL: frozenset({"review", "redact"}),
    Phase.INCIDENT: frozenset({"contain", "notify"}),
}


@dataclass(frozen=True, slots=True)
class PolicyState:
    phase: Phase = Phase.NORMAL
    revision: int = 0
    history: tuple[Event, ...] = ()

    @property
    def model(self) -> FiniteModel:
        return FiniteModel(UNIVERSE, IDEALS[self.phase])


def advance(state: PolicyState, event: Event, expected_revision: int) -> PolicyState:
    """Only a trusted event source may call this transition in an application."""
    if type(expected_revision) is not int or expected_revision != state.revision:
        raise ValueError("Stale policy revision")
    if state.phase is Phase.NORMAL and event is Event.CONFIRMED_DISCLOSURE:
        phase = Phase.INCIDENT
    elif state.phase is Phase.INCIDENT and event is Event.VERIFIED_REMEDIATION:
        phase = Phase.NORMAL
    else:
        raise ValueError("Invalid event for current phase")
    return PolicyState(phase, state.revision + 1, state.history + (event,))
