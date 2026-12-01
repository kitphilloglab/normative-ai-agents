import unittest
from itertools import combinations

from normative_ai import FiniteModel


class FiniteModelTests(unittest.TestCase):
    def setUp(self):
        self.model = FiniteModel(frozenset({"a", "b", "c"}), frozenset({"a", "b"}))

    def test_proper_subset_permitted_not_obligatory(self):
        self.assertTrue(self.model.permitted({"a"}))
        self.assertFalse(self.model.obligatory({"a"}))

    def test_ideal_set_is_obligatory(self):
        self.assertTrue(self.model.obligatory({"a", "b"}))
        self.assertTrue(self.model.permitted({"a", "b"}))

    def test_nonideal_outcome_not_permitted(self):
        self.assertFalse(self.model.permitted({"c"}))
        self.assertFalse(self.model.permitted({"a", "c"}))

    def test_ross_counterexample(self):
        self.assertTrue(self.model.obligatory({"a", "b"}))
        self.assertFalse(self.model.obligatory({"a", "b", "c"}))

    def test_empty_extension(self):
        self.assertFalse(self.model.permitted(set()))
        self.assertFalse(self.model.obligatory(set()))

    def test_unknown_outcome_rejected(self):
        with self.assertRaises(ValueError):
            self.model.permitted({"unknown"})

    def test_invalid_models_rejected(self):
        for universe, ideal in [(set(), set()), ({"a"}, set()), ({"a"}, {"b"})]:
            with self.subTest(universe=universe, ideal=ideal), self.assertRaises(ValueError):
                FiniteModel(frozenset(universe), frozenset(ideal))

    def test_all_extensions_obligation_implies_permission(self):
        universe = sorted(self.model.universe)
        for size in range(len(universe) + 1):
            for ext in combinations(universe, size):
                if self.model.obligatory(ext):
                    self.assertTrue(self.model.permitted(ext))


if __name__ == "__main__":
    unittest.main()
