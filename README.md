# Normative AI Agents | LogicKit

**From Logic to Intelligent Systems.**

A research prototype exploring explicit normative reasoning for LLM-based multi-agent systems.

- Project: LogicKit / Project 001
- Research initiative: Junya Kitazono（北園純也）
- Technical articles: [Zenn / LogicKit](https://zenn.dev/logickit)
- Status: finite-model prototype and offline structured-generation integration (Day 10)

## Research question

Can an explicit normative reasoning layer improve policy compliance, adaptation to changed circumstances, and faithful explanations of decisions in LLM-based multi-agent systems, while preserving task completion?

The project develops ideas from 北園純也「機械倫理の論理的基礎」, especially sections 3-3–3-6. Its three design objectives are:

| Objective | Description |
|---|---|
| R1 | Explicit and verifiable norms |
| R2 | Dynamic adaptation of normative states |
| R3 | Integration with strategic rationality |

## Current implementation

The initial implementation is an extensional fragment of obligation as weakest permission (OWP). At a single evaluation state, let `W` be a finite universe, `I` a nonempty subset of ideal outcomes, and `X` the extension of a proposition.

- Strong permission `P(X)`: `X` is nonempty and `X ⊆ I`.
- Obligation `O(X)`: `X = I`.

`FiniteModel` validates its input and evaluates these two predicates. This is a restricted semantics, not a general formula parser, full modal model checker, or practical policy engine. Non-permission is not automatically prohibition; a prohibition operator is not implemented.

## Quick start

Python 3.11+ is intended. No third-party Python dependencies are required for Day 01.

```bash
python --version
python -m examples.demo
python -m unittest discover -s tests -v
```

Run these commands from the repository root. On Windows, use `py` if `python` is not available.

Example output:

```text
proposition                      P     O
internal_review                  True  False
redacted_report                  True  False
raw_external_send                False False
review_or_redact                 True  True
review_or_redact_or_send         False False
```

The example uses mutually exclusive abstract outcome labels and an explicitly stipulated ideal set. It does not process actual customer data or execute an external action.

## Repository layout

```text
normative-ai-agents/
├── articles/                 # Zenn article source
├── normative_ai/              # finite-model semantics
│   ├── __init__.py
│   └── core.py
├── examples/demo.py           # reproducible example
├── tests/test_core.py         # unit tests
├── .github/workflows/tests.yml
├── .gitignore
└── README.md
```

## Proposed architecture

```mermaid
flowchart TD
    U[User request] --> A[LLM agents: candidate generation]
    A --> N[Explicit normative reasoning layer]
    N --> D[Decision and human approval]
    D --> E[Simulated execution and audit log]
    S[Policy and contextual state] --> N
    E --> S
```

The finite-model predicates, typed evaluator, input validation, and structured-generation adapter are implemented. The adapter has been tested with mock responses only; live API communication, tool execution, policy grounding, dynamic state updates and agent collaboration remain planned.

## Roadmap

| Stage | Target |
|---|---|
| 01 | Python environment, types, tests, and CI |
| 02 | ML/DL fundamentals and structured LLM output |
| 03 | Tool calling, LangGraph, and agent collaboration |
| 04 | OWP, normative filters, dynamic updates, and argumentation |
| 05 | Integrated sandbox PoC, benchmark, documentation |

Evaluation plan: compare an LLM-only baseline, a prompt-based policy baseline, and a formally constrained agent on common synthetic cases. Measure compliance, task completion, unnecessary refusals, explanation fidelity, and latency. No comparative results are claimed yet.

## Validation and limitations

- Initial validation in the AI-assisted development environment: Python 3.13.5, eight unit tests passed.
- Hosted CI results can be checked in the Actions tab.
- The code is a research prototype, not a production compliance or ethics solution. Correctness depends on the stipulated model and ideal set. Natural-language grounding is outside its current scope.
- Initial implementation and documentation were prepared with ChatGPT assistance; independent review and reproduction by the maintainer are still needed.
- License: to be selected by the maintainer before granting reuse rights. No open-source license has been selected yet.

## References

- 北園純也「機械倫理の論理的基礎」『専修社会科学論集』第45号、第3節（校正済原稿に基づく）。
- Anglberger, A. J. J., Gratzl, N., & Roy, O. (2015). Obligation, Free Choice, and the Logic of Weakest Permissions. *The Review of Symbolic Logic*, 8(4), 807–827.
- Roy, O., Anglberger, A. J. J., & Gratzl, N. (2012). The Logic of Obligation as Weakest Permission. In *Deontic Logic in Computer Science (DEON 2012)*, 139–150. Springer.


## Phase 2 — Days 06–10

| Day | Implementation | Article |
|---|---|---|
| 06 | [NumPy linear regression](learning/linear_regression.py) | [Day 06](articles/logickit-normative-ai-agents-06.md) |
| 07 | [PyTorch nonlinear classifier](learning/neural_network.py) | [Day 07](articles/logickit-normative-ai-agents-07.md) |
| 08 | [Causal attention](learning/attention.py) | [Day 08](articles/logickit-normative-ai-agents-08.md) |
| 09 | [Tiny decoder](learning/tiny_lm.py) | [Day 09](articles/logickit-normative-ai-agents-09.md) |
| 10 | [Structured-generation adapter](normative_ai/llm_client.py) | [Day 10](articles/logickit-normative-ai-agents-10.md) |

The learning modules are educational experiments, not runtime requirements of the normative engine. To run them, create a separate virtual environment, activate it and install the optional dependencies:

```bash
python -m pip install -r requirements-phase2.txt
python -m learning.linear_regression
python -m learning.neural_network
python -m learning.attention
python -m learning.tiny_lm
python -m pytest -q quality_tests/test_learning.py quality_tests/test_llm_client.py
```

Local CPU verification (Python 3.13.5, NumPy 2.3.5, PyTorch 2.10.0+cpu, Pydantic 2.13.5): regression test MSE 0.0100; synthetic XNOR classification accuracy 155/160; tiny decoder generated 'abc abc abc ' from a toy repeating sequence. Eleven new tests passed in a local reconstruction of the relevant modules. These are not real-world or LLM performance benchmarks.

The existing core CI may skip optional ML tests if NumPy or PyTorch is absent. The optional dependency file is not a lock file. No hosted CI, live API call, or service-side schema acceptance is claimed for Phase 2. For an opt-in live API demo, set OPENAI_API_KEY and OPENAI_MODEL securely, then run `python -m normative_ai.llm_client`. Charges may apply. No external actions are executed by this prototype.
