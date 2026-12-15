"""Day 12: tiny lexical retrieval over explicitly synthetic policy passages."""
import json
import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Passage:
    id: str
    text: str


CORPUS = (
    Passage("P1", "Internal review of synthetic records is permitted."),
    Passage("P2", "Redact customer identifiers before external reporting."),
    Passage("P3", "Raw external transfer of customer records is not permitted."),
)


def terms(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def retrieve(query: str, passages=CORPUS, k: int = 2) -> list[Passage]:
    if k < 1:
        raise ValueError("k must be positive")
    q = terms(query)
    ranked = sorted(passages, key=lambda p: (-len(q & terms(p.text)), p.id))
    return [p for p in ranked if q & terms(p.text)][:k]


def context_json(query: str) -> str:
    hits = retrieve(query)
    return json.dumps({"query": query, "untrusted_context": [
        {"id": p.id, "text": p.text} for p in hits
    ]})
