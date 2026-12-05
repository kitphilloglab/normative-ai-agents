import pytest
from pydantic import ValidationError

from normative_ai.agent import Candidate, OWPEvaluator, assess_all
from normative_ai.core import FiniteModel
from normative_ai.schemas import CandidateInput, evaluate_json


@pytest.fixture
def evaluator():
    return OWPEvaluator(FiniteModel(frozenset({"a", "b", "c"}), frozenset({"a", "b"})))


@pytest.mark.parametrize(
    ("outcomes", "permitted", "obligatory"),
    [({"a"}, True, False), ({"a", "b"}, True, True), ({"c"}, False, False),
     ({"a", "b", "c"}, False, False)],
)
def test_assessment(evaluator, outcomes, permitted, obligatory):
    result = evaluator.assess(Candidate("proposal", frozenset(outcomes)))
    assert (result.permitted, result.obligatory) == (permitted, obligatory)


@pytest.mark.parametrize("raw", [
    '{"name":" ","outcomes":["a"]}',
    '{"name":"x","outcomes":[]}',
    '{"name":"x","outcomes":[1]}',
    '{"name":"x","outcomes":["a"],"permitted":true}',
    '{"name":"x","outcomes":[" "]}',
    'not json',
])
def test_invalid_json(raw):
    with pytest.raises(ValidationError):
        CandidateInput.model_validate_json(raw)


def test_json_success(evaluator):
    result = evaluate_json('{"name":"review","outcomes":["a"]}', evaluator)
    assert result.model_dump() == {"name": "review", "permitted": True, "obligatory": False}


def test_unknown_outcome(evaluator):
    with pytest.raises(ValueError):
        evaluate_json('{"name":"x","outcomes":["unknown"]}', evaluator)


def test_batch(evaluator):
    results = assess_all(evaluator, [Candidate("x", frozenset({"a"})),
                                     Candidate("y", frozenset({"c"}))])
    assert [r.permitted for r in results] == [True, False]


def test_no_blank_name():
    with pytest.raises(ValueError):
        Candidate(" ", frozenset({"a"}))
