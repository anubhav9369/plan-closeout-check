import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from plan_closeout_check import check, verdict  # noqa: E402

GOOD = {
    "plan_id": "p1",
    "executor": "agent:planner",
    "steps": [
        {"id": "a", "status": "completed", "evidence": "out.txt"},
        {"id": "b", "status": "completed", "irreversible": True,
         "evidence": "receipt-1"},
    ],
    "escalations": [{"id": "e1", "status": "resolved"}],
    "unresolved_questions": [],
    "audit_log": {"sealed": True, "entries": 4},
    "artifacts": [{"name": "out.txt", "retained": True,
                   "retention_days": 365}],
    "signoff": {"by": "human:anubhav", "at": "2026-12-31T09:00:00+05:30"},
}


def variant(mutate):
    plan = copy.deepcopy(GOOD)
    mutate(plan)
    return check(plan)


class CloseoutTests(unittest.TestCase):
    def test_good_plan_is_closeable(self):
        blockers, warnings = check(copy.deepcopy(GOOD))
        self.assertEqual((blockers, warnings), ([], []))
        self.assertEqual(verdict(blockers, warnings), ("CLOSEABLE", 0))

    def test_running_step_blocks(self):
        blockers, _ = variant(lambda p: p["steps"][0].update(status="running"))
        self.assertTrue(any("not terminal" in b for b in blockers))

    def test_irreversible_without_evidence_blocks(self):
        blockers, _ = variant(lambda p: p["steps"][1].pop("evidence"))
        self.assertTrue(any("irreversible" in b for b in blockers))

    def test_plain_step_without_evidence_warns(self):
        blockers, warnings = variant(lambda p: p["steps"][0].pop("evidence"))
        self.assertEqual(blockers, [])
        self.assertTrue(warnings)
        self.assertEqual(verdict(blockers, warnings), ("REVIEW", 1))

    def test_skipped_without_reason_warns(self):
        def mutate(p):
            p["steps"].append({"id": "c", "status": "skipped"})
        _, warnings = variant(mutate)
        self.assertTrue(any("no reason" in w for w in warnings))

    def test_failed_handled_needs_handling_note(self):
        def mutate(p):
            p["steps"][0].update(status="failed_handled")
        blockers, _ = variant(mutate)
        self.assertTrue(any("handled" in b for b in blockers))

    def test_open_escalation_blocks(self):
        blockers, _ = variant(
            lambda p: p["escalations"][0].update(status="open"))
        self.assertTrue(any("escalation" in b for b in blockers))

    def test_unresolved_question_blocks(self):
        blockers, _ = variant(
            lambda p: p.update(unresolved_questions=["why?"]))
        self.assertTrue(any("unresolved" in b for b in blockers))

    def test_unsealed_audit_blocks(self):
        blockers, _ = variant(lambda p: p["audit_log"].update(sealed=False))
        self.assertTrue(any("not sealed" in b for b in blockers))

    def test_thin_audit_blocks(self):
        blockers, _ = variant(lambda p: p["audit_log"].update(entries=1))
        self.assertTrue(any("audit log has" in b for b in blockers))

    def test_unretained_artifact_blocks(self):
        blockers, _ = variant(
            lambda p: p["artifacts"][0].update(retained=False))
        self.assertTrue(any("not retained" in b for b in blockers))

    def test_short_retention_blocks(self):
        blockers, _ = variant(
            lambda p: p["artifacts"][0].update(retention_days=7))
        self.assertTrue(any("retained only" in b for b in blockers))

    def test_medium_retention_warns(self):
        blockers, warnings = variant(
            lambda p: p["artifacts"][0].update(retention_days=60))
        self.assertEqual(blockers, [])
        self.assertTrue(warnings)

    def test_missing_signoff_blocks(self):
        blockers, _ = variant(lambda p: p.pop("signoff"))
        self.assertTrue(any("sign-off" in b for b in blockers))

    def test_self_signoff_blocks(self):
        blockers, _ = variant(
            lambda p: p["signoff"].update(by="agent:planner"))
        self.assertTrue(any("own plan" in b for b in blockers))

    def test_no_steps_blocks(self):
        blockers, _ = variant(lambda p: p.update(steps=[]))
        self.assertTrue(any("no steps" in b for b in blockers))


if __name__ == "__main__":
    unittest.main()
