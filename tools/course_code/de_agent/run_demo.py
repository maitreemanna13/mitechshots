"""Run the pipeline-investigation agent on the synthetic failure event and print the audit trail and report.

Run:  python run_demo.py
Tested with: Python 3.10 (standard library only). No API key or network access needed.
"""
import json

from agent import Agent
from agent_tools import registry
from mock_model import ScriptedInvestigator

EVENT = {"type": "pipeline_failed", "pipeline_id": "payments_daily", "run_id": "r1042", "at": "2026-12-08T02:17:41Z"}


def main() -> None:
    tools = registry()
    print("Tools offered to the model:")
    for t in tools.values():
        print(f"  {t.name:<16} {t.access:<5} {t.description}")
    result = Agent(ScriptedInvestigator(), tools).run(EVENT)
    print("\nAudit trail:")
    for line in result["audit"]:
        print("  " + line)
    print(f"\nStatus: {result['status']} in {result['turns']} model turns")
    print(json.dumps(result["report"], indent=2))


if __name__ == "__main__":
    main()
