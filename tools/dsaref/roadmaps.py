"""Preparation roadmaps shown on the Learning Tracks hub. Links point at chapter and problem anchors that build_dsaref checks."""
from dsaref.kit import h3, p

C, F, D, P = 'dsa/classical/', 'dsa/faang-coding/', 'dsa/distributed/', 'dsa/platform-internals/'


def ch(base, cid, label):
    return f'[{label}]({base}#{cid})'


def pr(*ids):
    return ', '.join(f'[{i}]({F}#{i.lower()})' for i in ids)


DAY15 = [
    ('1', ch(C, 'complexity', 'Complexity') + ', ' + ch(F, 'method', '15-step method'), pr('ARR-07', 'ARR-08', 'MTH-01')),
    ('2', ch(C, 'hashing', 'Hashing'), pr('ARR-01', 'ARR-05', 'ARR-06')),
    ('3', ch(C, 'arrays', 'Prefix sums'), pr('ARR-03', 'ARR-04')),
    ('4', ch(F, 'window-pointers', 'Sliding window and two pointers'), pr('ARR-02', 'WIN-01', 'WIN-05')),
    ('5', ch(C, 'searching', 'Binary search'), pr('SRT-01', 'SRT-02', 'SRT-04')),
    ('6', ch(C, 'sorting', 'Sorting, external sort') + ', intervals', pr('WIN-04', 'HEP-02')),
    ('7', '**Checkpoint**: redo every problem missed so far, timed', ch(F, 'mock-1', 'Mock interview 1')),
    ('8', ch(C, 'lists-stacks-queues', 'Stacks, queues, caches'), pr('STK-02', 'STK-01', 'WIN-03')),
    ('9', ch(C, 'heaps', 'Heaps'), pr('HEP-01', 'SRT-03', 'CAC-01')),
    ('10', ch(C, 'trees', 'Trees'), pr('TRE-04', 'TRE-05', 'TRE-01')),
    ('11', ch(C, 'graphs', 'Graphs'), pr('GRF-01', 'GRF-04', 'GRF-03')),
    ('12', ch(C, 'dp-greedy', 'DP and greedy'), pr('DP-06', 'DP-04', 'DP-01')),
    ('13', ch(D, 'aggregation-topk', 'Distributed Top-K') + ', ' + ch(D, 'skew', 'skew'), 'Explain the Top-K trap aloud'),
    ('14', ch(D, 'sketches', 'Sketches') + ', ' + ch(D, 'streaming', 'streaming'), 'Design: deduplicate a stream with bounded memory'),
    ('15', '**Final mock**: ' + ch(F, 'mock-2', 'Mock 2') + ' and ' + ch(F, 'mock-3', 'Mock 3') + ', 45 minutes each', 'Review your error log'),
]

DAY30 = [
    ('1-3', 'Complexity, arrays, strings, hashing (Classical 1-4)', pr('ARR-07', 'ARR-08', 'ARR-09', 'ARR-01', 'ARR-05', 'ARR-06', 'ARR-03', 'ARR-04')),
    ('4-6', 'Two pointers, sliding window, intervals', pr('ARR-02', 'WIN-01', 'WIN-02', 'WIN-04', 'WIN-05')),
    ('7', '**Checkpoint 1**: re-solve 5 problems from memory', ch(F, 'mock-1', 'Mock interview 1')),
    ('8-10', 'Binary search and selection, sorting', pr('SRT-01', 'SRT-02', 'SRT-03', 'SRT-04')),
    ('11-13', 'Stacks, queues, heaps, caches', pr('STK-02', 'STK-03', 'STK-01', 'WIN-03', 'HEP-01', 'HEP-02', 'CAC-01')),
    ('14', '**Checkpoint 2**: one Hard problem in 40 minutes', pr('STK-01')),
    ('15-17', 'Recursion and backtracking', pr('REC-01', 'REC-02', 'REC-03', 'REC-05', 'REC-04')),
    ('18-20', 'Trees and tries', pr('TRE-01', 'TRE-02', 'TRE-03', 'TRE-04', 'TRE-05')),
    ('21', '**Checkpoint 3**: mixed set of 4 under time', 'Pick from days 1-20'),
    ('22-24', 'Graphs: BFS, topological sort, union-find, Dijkstra, MST', pr('GRF-01', 'GRF-02', 'GRF-03', 'GRF-04', 'GRF-05', 'GRF-06')),
    ('25-27', 'Dynamic programming', pr('DP-01', 'DP-02', 'DP-03', 'DP-04', 'DP-05', 'DP-06', 'DP-07', 'DP-08', 'DP-09')),
    ('28', 'Maths and bits', pr('MTH-01', 'MTH-02')),
    ('29', 'Distributed and streaming follow-ups; ' + ch(D, 'three-ways-windows', 'the same problems in Python, SQL and PySpark'), 'Scaling answers for every mock; rewrite one Python solution in SQL'),
    ('30', '**Final**: ' + ch(F, 'mock-5', 'Mock 5') + ' and ' + ch(F, 'mock-9', 'Mock 9') + ' (45 minutes each)', 'Review'),
]

DAY60 = [
    ('1-5', 'Classical: complexity, arrays, strings, hashing, searching', 'Read and re-type every example; warm-ups'),
    ('6-10', 'Classical: sorting, lists, stacks, queues, heaps', 'Easy and Medium problems from those chapters'),
    ('11-15', 'Classical: trees, graphs, recursion, DP, maths', 'Medium problems from those chapters'),
    ('16-30', 'FAANG Coding: follow the 30-day plan at half speed', 'Two problems a day with the 15-step method'),
    ('31-38', 'Distributed Algorithms: all chapters, including the ' + ch(D, 'scenarios-batch', '30 production scenarios'), 'Re-run every simulation with your own parameters'),
    ('39-45', 'Platform Internals: all chapters, then two ' + ch(P, 'projects-storage', 'mini projects'), 'Explain each chapter in two minutes; build the projects before reading the reference code'),
    ('46-55', 'Hard problems and timed mocks: ' + ', '.join(ch(F, f'mock-{n}', f'Mock {n}') for n in (4, 6, 7, 8, 10)), 'Every Hard problem; one mock every other day'),
    ('56-60', 'Revision with the Quick Reference', 'Final mocks and your error log'),
]


def html():
    """The three plans as learning stages (design_system.plan_stages, the shared GenAI stage design). Ticks are My learning topics."""
    import design_system as ds
    from dsaref.kit import inline

    def rows(data, more):
        return [(w, inline(t), f'{more}: {inline(m)}', '') for w, t, m in data]
    u = 'dsa/#roadmaps'
    return (h3('15-day focused revision') + p('For experienced data engineers with an interview soon. About 2 hours a day.')
            + ds.plan_stages('dsa-rm15', 'DSA 15-day revision', rows(DAY15, 'Problems'), u, group=True)
            + h3('30-day FAANG-level preparation') + p('For candidates comfortable with Python who need stronger problem solving. About 1.5 hours a day; days 7, 14 and 21 are checkpoints.')
            + ds.plan_stages('dsa-rm30', 'DSA 30-day preparation', rows(DAY30, 'Problems'), u, group=True)
            + h3('60-day comprehensive mastery') + p('From fundamentals to distributed algorithms. About 1 hour a day.')
            + ds.plan_stages('dsa-rm60', 'DSA 60-day mastery', [(w, inline(t), f'Practice: {inline(m)}', f'{_days(w)} days · about {_days(w)} hours')
                                                                 for w, t, m in DAY60], u))


def _days(w):
    a, _, b = w.partition('-')
    return int(b or a) - int(a) + 1
