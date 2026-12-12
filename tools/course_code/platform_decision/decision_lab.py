"""Databricks, EMR or Glue: a weighted decision for one fictional organisation, with sensitivity analysis.

    python decision_lab.py

The weights and scores are the fictional team's judgements (see the chapter's rubric), not product ratings.
"""
from decision import flip_point, ranking, totals

WEIGHTS = {  # importance to this organisation, 0-10
    'governance and catalogue': 9,
    'SQL and BI serving': 7,
    'streaming': 5,
    'operational effort': 8,
    'cost control at our scale': 6,
    'open-source portability': 4,
    'skills we already have': 6,
}
SCORES = {  # 1-5 against the rubric, for this organisation
    'Databricks': {'governance and catalogue': 5, 'SQL and BI serving': 5, 'streaming': 4, 'operational effort': 4,
                   'cost control at our scale': 3, 'open-source portability': 3, 'skills we already have': 3},
    'EMR': {'governance and catalogue': 3, 'SQL and BI serving': 3, 'streaming': 4, 'operational effort': 2,
            'cost control at our scale': 4, 'open-source portability': 5, 'skills we already have': 5},
    'Glue': {'governance and catalogue': 3, 'SQL and BI serving': 2, 'streaming': 3, 'operational effort': 5,
             'cost control at our scale': 4, 'open-source portability': 3, 'skills we already have': 4},
}


def main():
    print('== Weighted totals (weights normalised to sum to 1; scores 1-5) ==')
    t = totals(WEIGHTS, SCORES)
    for o in ranking(WEIGHTS, SCORES):
        print(f'{o:11s} {t[o]:.3f}')

    print('\n== Sensitivity: how far must one weight move to change the winner? ==')
    for c, w in WEIGHTS.items():
        f = flip_point(WEIGHTS, SCORES, c)
        msg = 'no change between 0 and 50' if f is None else f'at weight {f[0]:g} (from {w}) -> {f[1]}'
        print(f'{c:28s} {msg}')

    print('\n== A different organisation: small team, batch only, no BI on the platform ==')
    small = dict(WEIGHTS, **{'SQL and BI serving': 1, 'streaming': 1, 'operational effort': 10,
                             'governance and catalogue': 5})
    t = totals(small, SCORES)
    for o in ranking(small, SCORES):
        print(f'{o:11s} {t[o]:.3f}')


if __name__ == '__main__':
    main()
