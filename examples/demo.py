"""Run from the repository root: python -m examples.demo."""
from normative_ai import FiniteModel


def main() -> None:
    model = FiniteModel(
        universe=frozenset({"internal_review", "redacted_report", "raw_external_send"}),
        ideal=frozenset({"internal_review", "redacted_report"}),
    )
    propositions = {
        "internal_review": {"internal_review"},
        "redacted_report": {"redacted_report"},
        "raw_external_send": {"raw_external_send"},
        "review_or_redact": {"internal_review", "redacted_report"},
        "review_or_redact_or_send": set(model.universe),
    }
    print(f"{'proposition':32} {'P':5} {'O':5}")
    for name, ext in propositions.items():
        print(f"{name:32} {str(model.permitted(ext)):5} {str(model.obligatory(ext)):5}")


if __name__ == "__main__":
    main()
