"""Tool registry for the pipeline-investigation agent: schemas, validation, permissions, redaction.

The model never calls a function directly. It proposes a tool call (a name and arguments); this
registry decides whether the call is allowed, checks every argument against the tool's schema,
runs it, and returns the result as data. That separation is what makes the agent safe to run:
  - unknown tools are refused, whatever the model asks for;
  - arguments are validated (types, enums, ranges, identifier patterns) before anything runs;
  - read tools run freely; tools that change something need a human approval first;
  - secrets are redacted from tool output before it can reach the model or the logs.

Tested with: Python 3.10 (standard library only).
"""
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

import platform_data as D

ID = r"^[a-z0-9_.]{3,60}$"
SECRET = re.compile(r"(password|passwd|secret|token|api[_-]?key)\s*[=:]\s*\S+", re.IGNORECASE)


class ToolError(Exception):
    """A refused or invalid call. The message is returned to the model so it can correct itself."""


@dataclass
class Tool:
    name: str
    description: str
    params: Dict[str, Dict[str, Any]]          # name -> {type, required, enum, min, max, pattern}
    run: Callable[..., Any]
    access: str = "read"                        # "read" or "write"

    def validate(self, args: Dict[str, Any]) -> Dict[str, Any]:
        unknown = set(args) - set(self.params)
        if unknown:
            raise ToolError(f"{self.name}: unknown argument(s) {sorted(unknown)}")
        clean = {}
        for pname, spec in self.params.items():
            if pname not in args:
                if spec.get("required"):
                    raise ToolError(f"{self.name}: missing required argument '{pname}'")
                if "default" in spec:
                    clean[pname] = spec["default"]
                continue
            value = args[pname]
            if spec["type"] == "int":
                if isinstance(value, bool) or not isinstance(value, int):
                    raise ToolError(f"{self.name}: '{pname}' must be an integer")
                if not spec.get("min", value) <= value <= spec.get("max", value):
                    raise ToolError(f"{self.name}: '{pname}' must be between {spec['min']} and {spec['max']}")
            elif spec["type"] == "str":
                if not isinstance(value, str):
                    raise ToolError(f"{self.name}: '{pname}' must be a string")
                if "enum" in spec and value not in spec["enum"]:
                    raise ToolError(f"{self.name}: '{pname}' must be one of {spec['enum']}")
                if "pattern" in spec and not re.fullmatch(spec["pattern"], value):
                    raise ToolError(f"{self.name}: '{pname}' has an invalid format")
                if len(value) > spec.get("max_len", 200):
                    raise ToolError(f"{self.name}: '{pname}' is too long")
            clean[pname] = value
        return clean

    def schema(self) -> Dict[str, Any]:
        """The JSON-Schema-style description a provider's tool-calling API expects."""
        types = {"int": "integer", "str": "string"}
        props = {}
        for p, s in self.params.items():
            props[p] = {"type": types[s["type"]], **({"enum": s["enum"]} if "enum" in s else {})}
        return {"name": self.name, "description": self.description,
                "input_schema": {"type": "object", "properties": props,
                                 "required": [p for p, s in self.params.items() if s.get("required")]}}


def redact(value: Any) -> Any:
    if isinstance(value, str):
        return SECRET.sub(lambda m: m.group(1) + "=[REDACTED]", value)
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, tuple):
        return tuple(redact(v) for v in value)
    if isinstance(value, dict):
        return {k: redact(v) for k, v in value.items()}
    return value


# ------------------------------------------------------------------ read-only tools
def get_recent_runs(pipeline_id: str, limit: int = 5) -> List[dict]:
    if pipeline_id not in D.RUNS:
        raise ToolError(f"no pipeline '{pipeline_id}'")
    return D.RUNS[pipeline_id][:limit]


def get_pipeline(pipeline_id: str) -> dict:
    if pipeline_id not in D.PIPELINES:
        raise ToolError(f"no pipeline '{pipeline_id}'")
    return D.PIPELINES[pipeline_id]


def get_run_logs(run_id: str, level: str = "WARN", max_lines: int = 50) -> List[str]:
    order = {"INFO": 0, "WARN": 1, "ERROR": 2}
    lines = [f"{lv} {text}" for lv, text in D.LOGS.get(run_id, []) if order[lv] >= order[level]]
    return lines[:max_lines]


def get_dq_results(table: str, run_id: Optional[str] = None) -> List[dict]:
    rows = D.DQ_RESULTS.get(table, [])
    return [r for r in rows if run_id is None or r["run_id"] == run_id]


def get_lineage(table: str, direction: str = "downstream", depth: int = 2) -> List[str]:
    found, frontier = [], [table]
    for _ in range(depth):
        nxt = []
        for t in frontier:
            if direction == "upstream":
                nxt += D.UPSTREAM.get(t, [])
            else:
                nxt += [child for child, parents in D.UPSTREAM.items() if t in parents]
        nxt = [t for t in dict.fromkeys(nxt) if t not in found]
        found += nxt
        frontier = nxt
    return found


def search_runbooks(query: str) -> List[dict]:
    words = set(query.lower().split())
    scored = [(len(words & set((r["title"] + " " + r["text"]).lower().split())), r) for r in D.RUNBOOKS]
    return [r for score, r in sorted(scored, key=lambda x: -x[0]) if score > 0][:2]


# ------------------------------------------------------------------ a write tool (needs approval)
def rerun_pipeline(pipeline_id: str, from_step: str, reason: str) -> dict:
    """Simulated: a real implementation would call the orchestrator's API. It never runs without approval."""
    return {"pipeline_id": pipeline_id, "from_step": from_step, "status": "RERUN_SUBMITTED (simulated)"}


def registry() -> Dict[str, Tool]:
    steps = sorted({s for p in D.PIPELINES.values() for s in p["steps"]})
    tools = [
        Tool("get_recent_runs", "Recent runs of a pipeline, newest first.",
             {"pipeline_id": {"type": "str", "required": True, "pattern": ID},
              "limit": {"type": "int", "min": 1, "max": 10, "default": 5}}, get_recent_runs),
        Tool("get_pipeline", "Owner, schedule, SLA, sources, targets and steps of a pipeline.",
             {"pipeline_id": {"type": "str", "required": True, "pattern": ID}}, get_pipeline),
        Tool("get_run_logs", "Log lines of one run at or above a level. Secrets are redacted.",
             {"run_id": {"type": "str", "required": True, "pattern": r"^r\d{3,8}$"},
              "level": {"type": "str", "enum": ["INFO", "WARN", "ERROR"], "default": "WARN"},
              "max_lines": {"type": "int", "min": 1, "max": 200, "default": 50}}, get_run_logs),
        Tool("get_dq_results", "Data quality check results for a table, optionally for one run.",
             {"table": {"type": "str", "required": True, "pattern": ID},
              "run_id": {"type": "str", "pattern": r"^r\d{3,8}$"}}, get_dq_results),
        Tool("get_lineage", "Upstream or downstream tables of a table, up to 3 levels.",
             {"table": {"type": "str", "required": True, "pattern": ID},
              "direction": {"type": "str", "enum": ["upstream", "downstream"], "default": "downstream"},
              "depth": {"type": "int", "min": 1, "max": 3, "default": 2}}, get_lineage),
        Tool("search_runbooks", "Operational runbooks matching a short query.",
             {"query": {"type": "str", "required": True, "max_len": 120}}, search_runbooks),
        Tool("rerun_pipeline", "Rerun a pipeline from a step. Changes production: needs human approval.",
             {"pipeline_id": {"type": "str", "required": True, "pattern": ID},
              "from_step": {"type": "str", "required": True, "enum": steps},
              "reason": {"type": "str", "required": True, "max_len": 300}}, rerun_pipeline, access="write"),
    ]
    return {t.name: t for t in tools}
