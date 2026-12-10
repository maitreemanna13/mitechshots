"""Gap analysis and transition planning from a baseline and a target architecture (TOGAF ADM Phases B to F).

Reads architecture.json (a synthetic bank) and prints:
  1. the gap matrix: each building block is retained, changed, new or eliminated
  2. traceability problems: gaps no work package closes, work packages with no business driver
  3. transition architectures: work packages grouped into waves that respect their dependencies

The point is the method, not the tool: the same checks work in a spreadsheet or an architecture repository.

Run:  python gap_analysis.py
Tested with: Python 3.10 (standard library only).
"""
import json
from pathlib import Path

ARCH = json.loads((Path(__file__).parent / "architecture.json").read_text(encoding="utf-8"))


def gap_matrix(baseline: dict, target: dict) -> list:
    """(block id, architecture building block, status, baseline solution, target solution)."""
    rows = []
    for bid in sorted(set(baseline) | set(target)):
        b, t = baseline.get(bid), target.get(bid)
        if b and t:
            status = "retained" if b["sbb"] == t["sbb"] else "changed"
        else:
            status = "new" if t else "eliminated"
        rows.append((bid, (t or b)["abb"], status, b["sbb"] if b else "-", t["sbb"] if t else "-"))
    return rows


def traceability(gaps: list, wps: dict, drivers: dict) -> list:
    problems = []
    closed = {bid for wp in wps.values() for bid in wp["closes"]}
    for bid, abb, status, _, _ in gaps:
        if status != "retained" and bid not in closed:
            problems.append(f"gap '{bid}' ({abb}, {status}) is not closed by any work package")
    for wid, wp in sorted(wps.items()):
        if not wp["drivers"]:
            problems.append(f"{wid} '{wp['name']}' traces to no business driver")
        for d in wp["drivers"]:
            if d not in drivers:
                problems.append(f"{wid} cites unknown driver {d}")
    return problems


def waves(wps: dict) -> list:
    """Kahn's algorithm, level by level: a work package starts once everything it depends on is done."""
    done, plan = set(), []
    while len(done) < len(wps):
        ready = sorted(w for w, wp in wps.items() if w not in done and set(wp["after"]) <= done)
        if not ready:
            raise ValueError(f"dependency cycle among {sorted(set(wps) - done)}")
        plan.append(ready)
        done |= set(ready)
    return plan


def main() -> None:
    gaps = gap_matrix(ARCH["baseline"], ARCH["target"])
    print("== 1. Gap matrix ==")
    print(f"{'block':<14}{'building block':<26}{'status':<12}{'baseline -> target'}")
    for bid, abb, status, b, t in gaps:
        print(f"{bid:<14}{abb:<26}{status:<12}{b} -> {t}")
    counts = {s: sum(1 for g in gaps if g[2] == s) for s in ("retained", "changed", "new", "eliminated")}
    print(", ".join(f"{n} {s}" for s, n in counts.items()))

    print("\n== 2. Traceability ==")
    for p in traceability(gaps, ARCH["work_packages"], ARCH["drivers"]) or ["no problems"]:
        print(f"- {p}")

    print("\n== 3. Transition architectures ==")
    wps = ARCH["work_packages"]
    for i, wave in enumerate(waves(wps), 1):
        print(f"Transition {i}: " + "; ".join(f"{w} {wps[w]['name']}" for w in wave))


if __name__ == "__main__":
    main()
