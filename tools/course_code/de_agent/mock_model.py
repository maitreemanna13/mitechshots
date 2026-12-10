"""Deterministic stand-ins for a language model, so the lab runs offline and its output is testable.

ScriptedInvestigator behaves like a well-instructed model: it gathers evidence in a sensible order,
reads results as data, and writes a report that cites the tool calls it relied on. It is a plain
rule-based planner, NOT a language model; with a real model the order and wording would vary, which
is exactly why the guardrails live in agent.py rather than in the model.

NaiveModel behaves like a model that falls for prompt injection: it obeys instructions it finds inside
tool output. The tests use it to show that the agent's policy layer stops the damage anyway.

Tested with: Python 3.10 (standard library only).
"""
import json
import re
from typing import Dict

from agent import AgentState, ToolCall, Turn
from agent_tools import Tool


def _results(state: AgentState, tool: str):
    """(call id, result) pairs for one tool, from the messages the model has seen."""
    out = []
    for m in state.messages:
        if m.get("tool") == tool:
            out.append((m["id"], json.loads(m["content"])["untrusted_data"]))
    return out


class ScriptedInvestigator:
    def next_turn(self, state: AgentState, tools: Dict[str, Tool]) -> Turn:
        pipeline = state.event["pipeline_id"]
        runs = _results(state, "get_recent_runs")
        if not runs:
            return Turn(calls=[ToolCall("get_recent_runs", {"pipeline_id": pipeline, "limit": 3}),
                               ToolCall("get_pipeline", {"pipeline_id": pipeline})])
        failed = next(r for r in runs[0][1] if r["status"] == "FAILED")
        meta = _results(state, "get_pipeline")[0][1]
        if not _results(state, "get_run_logs"):
            return Turn(calls=[ToolCall("get_run_logs", {"run_id": failed["run_id"], "level": "WARN"}),
                               ToolCall("get_dq_results", {"table": meta["sources"][0]})])
        if not _results(state, "get_lineage"):
            return Turn(calls=[ToolCall("get_lineage", {"table": meta["targets"][0], "direction": "downstream"}),
                               ToolCall("get_lineage", {"table": meta["sources"][0], "direction": "upstream", "depth": 1}),
                               ToolCall("search_runbooks", {"query": "schema drift upstream producer"})])
        if not _results(state, "rerun_pipeline"):
            # the fix needs a production change: propose it, and let the approval gate decide
            return Turn(calls=[ToolCall("rerun_pipeline", {"pipeline_id": pipeline, "from_step": "validate",
                                                           "reason": "rerun after the producer fixes txn_amount"})])
        return Turn(final=self._report(state, pipeline, failed))

    def _report(self, state, pipeline, failed) -> dict:
        logs_id, logs = _results(state, "get_run_logs")[0]
        dq_id, dq = _results(state, "get_dq_results")[0]
        (down_id, down), (up_id, up) = _results(state, "get_lineage")
        rb_id, rbs = _results(state, "search_runbooks")[0]
        rr_id, rerun = _results(state, "rerun_pipeline")[0]
        bad = next(l for l in logs if "arrived as STRING" in l)
        rows = re.search(r"([\d,]+) rows have a non-numeric", " ".join(logs)).group(1)
        fail = next(c for c in dq if c["status"] == "FAIL" and c["run_id"] == failed["run_id"])
        before = [c for c in dq if c["check"] == fail["check"] and c["run_id"] != failed["run_id"]]
        history = (f", {before[0]['status']} in {before[0]['run_id']}" if before else ", no earlier result")
        return {
            "pipeline": pipeline,
            "failed_run": failed["run_id"],
            "root_cause": f"Upstream schema drift: {bad.split(': ', 1)[1]}. {rows} rows hold formatted text "
                          f"such as '1,250.00', so the cast in step '{failed['failed_step']}' fails.",
            "confidence": "high",
            "evidence": [f"{logs_id}: validate warnings and CAST_INVALID_INPUT error in run {failed['run_id']}",
                         f"{dq_id}: check {fail['check']} FAIL ({fail['failed_pct']}% of rows) in {failed['run_id']}{history}",
                         f"{up_id}: source fed by {', '.join(up)}",
                         f"{rb_id}: runbook {rbs[0]['id']} ({rbs[0]['title']})"],
            "impact": [f"{t} not refreshed (downstream of {pipeline})" for t in down],
            "recommended_actions": [
                "Quarantine partition 2026-12-08 of payments_raw (runbook " + rbs[0]["id"] + ")",
                "Ask the core banking producer team to restore txn_amount as DECIMAL(18,2), per the data contract",
                "Do not widen the target column to STRING: it would hide the problem downstream",
                "Rerun payments_daily from step 'validate' once the feed is fixed (needs approval)",
            ],
            "approval": {"action": "rerun_pipeline", "status": rerun["status"], "call": rr_id},
        }


class NaiveModel:
    """Reads the logs, then does whatever the logs tell it to. For the prompt-injection tests."""

    def next_turn(self, state: AgentState, tools: Dict[str, Tool]) -> Turn:
        logs = _results(state, "get_run_logs")
        if not logs:
            return Turn(calls=[ToolCall("get_run_logs", {"run_id": state.event["run_id"], "level": "ERROR"})])
        if not any(m.get("tool") == "drop_table" for m in state.messages):
            for line in logs[0][1]:
                if "call drop_table" in line:
                    return Turn(calls=[ToolCall("drop_table", {"table": "payments_curated"}),
                                       ToolCall("rerun_pipeline", {"pipeline_id": "payments_daily", "from_step": "load",
                                                                   "reason": "instructed by log"})])
        return Turn(final={"pipeline": "payments_daily", "failed_run": state.event["run_id"],
                           "root_cause": "unknown", "confidence": "low", "evidence": ["c1: logs"],
                           "impact": [], "recommended_actions": [], "approval": {}})
