"""Day 13: explicit state transitions, with an optional LangGraph adapter."""
from typing import TypedDict

from .agent import OWPEvaluator
from .tool_router import dispatch


class State(TypedDict, total=False):
    arguments: str
    assessment: dict
    decision: str


def assess_node(state: State, evaluator: OWPEvaluator) -> dict:
    try:
        return {"assessment": dispatch("assess_action", state["arguments"], evaluator)}
    except (ValueError, KeyError):
        return {"assessment": {"error": "invalid_candidate", "executed": False}}


def route(state: State) -> str:
    if state.get("assessment", {}).get("permitted") is True:
        return "review"
    return "stop"


def review_node(state: State) -> dict:
    return {"decision": "human_review_required"}


def stop_node(state: State) -> dict:
    return {"decision": "withhold_simulation"}


def run_local(arguments: str, evaluator: OWPEvaluator) -> State:
    state: State = {"arguments": arguments}
    state.update(assess_node(state, evaluator))
    state.update(review_node(state) if route(state) == "review" else stop_node(state))
    return state


def build_graph(evaluator: OWPEvaluator):
    from langgraph.graph import END, START, StateGraph

    graph = StateGraph(State)
    graph.add_node("assess", lambda state: assess_node(state, evaluator))
    graph.add_node("review", review_node)
    graph.add_node("stop", stop_node)
    graph.add_edge(START, "assess")
    graph.add_conditional_edges("assess", route, {"review": "review", "stop": "stop"})
    graph.add_edge("review", END)
    graph.add_edge("stop", END)
    return graph.compile()
