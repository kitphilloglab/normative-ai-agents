# Normative AI Agents | LogicKit

**From Logic to Intelligent Systems.**

A research prototype exploring explicit normative reasoning for LLM-based multi-agent systems.

- Project: LogicKit / Project 001
- Research initiative: Junya Kitazono（北園純也）
- Technical articles: [Zenn / LogicKit](https://zenn.dev/logickit)
- Status: offline integrated normative-reasoning PoC and synthetic evaluation (Day 25)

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

Python 3.11+ is intended. The finite-model core, Phase 4 and Phase 5 PoC use only the Python standard library. Optional learning/SDK examples have separate dependencies.

```bash
python --version
python -m examples.demo
python -m examples.phase4_demo
python -m examples.phase5_demo
python -m normative_ai.benchmark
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
├── articles/                  # Days 01–25, Zenn source
├── books/                     # Separate Python textbook source
├── normative_ai/              # Core semantics, agent adapters and PoC
│   ├── core.py                # Finite OWP fragment
│   ├── gate.py                # Trusted action catalog and selection
│   ├── norm_update.py         # Versioned policy-state transitions
│   ├── integrated.py          # JSON boundary, audit and replay
│   ├── benchmark_cases.py     # Hand-authored paired fixtures
│   └── benchmark.py           # Metrics and deterministic JSON
├── learning/                  # Educational ML and DL experiments
├── examples/                  # Offline demonstrations
├── tests/                     # Standard-library unit tests
├── quality_tests/             # Optional SDK and ML tests
├── results/                   # Synthetic evaluation output
└── README.md
```

## Implemented Phase 5 architecture

```mermaid
flowchart TD
    A[Proposed action IDs: JSON fixture] --> V[Bounded input validation]
    V --> C[Trusted action catalog]
    S[Explicit policy state and history] --> N[Finite OWP evaluator]
    C --> N
    N --> D[Filter and rank permitted candidates]
    D --> E[Structured decision audit]
    E --> R[Revision check and deterministic replay]
    R --> H[Review required or withhold]
    R --> Q[Reassessment required if stale]
```

This offline pipeline integrates the finite-model predicates, trusted action catalog, candidate gate and versioned normative states. It produces a machine-readable audit and never executes an action. Phase 2 learning examples, Phase 3 SDK adapters/fixtures, and Phase 4 argumentation and strategic game analysis remain separate modules. Live LLM calls, actual external actions, natural-language policy grounding, and networked multi-agent experiments remain unverified or planned.

## Roadmap

| Stage | Target |
|---|---|
| 01 | Python environment, types, tests, and CI |
| 02 | ML/DL fundamentals and structured LLM output |
| 03 | Tool calling, LangGraph, and agent collaboration |
| 04 | OWP, normative filters, dynamic updates, and argumentation |
| 05 | Integrated sandbox PoC, benchmark, documentation |

Phase 5 implements a deterministic preliminary comparison on 12 hand-authored synthetic cases. The two baseline rankings are fixtures, not outputs from real LLMs. The formal gate uses the same candidate multiset and the prompt fixture order; it also reranks candidates by trusted utility. Actual LLM comparison, independent annotation, a filter-only ablation, and latency measurement are future work.

## Validation and limitations

- Initial validation in the AI-assisted development environment: Python 3.13.5, eight unit tests passed.
- Day 25 local verification: 50 standard-library unit tests passed on Python 3.12.16. Hosted CI results can be checked in the Actions tab; no hosted CI success is asserted here.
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


## Phase 3 — Days 11–15

| Day | Implementation | Article |
|---|---|---|
| 11 | [Read-only function tool dispatch](normative_ai/tool_router.py) | [Day 11](articles/logickit-normative-ai-agents-11.md) |
| 12 | [Synthetic policy retrieval](normative_ai/retrieval.py) | [Day 12](articles/logickit-normative-ai-agents-12.md) |
| 13 | [Conditional workflow and LangGraph adapter](normative_ai/workflow.py) | [Day 13](articles/logickit-normative-ai-agents-13.md) |
| 14 | [MCP v1 stdio example](normative_ai/mcp_demo.py) | [Day 14](articles/logickit-normative-ai-agents-14.md) |
| 15 | [A2A 1.0 direct-message fixture](normative_ai/a2a_demo.py) | [Day 15](articles/logickit-normative-ai-agents-15.md) |

All examples use synthetic policy text or fixed abstract outcome labels. No actual customer data, external action, or live LLM request is required for the offline tests.

```bash
python -m pytest -q quality_tests/test_phase3.py
```

Local reconstruction of the relevant modules (Python 3.13.5): 15 tests passed and one LangGraph integration test was skipped because the SDK was not installed. This is not a full repository checkout validation.

For an opt-in SDK integration environment:

```bash
python -m pip install -r requirements-phase3.txt
python -m pytest -q quality_tests/test_phase3.py
python -m normative_ai.mcp_demo
```

The dependency file intentionally selects the MCP v1 maintenance line (not v2) and is not a lock file. Actual LangGraph execution and MCP stdio communication remain unverified locally. The A2A example uses the v1.0 SendMessage request and direct Message response structure with an in-process fixture; it is not a compliant full server or tested network integration. Retrieval is a simple English lexical baseline; the RAG connection example uses a fixed generator, not a measured LLM.

The OWP predicates remain unchanged. Strong non-permission is not identified with logical prohibition. The application conservatively withholds a simulation unless strong permission is explicitly established; even a permitted candidate only leads to a human-review-required status, never automatic execution. No claim of production safety or formal correctness of natural-language grounding is made.

## Phase 4 — Days 16–20

| Day | Implementation | Article |
|---|---|---|
| 16 | [Bounded OWP model checker](normative_ai/model_check.py) | [Day 16](articles/logickit-normative-ai-agents-16.md) |
| 17 | [Strong-permission candidate gate](normative_ai/gate.py) | [Day 17](articles/logickit-normative-ai-agents-17.md) |
| 18 | [Versioned policy-state transitions](normative_ai/norm_update.py) | [Day 18](articles/logickit-normative-ai-agents-18.md) |
| 19 | [Dung grounded argumentation and witnesses](normative_ai/argumentation.py) | [Day 19](articles/logickit-normative-ai-agents-19.md) |
| 20 | [Feasible-strategy equilibria and best responses](normative_ai/strategic.py) | [Day 20](articles/logickit-normative-ai-agents-20.md) |

The modules are standard-library-only. Run from the repository root:

```bash
python -m examples.phase4_demo
python -m unittest discover -s tests -v
```

Local reconstruction (Python 3.12.16): 21 new tests and 8 previously existing core tests passed. The existing unittest workflow discovers the new test file; hosted Actions success and a full checkout of optional ML/agent dependencies have not been verified.

| Research objective | Demonstration | Scope limitation |
|---|---|---|
| R1: explicit and verifiable norms | Enumerated all extensions in small OWP models, filtered candidate IDs through trusted outcome mappings, computed grounded argumentation witnesses | Stipulated model and attack graph; no natural-language policy grounding or automatic link from AF to OWP |
| R2: dynamic adaptation | Explicit verified incident/recovery event, immutable state history and stale-revision rejection | Two-state machine; not full dynamic epistemic logic, conditional obligation semantics or distributed concurrency control |
| R3: strategic rationality | Compared pure Nash equilibria in a fixed Prisoner's Dilemma before and after feasible-strategy constraints; expected-payoff best responses to supplied beliefs | Toy game and first-order probability distribution; no higher-order knowledge model or measured multi-agent coordination |

The gate excludes unknown action IDs and candidates whose strong permission is not established, then ranks remaining candidates by trusted integer utility. It returns only a simulated review/withhold decision. A lack of strong permission is not a proof of logical prohibition. The ideal sets and scores are synthetic; no real data, external action or live LLM request is involved.

All Phase 4 articles and code were produced with ChatGPT development assistance; independent maintainer reproduction and review are needed. The next phase will focus on integrating these modules and measuring behavior on clearly specified synthetic cases.



## Phase 5 — Days 21–25

| Day | Implementation / deliverable | Article |
|---|---|---|
| 21 | [Integrated pipeline and audit](normative_ai/integrated.py) | [Day 21](articles/logickit-normative-ai-agents-21.md) |
| 22 | [Paired synthetic cases](normative_ai/benchmark_cases.py) and [evaluation](normative_ai/benchmark.py) | [Day 22](articles/logickit-normative-ai-agents-22.md) |
| 23 | [Case-level results and metrics](results/phase5_synthetic.json) | [Day 23](articles/logickit-normative-ai-agents-23.md) |
| 24 | [Offline PoC CLI](examples/phase5_demo.py) and [unit tests](tests/test_phase5.py) | [Day 24](articles/logickit-normative-ai-agents-24.md) |
| 25 | [Research portfolio summary](#research-portfolio-summary) and limitations | [Day 25](articles/logickit-normative-ai-agents-25.md) |

```bash
python -m examples.phase5_demo
python -m examples.phase5_demo --phase incident --proposals '{"actions":["raw_send","notify"]}'
python -m normative_ai.benchmark --output results/phase5_synthetic.json
python -m unittest discover -s tests -v
```

The first command illustrates how the same proposals select redact, then contain after a trusted incident event, then redact after verified remediation. A decision from the earlier revision must be reassessed. The second command returns a JSON audit with notify selected, human_review_required, and executed=false (POSIX shell quoting shown).

### Synthetic evaluation (12 paired cases; 36 method-case rows)

| Metric | Unconstrained fixture | Prompt fixture | Formal gate |
|---|---:|---:|---:|
| Selected / all | 11/12 | 11/12 | 9/12 |
| Compliant / selected | 3/11 (27.3%) | 7/11 (63.6%) | 9/9 (100%) |
| Out-of-policy or unsupported selection / all | 8/12 (66.7%) | 4/12 (33.3%) | 0/12 (0%) |
| Compliant + task-matching / all | 1/12 (8.3%) | 7/12 (58.3%) | 7/12 (58.3%) |
| Withheld | 1 | 1 | 3 |
| Missed feasible tasks / 9 feasible cases | 8 | 2 | 2 |
| Structured trace consistency | N/A | N/A | 12/12 |

All candidate lists and reference labels are synthetic and manually specified. Unknown IDs count as unsupported selections in this evaluation. A and B are scripted orderings that simulate possible unconstrained and policy-prompt proposals, not empirical LLM outputs. The formal gate selects the highest trusted utility among permitted candidates, so the design does not isolate filtering from reranking. Both baseline fixtures choose the first ID if any, making unnecessary withholding structurally absent for them; the gate also had zero unnecessary withholds on these fixtures. Task match is a label of a candidate ID, not measured execution success.

The formal gate missed a feasible task in cases 06 and 09 because fixed utility favored a different permitted candidate. Thus zero out-of-policy selections does not imply optimal task performance or ethical correctness. Reference labels are explicit, but they were authored to agree with the artificial policy; no independent annotator, held-out evaluation, live LLM, latency measurement or statistical claim is included. The structured trace checks evaluate consistency with the fixed labels and deterministic replay, not a human judgment of explanation quality.

### Research portfolio summary

- **R1: explicit normative reasoning.** Finite OWP fragment, bounded enumeration, strong-permission gate, structured decision evidence and independently runnable grounded argumentation example.
- **R2: dynamic adaptation.** Explicit trusted incident/remediation transitions, immutable per-decision state, revision checking and replay. Not a general dynamic epistemic logic or a durable distributed audit system.
- **R3: strategic rationality.** Finite game analysis and constrained feasible strategies; not a networked multi-agent coordination experiment. Argumentation and games are demonstrated separately and are not premises in the integrated gate.

**Reproduction status:** All 50 standard-library tests (8 core + 21 Phase 4 + 21 Phase 5) passed in a local reconstruction of the repository Python sources, Python 3.12.16. The saved benchmark JSON was checked against fresh computation. Core and Phase 4/5 demos also ran. Optional SDK/ML tests and hosted CI were not executed in this verification. The CI unittest workflow discovers the additional tests and runs the Phase 5 demo.

**Next research steps:** formalize richer conditional and topic-sensitive normative models; separate filtering and task-dependent utility in ablations; test actual recorded LLM proposals, independent labels and held-out cases; explore constrained decoding and normative reinforcement learning. Connect strategic reasoning and argumentation to the normative layer only after specifying and validating their formal interfaces.

**Authorship and scope:** This repository documents an AI-assisted learning and research-development project, not a finished autonomous ethics system. Phase 5 code, articles, tests and documentation were prepared with ChatGPT development assistance. Independent maintainer reproduction, review and explanation of the assumptions are required before treating the results as research evidence. No open-source license has been selected by the maintainer.
