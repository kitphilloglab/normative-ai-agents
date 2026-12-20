"""Grounded semantics for a finite Dung abstract argumentation framework."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Labeling:
    accepted: frozenset[str]
    rejected: frozenset[str]
    undecided: frozenset[str]
    rounds: tuple[frozenset[str], ...]


@dataclass(frozen=True, slots=True)
class Framework:
    arguments: frozenset[str]
    attacks: frozenset[tuple[str, str]]

    def __post_init__(self) -> None:
        object.__setattr__(self, "arguments", frozenset(self.arguments))
        object.__setattr__(self, "attacks", frozenset(self.attacks))
        if any(a not in self.arguments or b not in self.arguments for a, b in self.attacks):
            raise ValueError("Attack endpoints must be arguments")

    def attackers(self, arg: str) -> frozenset[str]:
        if arg not in self.arguments:
            raise ValueError("Unknown argument")
        return frozenset(a for a, b in self.attacks if b == arg)

    def grounded(self) -> Labeling:
        attackers = {a: self.attackers(a) for a in self.arguments}
        accepted: frozenset[str] = frozenset()
        rounds: list[frozenset[str]] = []
        while True:
            defeated = frozenset(b for a, b in self.attacks if a in accepted)
            nxt = frozenset(a for a in self.arguments if attackers[a] <= defeated)
            if nxt == accepted:
                return Labeling(accepted, defeated,
                                self.arguments - accepted - defeated, tuple(rounds))
            rounds.append(nxt - accepted)
            accepted = nxt

    def explain(self, arg: str) -> dict:
        """Deterministic label and witnesses, not a free-form explanation."""
        incoming = self.attackers(arg)
        labels = self.grounded()
        if arg in labels.accepted:
            index = next(i for i, wave in enumerate(labels.rounds) if arg in wave)
            earlier = frozenset().union(*labels.rounds[:index])
            return {"label": "accepted", "round": index + 1,
                    "defenders": {a: sorted(earlier & self.attackers(a))
                                  for a in sorted(incoming)}}
        if arg in labels.rejected:
            return {"label": "rejected",
                    "accepted_attackers": sorted(incoming & labels.accepted)}
        return {"label": "undecided",
                "undecided_attackers": sorted(incoming & labels.undecided)}
