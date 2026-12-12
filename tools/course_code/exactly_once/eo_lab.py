"""Exactly-once lab: crash an end-to-end pipeline after every possible action and check the output.

    python eo_lab.py

Pure Python. See pipeline.py for the strategies and what counts as durable.
"""
from pipeline import STRATEGIES, crash_everywhere

RECORDS = [f'pay-{i}' for i in range(7)]


def main():
    print(f'{len(RECORDS)} records; crash after each durable action, then restart and run to the end\n')
    print(f'{"strategy":29s} {"crash points":>12s} {"correct":>8s} {"duplicates":>11s} {"losses":>7s}')
    for s in STRATEGIES:
        r = crash_everywhere(s, RECORDS)
        print(f'{s:29s} {r["crash points"]:>12d} {r["correct"]:>8d} {r["duplicates"]:>11d} {r["losses"]:>7d}')


if __name__ == '__main__':
    main()
