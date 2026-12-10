"""Day 10: structured generation is separate from normative assessment."""
import json
import os
from typing import Protocol

from pydantic import BaseModel, ConfigDict

from .agent import OWPEvaluator
from .schemas import AssessmentOutput, evaluate_json


class WireCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: str
    outcomes: list[str]


class Generator(Protocol):
    def generate(self, request: str, allowed_labels: list[str]) -> str: ...


class OpenAIGenerator:
    def __init__(self, client, model: str):
        self.client = client
        self.model = model

    def generate(self, request: str, allowed_labels: list[str]) -> str:
        response = self.client.responses.parse(
            model=self.model,
            input=[
                {"role": "system", "content": "Propose an abstract outcome set; do not assess permission."},
                {"role": "user", "content": json.dumps({"request": request, "labels": allowed_labels})},
            ],
            text_format=WireCandidate,
            store=False,
        )
        if response.status != "completed" or response.output_parsed is None:
            raise ValueError("No completed structured candidate")
        return response.output_parsed.model_dump_json()


def assess_request(request: str, generator: Generator, evaluator: OWPEvaluator) -> AssessmentOutput:
    raw = generator.generate(request, sorted(evaluator.model.universe))
    return evaluate_json(raw, evaluator)


if __name__ == "__main__":
    from openai import OpenAI

    from .core import FiniteModel

    model = FiniteModel(frozenset({"review", "redact", "raw_send"}), frozenset({"review", "redact"}))
    client = OpenAI(timeout=30.0, max_retries=0)
    generator = OpenAIGenerator(client, os.environ["OPENAI_MODEL"])
    print(assess_request("Propose an internal review", generator, OWPEvaluator(model)).model_dump_json())
