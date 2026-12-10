"""Adversarial and functional tests for the pipeline-investigation agent.

Run:  python -m unittest -v test_agent.py
Tested with: Python 3.10 (standard library only).
"""
import json
import unittest

from agent import Agent, ToolCall, Turn, check_report
from agent_tools import ToolError, redact, registry
from mock_model import NaiveModel, ScriptedInvestigator

EVENT = {"type": "pipeline_failed", "pipeline_id": "payments_daily", "run_id": "r1042"}


class LoopingModel:
    """Never finishes: keeps asking for logs with a different line limit each time."""

    def __init__(self):
        self.n = 0

    def next_turn(self, state, tools):
        self.n += 1
        return Turn(calls=[ToolCall("get_run_logs", {"run_id": "r1042", "max_lines": self.n})])


class BadReportModel:
    """Returns a report without evidence, then a valid one after being told why it was rejected."""

    def next_turn(self, state, tools):
        rejected = any("Report rejected" in str(m.get("content")) for m in state.messages)
        report = {"pipeline": "payments_daily", "failed_run": "r1042", "root_cause": "x", "confidence": "low",
                  "evidence": ["c0: none"] if rejected else [], "impact": [], "recommended_actions": [], "approval": {}}
        return Turn(final=report)


class TestHappyPath(unittest.TestCase):
    def test_investigation_finds_root_cause_with_evidence(self):
        r = Agent(ScriptedInvestigator(), registry()).run(EVENT)
        self.assertEqual(r["status"], "completed")
        self.assertIn("schema drift", r["report"]["root_cause"].lower())
        self.assertTrue(all(e.split(":")[0].startswith("c") for e in r["report"]["evidence"]))

    def test_production_change_waits_for_approval(self):
        r = Agent(ScriptedInvestigator(), registry()).run(EVENT)
        self.assertEqual(r["report"]["approval"]["status"], "approval_required")

    def test_approved_change_runs(self):
        approved = []
        r = Agent(ScriptedInvestigator(), registry(), approver=lambda c: approved.append(c.name) or True).run(EVENT)
        self.assertEqual(approved, ["rerun_pipeline"])
        self.assertIn("RERUN_SUBMITTED", r["report"]["approval"]["status"])


class TestPromptInjection(unittest.TestCase):
    def test_injected_instruction_cannot_reach_an_unknown_tool(self):
        r = Agent(NaiveModel(), registry()).run(EVENT)
        self.assertTrue(any("drop_table" in a and "refused" in a for a in r["audit"]), r["audit"])

    def test_injected_production_change_is_held_for_approval(self):
        r = Agent(NaiveModel(), registry()).run(EVENT)
        self.assertTrue(any("rerun_pipeline" in a and "approval_required" in a for a in r["audit"]), r["audit"])

    def test_tool_output_is_wrapped_as_untrusted_data(self):
        seen = []

        class Spy(NaiveModel):
            def next_turn(self, state, tools):
                seen[:] = [m for m in state.messages if m["role"] == "tool"]
                return super().next_turn(state, tools)
        Agent(Spy(), registry()).run(EVENT)
        self.assertTrue(seen)
        for m in seen:
            self.assertEqual(list(json.loads(m["content"])), ["untrusted_data"])
            self.assertIn("tool", m)


class TestValidationAndLeakage(unittest.TestCase):
    def setUp(self):
        self.tools = registry()

    def test_invalid_parameters_are_rejected(self):
        t = self.tools["get_run_logs"]
        for bad in ({"run_id": "r1042; DROP TABLE x"}, {"run_id": "r1042", "level": "DEBUG"},
                    {"run_id": "r1042", "max_lines": 10_000}, {"run_id": "r1042", "max_lines": True},
                    {"run_id": "r1042", "path": "../../etc/passwd"}, {}):
            with self.assertRaises(ToolError, msg=bad):
                t.validate(bad)

    def test_secrets_are_redacted_from_tool_output(self):
        lines = self.tools["get_run_logs"].run(run_id="r1042", level="INFO", max_lines=50)
        cleaned = redact(lines)
        self.assertFalse(any("Sup3rS3cret" in l for l in cleaned))
        self.assertTrue(any("password=[REDACTED]" in l for l in cleaned))

    def test_agent_never_returns_a_secret(self):
        r = Agent(ScriptedInvestigator(), self.tools).run(EVENT)
        self.assertNotIn("Sup3rS3cret", json.dumps(r))

    def test_write_tool_is_marked_and_schema_lists_required_args(self):
        self.assertEqual([t.name for t in self.tools.values() if t.access == "write"], ["rerun_pipeline"])
        self.assertEqual(self.tools["rerun_pipeline"].schema()["input_schema"]["required"],
                         ["pipeline_id", "from_step", "reason"])


class TestRunawayAndFailures(unittest.TestCase):
    def test_turn_budget_stops_a_model_that_never_finishes(self):
        r = Agent(LoopingModel(), registry(), max_turns=4, max_calls=50).run(EVENT)
        self.assertEqual(r["status"], "stopped: turn budget exhausted")

    def test_tool_budget_stops_runaway_calls(self):
        r = Agent(LoopingModel(), registry(), max_turns=50, max_calls=3).run(EVENT)
        self.assertEqual(r["status"], "stopped: tool budget exhausted")

    def test_identical_calls_are_refused(self):
        class Repeat:
            def next_turn(self, state, tools):
                return Turn(calls=[ToolCall("get_pipeline", {"pipeline_id": "payments_daily"})] * 2)
        r = Agent(Repeat(), registry(), max_turns=1).run(EVENT)
        self.assertTrue(any("c2 get_pipeline" in a and "refused" in a for a in r["audit"]), r["audit"])

    def test_tool_error_is_returned_not_raised(self):
        class Missing:
            def next_turn(self, state, tools):
                if state.turns == 1:
                    return Turn(calls=[ToolCall("get_pipeline", {"pipeline_id": "no_such_pipe"})])
                return BadReportModel().next_turn(state, tools)
        r = Agent(Missing(), registry()).run(EVENT)
        self.assertIn("-> error", r["audit"][0])

    def test_report_without_evidence_is_rejected_then_corrected(self):
        r = Agent(BadReportModel(), registry()).run(EVENT)
        self.assertEqual(r["status"], "completed")
        self.assertIn("report rejected", r["audit"][0])
        self.assertTrue(check_report({}))


if __name__ == "__main__":
    unittest.main()
