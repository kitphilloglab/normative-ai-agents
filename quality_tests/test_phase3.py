import json
from types import SimpleNamespace

import pytest

from normative_ai.a2a_demo import collaborate, parse_proposal, proposal_fixture, request_message
from normative_ai.agent import OWPEvaluator
from normative_ai.core import FiniteModel
from normative_ai.mcp_demo import search_policy
from normative_ai.retrieval import context_json, retrieve
from normative_ai.tool_router import dispatch, function_output
from normative_ai.workflow import build_graph, run_local


@pytest.fixture
def evaluator():
    return OWPEvaluator(FiniteModel(frozenset({"review", "redact", "raw_send"}),
                                    frozenset({"review", "redact"})))


@pytest.mark.parametrize("action,allowed", [("review", True), ("redact", True), ("raw_send", False)])
def test_tool(evaluator, action, allowed):
    result = dispatch("assess_action", json.dumps({"action": action}), evaluator)
    assert result["permitted"] is allowed and result["executed"] is False


@pytest.mark.parametrize("name,raw", [("send_email", '{}'), ("assess_action", '{"action":"unknown"}'),
                                    ("assess_action", '{"action":"review","permitted":true}')])
def test_tool_reject(evaluator, name, raw):
    with pytest.raises(ValueError):
        dispatch(name, raw, evaluator)


def test_call_id(evaluator):
    call = SimpleNamespace(type="function_call", call_id="call-1", name="assess_action",
                           arguments='{"action":"review"}')
    result = function_output(call, evaluator)
    assert result["call_id"] == "call-1" and json.loads(result["output"])["permitted"]


def test_retrieval():
    assert [p.id for p in retrieve("customer identifiers")] == ["P2", "P3"]
    assert retrieve("astronomy") == []


def test_context():
    assert json.loads(context_json("internal review"))["untrusted_context"][0]["id"] == "P1"
    assert search_policy("internal review") == context_json("internal review")


@pytest.mark.parametrize("raw,decision", [('{"action":"review"}', "human_review_required"),
                                         ('{"action":"raw_send"}', "withhold_simulation"),
                                         ('invalid', "withhold_simulation")])
def test_workflow(evaluator, raw, decision):
    result = run_local(raw, evaluator)
    assert result["decision"] == decision and result["assessment"]["executed"] is False


def test_graph_if_installed(evaluator):
    pytest.importorskip("langgraph.graph")
    graph = build_graph(evaluator)
    for raw in ['{"action":"review"}', '{"action":"raw_send"}', 'invalid']:
        assert graph.invoke({"arguments": raw}) == run_local(raw, evaluator)


def test_rpc_message():
    request = request_message("redact", "r1")
    assert request["method"] == "SendMessage"
    assert json.loads(parse_proposal(proposal_fixture(request), "r1")) == {"action": "redact"}


def test_rpc_mismatch():
    with pytest.raises(ValueError):
        parse_proposal(proposal_fixture(request_message("test", "r1")), "r2")


def test_collaboration(evaluator):
    assert collaborate("redact", evaluator)["decision"] == "human_review_required"
    assert collaborate("test", evaluator, lambda _: {"error": "invalid"})["decision"] == "withhold_simulation"
