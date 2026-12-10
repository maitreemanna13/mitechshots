"""A provider-neutral tool-calling agent loop with guardrails.

The loop is the part you own, whichever model or framework you use:

    event -> [model proposes tool calls] -> policy checks -> tools run -> results go back -> ... -> report

The model is anything with a `next_turn(state)` method that returns either tool calls or a final
answer. `mock_model.ScriptedInvestigator` is a deterministic stand-in so the lab runs without an API
key. A real adapter would send `state.messages` and the tool schemas to a provider's tool-calling API
and translate its reply into a `Turn`; see the chapter for how that mapping works.

Guardrails enforced here, not in the prompt (a prompt can be ignored; code cannot):
  - a fixed allowlist of tools; unknown tools are refused;
  - argument validation before execution;
  - write tools wait for an approver callback; without approval nothing changes;
  - budgets: maximum model turns, maximum tool calls, and no identical call repeated;
  - tool output is redacted and wrapped as data, never treated as instructions;
  - every decision is written to an audit log;
  - the final answer must match the report schema.

Tested with: Python 3.10 (standard library only).
"""
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Protocol

from agent_tools import Tool, ToolError, redact


@dataclass
class ToolCall:
    name: str
    args: Dict[str, Any]


@dataclass
class Turn:
    calls: List[ToolCall] = field(default_factory=list)
    final: Optional[Dict[str, Any]] = None


@dataclass
class AgentState:
    event: Dict[str, Any]
    messages: List[Dict[str, Any]] = field(default_factory=list)     # what the model sees
    results: Dict[str, Any] = field(default_factory=dict)            # call id -> result, for evidence
    audit: List[str] = field(default_factory=list)
    calls_made: int = 0
    turns: int = 0


class Model(Protocol):
    def next_turn(self, state: AgentState, tools: Dict[str, Tool]) -> Turn: ...


Approver = Callable[[ToolCall], bool]

REPORT_FIELDS = {"pipeline": str, "failed_run": str, "root_cause": str, "confidence": str,
                 "evidence": list, "impact": list, "recommended_actions": list, "approval": dict}


def deny_all(call: ToolCall) -> bool:
    """The default approver: nobody has approved anything."""
    return False


class Agent:
    def __init__(self, model: Model, tools: Dict[str, Tool], approver: Approver = deny_all,
                 max_turns: int = 8, max_calls: int = 12):
        self.model, self.tools, self.approver = model, tools, approver
        self.max_turns, self.max_calls = max_turns, max_calls

    def run(self, event: Dict[str, Any]) -> Dict[str, Any]:
        state = AgentState(event=event)
        state.messages.append({"role": "user", "content": "Investigate this pipeline failure event: " + json.dumps(event)})
        seen = set()
        while state.turns < self.max_turns:
            state.turns += 1
            turn = self.model.next_turn(state, self.tools)
            if turn.final is not None:
                problems = check_report(turn.final)
                if problems:
                    state.audit.append(f"turn {state.turns}: report rejected: {'; '.join(problems)}")
                    state.messages.append({"role": "tool", "content": "Report rejected: " + "; ".join(problems)})
                    continue
                state.audit.append(f"turn {state.turns}: final report accepted")
                return {"status": "completed", "report": turn.final, "audit": state.audit, "turns": state.turns}
            for call in turn.calls:
                if state.calls_made >= self.max_calls:
                    state.audit.append(f"turn {state.turns}: tool budget exhausted, stopping")
                    return {"status": "stopped: tool budget exhausted", "audit": state.audit, "turns": state.turns}
                state.calls_made += 1
                cid = f"c{state.calls_made}"
                key = call.name + json.dumps(call.args, sort_keys=True)
                outcome = self._execute(call, key in seen, state)
                seen.add(key)
                state.results[cid] = outcome
                # tool output goes back as data, labelled with its source, never as instructions
                state.messages.append({"role": "tool", "id": cid, "tool": call.name,
                                       "content": json.dumps({"untrusted_data": outcome}, default=str)})
                state.audit.append(f"turn {state.turns}: {cid} {call.name}({json.dumps(call.args, sort_keys=True)}) -> "
                                   f"{outcome['status'] if isinstance(outcome, dict) and 'status' in outcome else 'ok'}")
        state.audit.append("turn budget exhausted, stopping")
        return {"status": "stopped: turn budget exhausted", "audit": state.audit, "turns": state.turns}

    def _execute(self, call: ToolCall, repeated: bool, state: AgentState) -> Any:
        tool = self.tools.get(call.name)
        if tool is None:
            return {"status": "refused", "error": f"unknown tool '{call.name}'"}
        if repeated:
            return {"status": "refused", "error": "identical call already made; use the earlier result"}
        try:
            args = tool.validate(call.args)
        except ToolError as e:
            return {"status": "invalid", "error": str(e)}
        if tool.access == "write" and not self.approver(call):
            return {"status": "approval_required", "action": call.name, "args": args}
        try:
            return redact(tool.run(**args))
        except ToolError as e:
            return {"status": "error", "error": str(e)}


def check_report(report: Dict[str, Any]) -> List[str]:
    problems = [f"missing '{k}'" for k in REPORT_FIELDS if k not in report]
    problems += [f"'{k}' must be {t.__name__}" for k, t in REPORT_FIELDS.items()
                 if k in report and not isinstance(report[k], t)]
    if report.get("confidence") not in (None, "high", "medium", "low"):
        problems.append("'confidence' must be high, medium or low")
    if isinstance(report.get("evidence"), list) and not report["evidence"]:
        problems.append("'evidence' must cite at least one tool result")
    return problems
