"""Day 11: allowlisted, read-only simulated function tool."""
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict

from .agent import OWPEvaluator
from .schemas import evaluate_json


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["review", "redact", "raw_send"]


TOOL = {
    "type": "function",
    "name": "assess_action",
    "description": "Evaluate a simulated action; never execute it.",
    "strict": True,
    "parameters": ToolArgs.model_json_schema(),
}


def dispatch(name: str, raw: str, evaluator: OWPEvaluator) -> dict:
    if name != "assess_action":
        raise ValueError("Unknown tool")
    args = ToolArgs.model_validate_json(raw)
    candidate = json.dumps({"name": args.action, "outcomes": [args.action]})
    result = evaluate_json(candidate, evaluator)
    return {**result.model_dump(), "executed": False}


def function_output(call, evaluator: OWPEvaluator) -> dict:
    if call.type != "function_call" or not call.call_id:
        raise ValueError("Invalid function call")
    try:
        result = dispatch(call.name, call.arguments, evaluator)
    except ValueError:
        result = {"error": "invalid_tool_request", "executed": False}
    return {"type": "function_call_output", "call_id": call.call_id,
            "output": json.dumps(result)}
