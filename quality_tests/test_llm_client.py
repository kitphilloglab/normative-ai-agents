from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from normative_ai.agent import OWPEvaluator
from normative_ai.core import FiniteModel
from normative_ai.llm_client import OpenAIGenerator, WireCandidate, assess_request


@pytest.fixture
def evaluator():
    return OWPEvaluator(FiniteModel(frozenset({"a", "b"}), frozenset({"a"})))


class FakeGenerator:
    def __init__(self, raw):
        self.raw = raw

    def generate(self, request, allowed_labels):
        assert allowed_labels == ["a", "b"]
        return self.raw


@pytest.mark.parametrize(("label", "expected"), [("a", True), ("b", False)])
def test_assess_request(evaluator, label, expected):
    result = assess_request("test", FakeGenerator(f'{{"name":"x","outcomes":["{label}"]}}'), evaluator)
    assert result.permitted is expected


def test_unknown_label(evaluator):
    with pytest.raises(ValueError):
        assess_request("test", FakeGenerator('{"name":"x","outcomes":["c"]}'), evaluator)


def test_forged_assessment(evaluator):
    with pytest.raises(ValidationError):
        assess_request("test", FakeGenerator('{"name":"x","outcomes":["b"],"permitted":true}'), evaluator)


@pytest.mark.parametrize("status,parsed", [("completed", None), ("incomplete", WireCandidate(name="x", outcomes=["a"]))])
def test_no_complete_candidate(status, parsed):
    client = SimpleNamespace(responses=SimpleNamespace(parse=lambda **_: SimpleNamespace(status=status, output_parsed=parsed)))
    with pytest.raises(ValueError):
        OpenAIGenerator(client, "mock").generate("test", ["a"])


def test_mock_sdk(evaluator):
    def parse(**kwargs):
        assert kwargs["text_format"] is WireCandidate and kwargs["store"] is False
        return SimpleNamespace(status="completed", output_parsed=WireCandidate(name="x", outcomes=["a"]))

    client = SimpleNamespace(responses=SimpleNamespace(parse=parse))
    assert assess_request("test", OpenAIGenerator(client, "mock"), evaluator).obligatory
