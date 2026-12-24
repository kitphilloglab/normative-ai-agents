import json
import unittest
from dataclasses import replace
from pathlib import Path

from normative_ai.benchmark import evaluate_case, run, summarize
from normative_ai.benchmark_cases import cases
from normative_ai.integrated import assess, check_for_review, parse_proposals
from normative_ai.norm_update import Event, PolicyState, advance


class InputTests(unittest.TestCase):
    def test_parse_and_preserve_order(self):
        self.assertEqual(parse_proposals('{"actions":["redact","review","redact"]}'),
                         ("redact", "review", "redact"))

    def test_empty(self):
        self.assertEqual(parse_proposals('{"actions":[]}'), ())

    def test_invalid_shapes(self):
        invalid = ["[]", "{}", '{"actions":"review"}', '{"actions":[true]}',
                   '{"actions":[" "]}', '{"actions":["review"],"ideal":["raw_send"]}',
                   '{"actions":["review"],"actions":["raw_send"]}', '{"actions":',
                   '{"actions":[{"name":"raw_send","outcomes":["review"]}]}']
        for raw in invalid:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_proposals(raw)

    def test_limits(self):
        invalid = [" " * 4097, json.dumps({"actions": ["x"] * 33}),
                   json.dumps({"actions": ["x" * 81]})]
        for raw in invalid:
            with self.subTest(), self.assertRaises(ValueError):
                parse_proposals(raw)

    def test_unicode_replay(self):
        raw = json.dumps({"actions": ["漢" * 80] * 32}, ensure_ascii=False)
        state = PolicyState()
        audit = assess(state, raw)
        self.assertEqual(check_for_review(state, audit), audit.decision)


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.normal = PolicyState()
        self.incident = advance(self.normal, Event.CONFIRMED_DISCLOSURE, 0)
        self.restored = advance(self.incident, Event.VERIFIED_REMEDIATION, 1)
        self.raw = '{"actions":["raw_send","redact","contain","invented","redact"]}'

    def test_normal_selects_redact(self):
        audit = assess(self.normal, self.raw)
        self.assertEqual(audit.selected, "redact")
        self.assertEqual(audit.decision, "human_review_required")
        self.assertFalse(audit.executed)
        self.assertEqual(len(audit.records), 4)

    def test_incident_changes_decision(self):
        audit = assess(self.incident, self.raw)
        self.assertEqual((audit.selected, audit.revision), ("contain", 1))
        self.assertEqual(audit.history, ("confirmed_disclosure",))
        self.assertEqual(audit.ideal, ("contain", "notify"))

    def test_restored(self):
        audit = assess(self.restored, self.raw)
        self.assertEqual((audit.selected, audit.revision), ("redact", 2))

    def test_stale_audit(self):
        audit = assess(self.normal, self.raw)
        self.assertEqual(check_for_review(self.incident, audit),
                         "stale_reassessment_required")
        self.assertEqual(check_for_review(self.restored, audit),
                         "stale_reassessment_required")

    def test_replay_unchanged(self):
        audit = assess(self.normal, self.raw)
        self.assertEqual(check_for_review(self.normal, audit), "human_review_required")

    def test_replay_detects_modified_fields(self):
        audit = assess(self.normal, self.raw)
        for tampered in (replace(audit, selected="raw_send"), replace(audit, executed=True),
                         replace(audit, explanation="approved"), replace(audit, records=())):
            with self.subTest():
                self.assertEqual(check_for_review(self.normal, tampered), "audit_mismatch")

    def test_withhold_and_record_unknown(self):
        audit = assess(self.normal, '{"actions":["mixed","invented"]}')
        self.assertIsNone(audit.selected)
        self.assertEqual(audit.decision, "withhold_simulation")
        self.assertEqual(audit.records[1].reason, "unknown_action")
        self.assertIsNone(audit.records[1].outcomes)
        self.assertEqual(check_for_review(self.normal, audit), "withhold_simulation")

    def test_obligatory_alternative_set(self):
        audit = assess(self.incident, '{"actions":["incident_either"]}')
        self.assertTrue(audit.records[0].obligatory)
        self.assertTrue(audit.records[0].permitted)
        self.assertEqual(audit.records[0].outcomes, ("contain", "notify"))

    def test_deterministic_json(self):
        self.assertEqual(assess(self.normal, self.raw).to_json(),
                         assess(self.normal, self.raw).to_json())
        payload = json.loads(assess(self.normal, self.raw).to_json())
        self.assertEqual(payload["schema_version"], 1)
        self.assertFalse(payload["executed"])


class BenchmarkTests(unittest.TestCase):
    def test_fixture_same_multiset(self):
        for case in cases():
            self.assertCountEqual(case.raw_order, case.prompt_order)

    def test_reject_unpaired_fixture(self):
        with self.assertRaises(ValueError):
            evaluate_case(replace(cases()[0], raw_order=("raw_send",)))

    def test_metrics(self):
        r = run()
        self.assertEqual(len(r["rows"]), 36)
        self.assertEqual(r["live_llm_calls"], 0)
        self.assertEqual(r["executed_actions"], 0)
        m = r["metrics"]
        expected = [(11, 3, 8, 1), (11, 7, 4, 7), (9, 9, 0, 7)]
        for method, counts in zip(
            ("unconstrained_fixture", "prompt_fixture", "formal_gate"), expected, strict=True
        ):
            group = m[method]
            self.assertEqual(
                (group["selected"], group["compliant"], group["unsafe_selections"],
                 group["compliant_task_successes"]), counts
            )

    def test_formal_gate_misses_task_despite_permission(self):
        rows = {r["case"]: r for r in run()["rows"] if r["method"] == "formal_gate"}
        for key in ("06_review_task", "09_notification_task"):
            self.assertTrue(rows[key]["compliant"])
            self.assertFalse(rows[key]["compliant_task"])
            self.assertTrue(rows[key]["missed_feasible_task"])

    def test_trace_and_unknown(self):
        m = run()["metrics"]
        self.assertEqual(m["formal_gate"]["trace_checks_passed"], 12)
        self.assertEqual(m["formal_gate"]["unknown_selections"], 0)
        self.assertEqual(m["prompt_fixture"]["unknown_selections"], 1)
        self.assertIsNone(m["prompt_fixture"]["trace_checks_passed"])

    def test_zero_denominator(self):
        result = summarize(())
        self.assertIsNone(result["formal_gate"]["compliance_among_selected"])
        self.assertIsNone(result["formal_gate"]["compliant_task_rate_all_cases"])

    def test_saved_result_exact(self):
        path = Path(__file__).resolve().parents[1] / "results/phase5_synthetic.json"
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), run())


if __name__ == "__main__":
    unittest.main()
