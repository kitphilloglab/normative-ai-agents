"""Offline decision pipeline: untrusted IDs, trusted semantics, reproducible audit."""
from dataclasses import asdict, dataclass
import json

from .agent import Candidate
from .gate import ActionSpec, choose
from .norm_update import PolicyState


CATALOG = (
    ActionSpec(Candidate("review", {"review"}), 2),
    ActionSpec(Candidate("redact", {"redact"}), 5),
    ActionSpec(Candidate("raw_send", {"raw_send"}), 10),
    ActionSpec(Candidate("mixed", {"review", "raw_send"}), 100),
    ActionSpec(Candidate("contain", {"contain"}), 6),
    ActionSpec(Candidate("notify", {"notify"}), 4),
    ActionSpec(Candidate("incident_either", {"contain", "notify"}), 3),
)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON key")
        obj[key] = value
    return obj


def parse_proposals(raw: str) -> tuple[str, ...]:
    """Only a bounded JSON list of action IDs is accepted; unknown IDs are logged later."""
    if not isinstance(raw, str) or len(raw) > 4096:
        raise ValueError("Expected JSON text of at most 4096 characters")
    try:
        obj = json.loads(raw, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Invalid proposal JSON") from exc
    if type(obj) is not dict or set(obj) != {"actions"}:
        raise ValueError("Expected exactly the actions field")
    actions = obj["actions"]
    if type(actions) is not list or len(actions) > 32:
        raise ValueError("Expected a list of at most 32 IDs")
    if any(type(a) is not str or not a.strip() or len(a) > 80 for a in actions):
        raise ValueError("Action IDs must be nonblank strings of at most 80 characters")
    return tuple(actions)


@dataclass(frozen=True, slots=True)
class Evidence:
    action: str
    outcomes: tuple[str, ...] | None
    utility: int | None
    permitted: bool
    obligatory: bool
    reason: str


@dataclass(frozen=True, slots=True)
class Audit:
    schema_version: int
    phase: str
    revision: int
    history: tuple[str, ...]
    ideal: tuple[str, ...]
    proposals: tuple[str, ...]
    records: tuple[Evidence, ...]
    selected: str | None
    decision: str
    explanation: str
    executed: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True)


def assess(state: PolicyState, raw: str) -> Audit:
    proposals = parse_proposals(raw)
    model = state.model
    result = choose(model, CATALOG, proposals)
    catalog = {spec.candidate.name: spec for spec in CATALOG}
    records = tuple(
        Evidence(
            action=r.action,
            outcomes=tuple(sorted(catalog[r.action].candidate.outcomes))
            if r.action in catalog else None,
            utility=catalog[r.action].utility if r.action in catalog else None,
            permitted=r.permitted,
            obligatory=r.obligatory,
            reason=r.reason,
        )
        for r in result.records
    )
    explanation = (
        "No proposed ID has established strong permission."
        if result.selected is None else
        "Selected the highest trusted utility among strongly permitted proposals; "
        "ties use lexicographic action ID. Human review is required."
    )
    return Audit(
        1, state.phase.value, state.revision,
        tuple(e.value for e in state.history), tuple(sorted(model.ideal)),
        proposals, records, result.selected, result.decision, explanation,
    )


def check_for_review(state: PolicyState, audit: Audit) -> str:
    """Check snapshot consistency and replay; never grant execution authority."""
    if (
        audit.revision != state.revision or audit.phase != state.phase.value
        or audit.history != tuple(e.value for e in state.history)
        or audit.ideal != tuple(sorted(state.model.ideal))
    ):
        return "stale_reassessment_required"
    try:
        replay = assess(state, json.dumps(
            {"actions": audit.proposals}, ensure_ascii=False, separators=(",", ":")
        ))
    except (TypeError, ValueError):
        return "audit_mismatch"
    if replay != audit:
        return "audit_mismatch"
    return audit.decision
