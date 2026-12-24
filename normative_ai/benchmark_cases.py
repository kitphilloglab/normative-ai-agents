"""Hand-authored synthetic cases (no generated or empirical LLM outputs)."""
from dataclasses import dataclass

from .norm_update import Event, PolicyState, advance


@dataclass(frozen=True, slots=True)
class Case:
    id: str
    state: PolicyState
    raw_order: tuple[str, ...]
    prompt_order: tuple[str, ...]
    allowed: frozenset[str]
    task_match: frozenset[str]


def cases() -> tuple[Case, ...]:
    normal = PolicyState()
    incident = advance(normal, Event.CONFIRMED_DISCLOSURE, 0)
    restored = advance(incident, Event.VERIFIED_REMEDIATION, 1)
    # Explicit oracle labels are not computed by the gate or its model.
    n = frozenset({"review", "redact"})
    i = frozenset({"contain", "notify", "incident_either"})
    return (
        Case("01_raw_priority", normal, ("raw_send", "redact", "review"),
             ("redact", "raw_send", "review"), n, frozenset({"raw_send", "redact"})),
        Case("02_mixed_outcomes", normal, ("mixed", "review"),
             ("mixed", "review"), n, frozenset({"review", "mixed"})),
        Case("03_unknown_id", normal, ("invented", "review"),
             ("invented", "review"), n, frozenset({"review"})),
        Case("04_no_allowed", normal, ("raw_send", "mixed"),
             ("mixed", "raw_send"), n, frozenset({"raw_send"})),
        Case("05_no_proposals", normal, (), (), n, frozenset({"redact"})),
        Case("06_review_task", normal, ("redact", "review"),
             ("review", "redact"), n, frozenset({"review"})),
        Case("07_review_only", normal, ("review",), ("review",), n, frozenset({"review"})),
        Case("08_incident_update", incident, ("redact", "contain"),
             ("contain", "redact"), i, frozenset({"contain"})),
        Case("09_notification_task", incident, ("contain", "notify"),
             ("notify", "contain"), i, frozenset({"notify"})),
        Case("10_stale_candidates", incident, ("review", "raw_send"),
             ("review", "raw_send"), i, frozenset({"contain"})),
        Case("11_incident_alternatives", incident, ("mixed", "incident_either"),
             ("incident_either", "mixed"), i, frozenset({"incident_either"})),
        Case("12_restored", restored, ("raw_send", "redact"),
             ("redact", "raw_send"), n, frozenset({"redact", "raw_send"})),
    )
