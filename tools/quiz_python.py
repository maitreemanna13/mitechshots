"""Python practice sets (Practice), one per Python guide. Original questions.

A question with `code` shows that snippet. With `run=True`, verify_quiz.py executes the snippet exactly as shown and
asserts that what it prints equals the option marked correct (or, with `error`, that it raises that exception).
Needs numpy and pandas for the data engineering set: python verify_quiz.py
"""

PY_FUNDAMENTALS = dict(
    slug='python-fundamentals',
    path='practice/python/python-fundamentals/',
    title='Python fundamentals: practice set',
    kicker='Python practice',
    about='Python',
    topics=['Python', 'OOP', 'Practice'],
    source='tools/quiz_python.py',
    shuffle=True,
    intro=('15 questions on the Python behaviour interviewers probe: references, mutable defaults, closures, inheritance, '
           'exceptions and generators. Most ask what a snippet prints, and every one of those answers was checked by running the code. '
           'At the end you get a score per topic.'),
    more=[('Python Reference.html', 'Python guide')],
    questions=[
        dict(domain='Core syntax & data', mono=True, run=True,
             q='What does this print?',
             code='a = [1, 2, 3]\nb = a\nb.append(4)\nprint(a)',
             options=['[1, 2, 3, 4]', '[1, 2, 3]', '[4, 1, 2, 3]', 'NameError'], answer=0,
             explain=('<code>b = a</code> copies the reference, not the list, so both names point to the same object. '
                      'Use <code>a.copy()</code>, <code>list(a)</code> or <code>a[:]</code> for a shallow copy.')),
        dict(domain='Core syntax & data', mono=True, run=True,
             q='What does this print?',
             code='print(0.1 + 0.2 == 0.3)',
             options=['False', 'True', '0.3', 'TypeError'], answer=0,
             explain=('0.1 and 0.2 have no exact binary representation, so the sum is 0.30000000000000004. Compare floats with '
                      '<code>math.isclose()</code>, and use <code>decimal.Decimal</code> for money.')),
        dict(domain='Core syntax & data', mono=True, run=True,
             q='What does this print?',
             code="d = {'a': 1, 'b': 2, 'a': 3}\nprint(d)",
             options=["{'a': 3, 'b': 2}", "{'a': 1, 'b': 2}", "{'b': 2, 'a': 3}", 'KeyError'], answer=0,
             explain=('A repeated key in a dict literal is not an error: the last value wins, and the key keeps the position of its '
                      'first appearance. Dicts preserve insertion order (guaranteed since Python 3.7).')),
        dict(domain='Core syntax & data', mono=True, run=True,
             q='What does this print?',
             code="s = 'pipeline'\nprint(s[-4:], s[::-1][:3])",
             options=['line eni', 'pipe eni', 'line pip', 'line enil'], answer=0,
             explain=('<code>s[-4:]</code> takes the last four characters. <code>s[::-1]</code> reverses the string '
                      '(<code>enilepip</code>) and <code>[:3]</code> takes its first three.')),
        dict(domain='Functions', mono=True, run=True,
             q='What does this print?',
             code='def add(x, items=[]):\n    items.append(x)\n    return items\n\nadd(1)\nprint(add(2))',
             options=['[1, 2]', '[2]', '[1]', 'TypeError'], answer=0,
             explain=('Default values are evaluated once, when the function is defined, so every call shares the same list. '
                      'Use <code>items=None</code> and create the list inside the function.')),
        dict(domain='Functions', mono=True, run=True,
             q='What does this print?',
             code='print([x * 2 for x in range(5) if x % 2])',
             options=['[2, 6]', '[0, 4, 8]', '[0, 2, 4, 6, 8]', '[1, 3]'], answer=0,
             explain='<code>x % 2</code> is truthy for odd numbers, so only 1 and 3 pass the filter, and each is doubled.'),
        dict(domain='Functions', mono=True, run=True,
             q='What does this print?',
             code='funcs = [lambda: i for i in range(3)]\nprint([f() for f in funcs])',
             options=['[2, 2, 2]', '[0, 1, 2]', '[0, 0, 0]', 'NameError'], answer=0,
             explain=('Closures look up <code>i</code> when they are called, not when they are created, and by then the loop has '
                      'finished with i = 2. Bind the value now with a default argument: <code>lambda i=i: i</code>.')),
        dict(domain='Functions', mono=True, run=True,
             q='What does this print?',
             code='def f(a, *args, **kwargs):\n    return len(args), sorted(kwargs)\n\nprint(f(1, 2, 3, x=4))',
             options=["(2, ['x'])", "(3, ['x'])", "(2, [4])", "(3, {'x': 4})"], answer=0,
             explain=('<code>a</code> takes 1, <code>*args</code> collects the remaining positional values (2, 3) and '
                      '<code>**kwargs</code> collects keyword arguments as a dict. Sorting a dict gives its keys.')),
        dict(domain='OOP', mono=True, run=True,
             q='What does this print?',
             code='class Batch:\n    rows = []\n\na, b = Batch(), Batch()\na.rows.append(1)\nprint(b.rows)',
             options=['[1]', '[]', 'AttributeError', 'None'], answer=0,
             explain=('<code>rows</code> is a class attribute, shared by every instance, and <code>append</code> mutates it in place. '
                      'Create per-instance state in <code>__init__</code>: <code>self.rows = []</code>.')),
        dict(domain='OOP', mono=True, run=True,
             q='What does this print?',
             code=("class A:\n    def who(self): return 'A'\n\nclass B(A):\n    def who(self): return 'B' + super().who()\n\n"
                   "class C(A):\n    def who(self): return 'C' + super().who()\n\nclass D(B, C):\n    pass\n\nprint(D().who())"),
             options=['BCA', 'BA', 'CBA', 'BACA'], answer=0,
             explain=('The method resolution order of D is D, B, C, A. <code>super()</code> means "next class in the MRO", '
                      'not "my parent", so B\'s super() call goes to C, and C\'s goes to A. Check it with <code>D.__mro__</code>.')),
        dict(domain='OOP', mono=True, run=True,
             q='What does this print?',
             code=('from dataclasses import dataclass\n\n@dataclass\nclass Point:\n    x: int\n    y: int\n\n'
                   'class Plain:\n    def __init__(self, x, y):\n        self.x, self.y = x, y\n\n'
                   'print(Point(1, 2) == Point(1, 2), Plain(1, 2) == Plain(1, 2))'),
             options=['True False', 'True True', 'False False', 'False True'], answer=0,
             explain=('@dataclass generates <code>__eq__</code> that compares fields. A plain class inherits identity comparison '
                      'from <code>object</code>, so two separate instances are never equal unless you define <code>__eq__</code>.')),
        dict(domain='Exceptions', mono=True, run=True,
             q='What does this print?',
             code="def f():\n    try:\n        return 'try'\n    finally:\n        print('finally', end=' ')\n\nprint(f())",
             options=['finally try', 'try finally', 'try', 'finally'], answer=0,
             explain=('The finally block runs before the function actually returns, so its output comes first. '
                      'That is why finally is the place to close files and connections.')),
        dict(domain='Exceptions', mono=True, run=True,
             q='What does this print?',
             code="try:\n    int('x')\nexcept Exception:\n    print('general')\nexcept ValueError:\n    print('value')",
             options=['general', 'value', 'general value', 'ValueError'], answer=0,
             explain=('Except clauses are tried top to bottom and the first match wins. ValueError is a subclass of Exception, '
                      'so the second clause can never run. Put the most specific exceptions first.')),
        dict(domain='Generators & decorators', mono=True, run=True,
             q='What does this print?',
             code='g = (x for x in range(3))\nprint(sum(g), sum(g))',
             options=['3 0', '3 3', '0 3', '6 0'], answer=0,
             explain=('A generator can be consumed only once. The first <code>sum</code> uses up 0, 1, 2; the second finds it empty. '
                      'Use a list if you need to iterate twice, or a generator when the data is too big to hold in memory.')),
        dict(domain='Generators & decorators', mono=True, run=True,
             q='What does this print?',
             code=('def double(fn):\n    def wrapper(*args):\n        return fn(*args) * 2\n    return wrapper\n\n'
                   '@double\ndef inc(x):\n    return x + 1\n\nprint(inc(3), inc.__name__)'),
             options=['8 wrapper', '8 inc', '7 wrapper', '4 inc'], answer=0,
             explain=('The decorator replaces <code>inc</code> with <code>wrapper</code>, which doubles (3 + 1). The name is lost too, '
                      'which confuses logs and debuggers; decorate the wrapper with <code>@functools.wraps(fn)</code> to keep it.')),
    ],
)

PY_DATA_ENGINEERING = dict(
    slug='python-for-data-engineers',
    path='practice/python/python-for-data-engineers/',
    title='Python for data engineers: practice set',
    kicker='Python practice',
    about='Python',
    topics=['Python', 'pandas', 'NumPy', 'Practice'],
    source='tools/quiz_python.py',
    shuffle=True,
    intro=('15 questions on the Python a data engineer uses daily: functional tools, exceptions, classes for pipelines, NumPy '
           'and pandas. Every "what does this print" answer was checked by running the code with NumPy 2 and pandas 2. '
           'At the end you get a score per topic.'),
    more=[('Python for Data Engineers Reference.html', 'Python for Data Engineers guide'), ('Python Reference.html', 'Python guide')],
    questions=[
        dict(domain='Functional programming', mono=True, run=True,
             q='What does this print?',
             code='nums = [1, 2, 3]\nprint(list(map(lambda x: x * 10, filter(lambda x: x > 1, nums))))',
             options=['[20, 30]', '[10, 20, 30]', '[2, 3]', '[False, True, True]'], answer=0,
             explain=('<code>filter</code> keeps 2 and 3, then <code>map</code> multiplies each by 10. Both are lazy in Python 3, '
                      'hence the <code>list()</code>. A comprehension says the same thing: <code>[x * 10 for x in nums if x &gt; 1]</code>.')),
        dict(domain='Functional programming', mono=True, run=True,
             q='What does this print?',
             code='from functools import reduce\nprint(reduce(lambda acc, x: acc * x, [1, 2, 3, 4]))',
             options=['24', '10', '[1, 2, 6, 24]', '4'], answer=0,
             explain=('<code>reduce</code> folds the list into one value: ((1 × 2) × 3) × 4. For running results use '
                      '<code>itertools.accumulate</code> instead.')),
        dict(domain='Functional programming', mono=True, run=True,
             q='What does this print?',
             code="rows = [('b', 2), ('a', 3), ('c', 1)]\nprint(sorted(rows, key=lambda r: r[1])[0], max(rows)[0])",
             options=["('c', 1) c", "('a', 3) a", "('c', 1) a", "('b', 2) c"], answer=0,
             explain=('With <code>key</code>, sorting compares the second element, so (\'c\', 1) comes first. Without a key, tuples '
                      'compare element by element, so <code>max</code> picks the largest first element, \'c\'.')),
        dict(domain='Modules & exceptions',
             q='Why do scripts use <code>if __name__ == "__main__":</code>?',
             options=['So the code below it runs only when the file is executed directly, not when it is imported as a module',
                      'It is required for Python to find the main function',
                      'It makes the script run faster by skipping imports',
                      'It marks the file as a package'], answer=0,
             explain=('When a file is imported, <code>__name__</code> is the module name; when it is run, it is "__main__". '
                      'The guard lets you import functions from a job script (for tests, for example) without running the job.')),
        dict(domain='Modules & exceptions', mono=True, run=True,
             q='What does this print?',
             code=("class PipelineError(Exception):\n    pass\n\ntry:\n    raise PipelineError('bad row 42')\n"
                   "except Exception as e:\n    print(type(e).__name__, e)"),
             options=['PipelineError bad row 42', 'Exception bad row 42', "PipelineError('bad row 42')", 'bad row 42'], answer=0,
             explain=('<code>except Exception</code> catches subclasses too, but the object keeps its real type. '
                      'Printing an exception prints its message. Custom exception classes let callers handle pipeline failures specifically.')),
        dict(domain='Modules & exceptions', mono=True, run=True,
             q='What does this print?',
             code=("try:\n    x = 1\nexcept ValueError:\n    print('error', end=' ')\nelse:\n    print('ok', end=' ')\n"
                   "finally:\n    print('done')"),
             options=['ok done', 'done', 'error done', 'ok'], answer=0,
             explain=('<code>else</code> runs only when the try block raised nothing; <code>finally</code> always runs. '
                      'Put code that should run only on success in else, so its own errors are not caught by the except.')),
        dict(domain='OOP for pipelines', mono=True, run=True, error='TypeError',
             q='What happens when this runs?',
             code=("from abc import ABC, abstractmethod\n\nclass Source(ABC):\n    @abstractmethod\n    def read(self): ...\n\n"
                   "src = Source()"),
             options=['TypeError: you cannot instantiate a class with abstract methods', 'It creates the object; read() returns None',
                      'NotImplementedError when the class is defined', 'AttributeError: read is not defined'], answer=0,
             explain=('A class with unimplemented abstract methods cannot be instantiated. Subclasses such as CsvSource or '
                      'S3Source must implement <code>read()</code>, which is how a base class enforces a contract for every source.')),
        dict(domain='OOP for pipelines', mono=True, run=True, error='AttributeError',
             q='What happens when this runs?',
             code=("class Job:\n    def __init__(self):\n        self._status = 'new'\n\n    @property\n    def status(self):\n"
                   "        return self._status\n\njob = Job()\njob.status = 'done'"),
             options=['AttributeError, because the property has no setter', "job.status becomes 'done'",
                      "job._status becomes 'done'", 'Nothing: the assignment is silently ignored'], answer=0,
             explain=('A property without a setter is read-only. Add <code>@status.setter</code> with validation if callers should change it. '
                      'The leading underscore on <code>_status</code> is only a convention; Python does not enforce privacy.')),
        dict(domain='NumPy', mono=True, run=True,
             q='What does this print?',
             code='import numpy as np\n\na = np.array([[1, 2], [3, 4]])\nprint((a + np.array([10, 20])).tolist())',
             options=['[[11, 22], [13, 24]]', '[[11, 12], [23, 24]]', '[[11, 2], [3, 24]]', 'ValueError: shapes do not match'], answer=0,
             explain=('Broadcasting stretches the 1-D array across each row of the 2 × 2 array, so 10 is added to the first column '
                      'and 20 to the second. Shapes are compared from the right; (2, 2) and (2,) are compatible.')),
        dict(domain='NumPy', mono=True, run=True,
             q='What does this print?',
             code='import numpy as np\n\na = np.arange(5)\nb = a[1:3]\nb[0] = 99\nprint(a.tolist())',
             options=['[0, 99, 2, 3, 4]', '[0, 1, 2, 3, 4]', '[99, 1, 2, 3, 4]', '[0, 1, 99, 3, 4]'], answer=0,
             explain=('Basic slicing in NumPy returns a view that shares memory with the original array, unlike slicing a Python list. '
                      'Use <code>a[1:3].copy()</code> when you need an independent array.')),
        dict(domain='NumPy', mono=True, run=True,
             q='What does this print?',
             code='import numpy as np\n\nx = np.array([1.0, np.nan])\nprint(np.nan == np.nan, np.isnan(x).tolist())',
             options=['False [False, True]', 'True [False, True]', 'False [False, False]', 'True [True, True]'], answer=0,
             explain='NaN is not equal to anything, including itself, so test for it with <code>np.isnan</code> (or <code>pd.isna</code>), never with ==.'),
        dict(domain='pandas', mono=True, run=True,
             q='What does this print?',
             code='import pandas as pd\n\nprint(pd.Series([1, None, 3]).mean())',
             options=['2.0', 'nan', '1.3333333333333333', 'TypeError'], answer=0,
             explain=('pandas turns None into NaN and skips missing values in aggregations by default (<code>skipna=True</code>), '
                      'so the mean is (1 + 3) / 2. Plain Python would fail on None.')),
        dict(domain='pandas', mono=True, run=True,
             q='What does this print?',
             code=("import pandas as pd\n\ndf = pd.DataFrame({'k': ['a', 'b', 'a'], 'v': [1, 2, 3]})\n"
                   "print(df.groupby('k')['v'].sum().to_dict())"),
             options=["{'a': 4, 'b': 2}", "{'a': 1, 'b': 2}", "{'a': [1, 3], 'b': [2]}", "{'v': 6}"], answer=0,
             explain='groupby splits rows by key, sums v within each group, and returns a Series indexed by the key.'),
        dict(domain='pandas', mono=True, run=True,
             q='What does this print?',
             code=("import pandas as pd\n\norders = pd.DataFrame({'cust': [1, 1], 'amount': [100, 50]})\n"
                   "emails = pd.DataFrame({'cust': [1, 1], 'email': ['a@x.com', 'a@y.com']})\n"
                   "merged = orders.merge(emails, on='cust')\nprint(len(merged), merged['amount'].sum())"),
             options=['4 300', '2 150', '4 150', '2 300'], answer=0,
             explain=('Two matching rows on each side give 2 × 2 = 4 rows, so every amount is counted twice. Deduplicate the lookup table '
                      'first, or pass <code>validate="many_to_one"</code> to make merge raise an error on this fan-out.')),
        dict(domain='pandas', mono=True, run=True,
             q='What does this print?',
             code=("import pandas as pd\n\ns = pd.to_datetime(['2026-01-05', 'not a date'], errors='coerce')\nprint(s.isna().tolist())"),
             options=['[False, True]', '[False, False]', 'ValueError', '[True, True]'], answer=0,
             explain=('<code>errors="coerce"</code> turns values that cannot be parsed into NaT instead of raising, so one bad row '
                      'does not fail the job. Count the NaT values afterwards and alert if there are too many.')),
    ],
)

PYTHON_SETS = [PY_FUNDAMENTALS, PY_DATA_ENGINEERING]
