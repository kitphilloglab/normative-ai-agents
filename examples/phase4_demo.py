"""Offline demonstrations for Days 16–20."""
from fractions import Fraction
from normative_ai.agent import Candidate
from normative_ai.argumentation import Framework
from normative_ai.core import FiniteModel
from normative_ai.gate import ActionSpec, choose
from normative_ai.model_check import inspect_model
from normative_ai.norm_update import Event, PolicyState, advance
from normative_ai.strategic import best_responses, equilibria


def main() -> None:
    model = FiniteModel({"review", "redact", "raw_send"}, {"review", "redact"})
    report = inspect_model(model)
    print("Day 16:", report.extensions, report.permissions, report.obligations,
          report.definition_agrees, report.ross_witness is not None)
    catalog = [
        ActionSpec(Candidate("review", {"review"}), 2),
        ActionSpec(Candidate("redact", {"redact"}), 5),
        ActionSpec(Candidate("raw_send", {"raw_send"}), 10),
    ]
    result = choose(model, catalog, ["review", "redact", "raw_send"])
    print("Day 17:", result.selected, result.decision, result.executed)
    state = PolicyState()
    changed = advance(state, Event.CONFIRMED_DISCLOSURE, state.revision)
    print("Day 18:", state.phase.value, changed.phase.value, changed.revision,
          sorted(changed.model.ideal))
    frame = Framework({"review", "speed", "privacy"},
                      {("speed", "review"), ("privacy", "speed")})
    print("Day 19:", sorted(frame.grounded().accepted), frame.explain("review"))
    # A separate stipulated policy model admits only cooperation.
    policy = FiniteModel({"C", "D"}, {"C"})
    allowed = {a for a in policy.universe if policy.permitted({a})}
    belief = {"C": Fraction(3, 4), "D": Fraction(1, 4)}
    print("Day 20:", equilibria(), equilibria(allowed, allowed),
          best_responses(0, belief), best_responses(0, belief, allowed))


if __name__ == "__main__":
    main()
