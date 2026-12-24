"""End-to-end offline PoC, including stale-revision checking and audit export."""
import argparse
import json

from normative_ai.argumentation import Framework
from normative_ai.integrated import assess, check_for_review
from normative_ai.norm_update import Event, PolicyState, advance
from normative_ai.strategic import equilibria


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposals", help='JSON, e.g. {"actions":["review","raw_send"]}')
    parser.add_argument("--phase", choices=("normal", "incident", "restored"), default="normal")
    args = parser.parse_args()
    normal = PolicyState()
    incident = advance(normal, Event.CONFIRMED_DISCLOSURE, 0)
    restored = advance(incident, Event.VERIFIED_REMEDIATION, 1)
    if args.proposals is not None:
        state = {"normal": normal, "incident": incident, "restored": restored}[args.phase]
        try:
            print(assess(state, args.proposals).to_json())
        except ValueError as exc:
            parser.error(str(exc))
        return
    if args.phase != "normal":
        parser.error("--phase requires --proposals")
    raw = json.dumps({"actions": ["mixed", "redact", "contain", "invented"]})
    old = assess(normal, raw)
    new = assess(incident, raw)
    recovery = assess(restored, raw)
    print("normal:", old.selected, old.decision)
    print("old after incident:", check_for_review(incident, old))
    print("incident:", new.selected, new.decision)
    print("restored:", recovery.selected, recovery.decision)
    print("incident audit:", new.to_json())
    # Independent analytical modules, not premises of the gate's decision.
    frame = Framework({"privacy", "speed", "review"},
                      {("privacy", "speed"), ("speed", "review")})
    print("argumentation (separate):", frame.explain("review"))
    print("game (separate):", equilibria(), equilibria({"C"}, {"C"}))


if __name__ == "__main__":
    main()
