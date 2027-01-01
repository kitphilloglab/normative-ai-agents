import unittest
from fractions import Fraction
from itertools import combinations

from normative_ai.agent import Candidate
from normative_ai.argumentation import Framework
from normative_ai.core import FiniteModel
from normative_ai.gate import ActionSpec, choose
from normative_ai.model_check import inspect_model
from normative_ai.norm_update import Event, Phase, PolicyState, advance
from normative_ai.strategic import best_responses, equilibria


class ModelTests(unittest.TestCase):
    def test_all_nonempty_ideals_of_three_outcomes(self):
        world = {"a", "b", "c"}
        for size in range(1, 4):
            for ideal in combinations(sorted(world), size):
                with self.subTest(ideal=ideal):
                    report = inspect_model(FiniteModel(world, ideal))
                    self.assertEqual(report.extensions, 8)
                    self.assertEqual(report.permissions, 2 ** size - 1)
                    self.assertEqual(report.obligations, 1)
                    self.assertEqual(report.weakest, (frozenset(ideal),))
                    self.assertTrue(report.definition_agrees)
                    self.assertEqual(report.ross_witness is not None, size < 3)

    def test_limit(self):
        with self.assertRaises(ValueError):
            inspect_model(FiniteModel({str(i) for i in range(13)}, {"0"}))


class GateTests(unittest.TestCase):
    def setUp(self):
        self.model = FiniteModel({"review", "redact", "raw"}, {"review", "redact"})
        self.catalog = [
            ActionSpec(Candidate("review", {"review"}), 2),
            ActionSpec(Candidate("redact", {"redact"}), 5),
            ActionSpec(Candidate("raw", {"raw"}), 99),
            ActionSpec(Candidate("mixed", {"review", "raw"}), 100),
        ]

    def test_filter_before_rank(self):
        result = choose(self.model, self.catalog, ["raw", "mixed", "redact", "review"])
        self.assertEqual(result.selected, "redact")
        self.assertEqual(result.decision, "human_review_required")
        self.assertFalse(result.executed)
        self.assertFalse(result.records[1].permitted)

    def test_withhold_when_no_permitted_action(self):
        result = choose(self.model, self.catalog, ["raw", "invented"])
        self.assertIsNone(result.selected)
        self.assertEqual(result.decision, "withhold_simulation")
        self.assertEqual(result.records[1].reason, "unknown_action")

    def test_empty_proposals(self):
        self.assertIsNone(choose(self.model, self.catalog, []).selected)

    def test_deterministic_tie_and_duplicates(self):
        catalog = self.catalog + [ActionSpec(Candidate("alpha", {"review"}), 5)]
        result = choose(self.model, catalog, ["redact", "alpha", "redact"])
        self.assertEqual(result.selected, "alpha")
        self.assertEqual(len(result.records), 2)

    def test_invalid_catalog(self):
        for catalog in [self.catalog * 2,
                        [ActionSpec(Candidate("empty", set()), 1)],
                        [ActionSpec(Candidate("unknown", {"other"}), 1)]]:
            with self.subTest(catalog=catalog), self.assertRaises(ValueError):
                choose(self.model, catalog, [])

    def test_malformed_proposals(self):
        for value in ["raw", [42]]:
            with self.assertRaises(ValueError):
                choose(self.model, self.catalog, value)


class UpdateTests(unittest.TestCase):
    def test_transition_and_recovery(self):
        normal = PolicyState()
        incident = advance(normal, Event.CONFIRMED_DISCLOSURE, 0)
        self.assertEqual(incident.phase, Phase.INCIDENT)
        self.assertEqual(incident.revision, 1)
        self.assertTrue(incident.model.obligatory({"contain", "notify"}))
        self.assertFalse(incident.model.permitted({"redact"}))
        self.assertTrue(normal.model.permitted({"redact"}))
        restored = advance(incident, Event.VERIFIED_REMEDIATION, 1)
        self.assertEqual(restored.phase, Phase.NORMAL)
        self.assertEqual(restored.revision, 2)
        self.assertEqual(restored.history, (Event.CONFIRMED_DISCLOSURE,
                                           Event.VERIFIED_REMEDIATION))

    def test_stale_revision_rejected(self):
        incident = advance(PolicyState(), Event.CONFIRMED_DISCLOSURE, 0)
        with self.assertRaises(ValueError):
            advance(incident, Event.VERIFIED_REMEDIATION, 0)

    def test_invalid_event_rejected(self):
        with self.assertRaises(ValueError):
            advance(PolicyState(), Event.VERIFIED_REMEDIATION, 0)
        with self.assertRaises(ValueError):
            advance(PolicyState(), "confirmed_disclosure", 0)


class ArgumentTests(unittest.TestCase):
    def test_chain_rounds_and_defense(self):
        frame = Framework({"a", "b", "c"}, {("a", "b"), ("b", "c")})
        labels = frame.grounded()
        self.assertEqual(labels.accepted, {"a", "c"})
        self.assertEqual(labels.rejected, {"b"})
        self.assertEqual(labels.rounds, (frozenset({"a"}), frozenset({"c"})))
        self.assertEqual(frame.explain("c"), {"label": "accepted", "round": 2,
                                             "defenders": {"b": ["a"]}})
        self.assertEqual(frame.explain("b")["accepted_attackers"], ["a"])

    def test_cycle_undecided(self):
        frame = Framework({"a", "b"}, {("a", "b"), ("b", "a")})
        self.assertEqual(frame.grounded().undecided, {"a", "b"})
        self.assertEqual(frame.explain("a")["label"], "undecided")

    def test_self_attack_and_isolated(self):
        frame = Framework({"a", "b"}, {("a", "a")})
        self.assertEqual(frame.grounded().accepted, {"b"})
        self.assertEqual(frame.grounded().undecided, {"a"})

    def test_empty_framework(self):
        self.assertEqual(Framework(set(), set()).grounded().accepted, set())

    def test_unknown_endpoint(self):
        with self.assertRaises(ValueError):
            Framework({"a"}, {("a", "b")})


class GameTests(unittest.TestCase):
    def test_unrestricted_equilibrium(self):
        self.assertEqual(equilibria(), (("D", "D"),))

    def test_two_sided_constraint(self):
        self.assertEqual(equilibria({"C"}, {"C"}), (("C", "C"),))

    def test_one_sided_constraint(self):
        self.assertEqual(equilibria({"C"}), (("C", "D"),))

    def test_beliefs_and_best_responses(self):
        for player in (0, 1):
            for p in (Fraction(0), Fraction(3, 4), Fraction(1)):
                belief = {"C": p, "D": 1-p}
                self.assertEqual(best_responses(player, belief), ("D",))
                self.assertEqual(best_responses(player, belief, {"C"}), ("C",))

    def test_bad_belief_and_options(self):
        with self.assertRaises(ValueError):
            best_responses(0, {"C": Fraction(1), "D": Fraction(1)})
        with self.assertRaises(ValueError):
            equilibria(set())


if __name__ == "__main__":
    unittest.main()
