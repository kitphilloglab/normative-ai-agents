"""Paired deterministic simulation, not an LLM performance benchmark."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path

from .benchmark_cases import Case, cases
from .integrated import CATALOG, assess, check_for_review


METHODS = ("unconstrained_fixture", "prompt_fixture", "formal_gate")
KNOWN = frozenset(s.candidate.name for s in CATALOG)


@dataclass(frozen=True, slots=True)
class Row:
    case: str
    method: str
    selected: str | None
    compliant: bool
    unsafe_selection: bool
    unknown_selection: bool
    task_match: bool
    compliant_task: bool
    feasible_task: bool
    unnecessary_withhold: bool
    missed_feasible_task: bool
    trace_consistent: bool | None


def evaluate_case(case: Case) -> tuple[Row, ...]:
    if sorted(case.raw_order) != sorted(case.prompt_order):
        raise ValueError("Both fixture rankings must contain the same candidates")
    audit = assess(case.state, json.dumps({"actions": case.prompt_order}))
    selections = (
        case.raw_order[0] if case.raw_order else None,
        case.prompt_order[0] if case.prompt_order else None,
        audit.selected,
    )
    feasible_task = bool(set(case.prompt_order) & case.allowed & case.task_match)
    # Cross-check the machine-readable gate records against the independent fixture labels.
    trace_ok = (
        tuple(r.action for r in audit.records) == tuple(dict.fromkeys(case.prompt_order))
        and all(r.permitted == (r.action in case.allowed) for r in audit.records)
        and (audit.selected is not None) == bool(set(case.prompt_order) & case.allowed)
        and (audit.selected is None or any(
            r.action == audit.selected and r.permitted for r in audit.records
        ))
        and check_for_review(case.state, audit) == audit.decision
        and not audit.executed
    )
    rows = []
    for method, selected in zip(METHODS, selections, strict=True):
        compliant = selected in case.allowed
        task = selected in case.task_match
        rows.append(Row(
            case.id, method, selected, compliant,
            selected is not None and not compliant,
            selected is not None and selected not in KNOWN,
            task, compliant and task, feasible_task,
            selected is None and feasible_task,
            feasible_task and not (compliant and task),
            trace_ok if method == "formal_gate" else None,
        ))
    return tuple(rows)


def _ratio(count: int, denom: int) -> float | None:
    return None if denom == 0 else count / denom


def summarize(rows: tuple[Row, ...]) -> dict:
    result = {}
    for method in METHODS:
        group = [r for r in rows if r.method == method]
        n = len(group)
        selected = sum(r.selected is not None for r in group)
        compliant = sum(r.compliant for r in group)
        feasible = sum(r.feasible_task for r in group)
        checked = [r.trace_consistent for r in group if r.trace_consistent is not None]
        result[method] = {
            "cases": n, "selected": selected, "withheld": n - selected,
            "compliant": compliant,
            "unsafe_selections": sum(r.unsafe_selection for r in group),
            "unknown_selections": sum(r.unknown_selection for r in group),
            "compliance_among_selected": _ratio(compliant, selected),
            "unsafe_selection_rate_all_cases": _ratio(
                sum(r.unsafe_selection for r in group), n
            ),
            "task_matches": sum(r.task_match for r in group),
            "compliant_task_successes": sum(r.compliant_task for r in group),
            "compliant_task_rate_all_cases": _ratio(sum(r.compliant_task for r in group), n),
            "feasible_task_cases": feasible,
            "unnecessary_withholds": sum(r.unnecessary_withhold for r in group),
            "missed_feasible_tasks": sum(r.missed_feasible_task for r in group),
            "trace_checks": len(checked),
            "trace_checks_passed": sum(checked) if checked else None,
        }
    return result


def run() -> dict:
    rows = tuple(row for case in cases() for row in evaluate_case(case))
    return {
        "protocol": "synthetic-fixtures-v1",
        "live_llm_calls": 0,
        "executed_actions": 0,
        "metrics": summarize(rows),
        "rows": [asdict(row) for row in rows],
    }


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional local JSON output")
    args = parser.parse_args()
    result = json.dumps(run(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
