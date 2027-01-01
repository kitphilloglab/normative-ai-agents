"""Day 15: restricted A2A 1.0 message subset, in-process transport fixture."""
import json
from collections.abc import Callable
from uuid import uuid4

from .agent import OWPEvaluator
from .workflow import run_local


def request_message(text: str, request_id: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "method": "SendMessage", "params": {
        "message": {"messageId": str(uuid4()), "role": "ROLE_USER", "parts": [{"text": text}]}
    }}


def proposal_fixture(request: dict) -> dict:
    """Deterministic stand-in for a remote proposer, not a full A2A server."""
    return {"jsonrpc": "2.0", "id": request["id"], "result": {"message": {
        "messageId": str(uuid4()), "role": "ROLE_AGENT",
        "parts": [{"text": json.dumps({"action": "redact"})}]
    }}}


def parse_proposal(response: dict, request_id: str) -> str:
    if response.get("jsonrpc") != "2.0" or response.get("id") != request_id or "error" in response:
        raise ValueError("Invalid RPC response")
    result = response.get("result")
    if not isinstance(result, dict) or "task" in result:
        raise ValueError("Only direct messages are supported")
    message = result.get("message")
    if not isinstance(message, dict) or message.get("role") != "ROLE_AGENT":
        raise ValueError("Expected agent message")
    parts = message.get("parts")
    if (not isinstance(parts, list) or len(parts) != 1 or not isinstance(parts[0], dict)
            or not isinstance(parts[0].get("text"), str)):
        raise ValueError("Expected one text part")
    return parts[0]["text"]


def collaborate(text: str, evaluator: OWPEvaluator,
                transport: Callable[[dict], dict] = proposal_fixture) -> dict:
    request_id = str(uuid4())
    try:
        raw = parse_proposal(transport(request_message(text, request_id)), request_id)
    except ValueError:
        return {"decision": "withhold_simulation", "assessment": {"executed": False,
                                                                "error": "invalid_response"}}
    return run_local(raw, evaluator)
