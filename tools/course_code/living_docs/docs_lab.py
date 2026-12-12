"""Generate a data dictionary and two diagrams, then check what people still have to write.

    python docs_lab.py
"""
from docs import JOBS, context_view, database, description_gaps, dictionary, mermaid, runbook_gaps


def main():
    con = database()
    print('== 1. Context view: for anyone ==')
    print(mermaid(context_view()))
    print('\n== 2. Job view: for the team ==')
    print(mermaid([e for j, _, rs, ws in JOBS for e in [(r, j) for r in rs] + [(j, w) for w in ws]]))
    print('\n== 3. Data dictionary, generated (first table) ==')
    print(dictionary(con).split('\n\n###')[0])
    missing, stale = description_gaps(con)
    print('\n== 4. Descriptions ==')
    print(f"missing: {', '.join('.'.join(x).rstrip('.') for x in missing)}")
    print(f"describes something that is gone: {', '.join('.'.join(x) for x in stale)}")
    print('\n== 5. Runbook ==')
    print('\n'.join(runbook_gaps()))


if __name__ == '__main__':
    main()
