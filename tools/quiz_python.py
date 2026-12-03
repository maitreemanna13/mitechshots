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

PY_OOP = dict(
    slug='python-oop-advanced',
    path='practice/python/python-oop-advanced/',
    title='Python OOP and advanced topics: practice set',
    kicker='Python practice',
    about='Python',
    topics=['Python', 'OOP', 'Encapsulation', 'Practice'],
    source='tools/quiz_python.py',
    shuffle=True,
    intro=('15 questions on object-oriented Python as interviews test it: encapsulation, overriding, dunder methods, class design, '
           'context managers and generator pipelines. Every "what does this print" answer was checked by running the code. '
           'At the end you get a score per topic.'),
    more=[('Python Reference.html', 'Python guide'), ('Python for Data Engineers Reference.html', 'Python for Data Engineers guide')],
    questions=[
        dict(domain='Encapsulation', mono=True, run=True,
             q='What does this print?',
             code=('class Account:\n    def __init__(self):\n        self.__balance = 100\n\n'
                   "a = Account()\nprint(hasattr(a, '__balance'), a._Account__balance)"),
             options=['False 100', 'True 100', 'AttributeError', 'False None'], answer=0,
             explain=('A double leading underscore triggers name mangling: inside the class, <code>__balance</code> is stored as '
                      '<code>_Account__balance</code>. It avoids accidental clashes in subclasses; it is not real privacy, '
                      'because the mangled name is still reachable.')),
        dict(domain='Encapsulation', mono=True, run=True,
             q='What does this print?',
             code=('class Temperature:\n    def __init__(self, c):\n        self.celsius = c\n\n    @property\n    def celsius(self):\n'
                   '        return self._c\n\n    @celsius.setter\n    def celsius(self, value):\n        if value < -273.15:\n'
                   "            raise ValueError('below absolute zero')\n        self._c = value\n\n"
                   "try:\n    t = Temperature(-300)\n    print('created')\nexcept ValueError as e:\n    print('rejected:', e)"),
             options=['rejected: below absolute zero', 'created', 'AttributeError', 'rejected: -300'], answer=0,
             explain=('<code>self.celsius = c</code> in <code>__init__</code> goes through the property setter, so validation applies '
                      'from the moment the object is created. That is the point of encapsulating state behind a property: '
                      'every write path is checked.')),
        dict(domain='Encapsulation', mono=True, run=True,
             q='What does this print?',
             code='class Job:\n    def __init__(self):\n        self._retries = 3\n\njob = Job()\njob._retries = 10\nprint(job._retries)',
             options=['10', '3', 'AttributeError', 'PermissionError'], answer=0,
             explain=('A single leading underscore is only a convention meaning "internal, do not rely on this". Python does not '
                      'enforce it. Use a property (or a method) when changes need to be controlled.')),
        dict(domain='Inheritance & overriding', mono=True, run=True,
             q='What does this print?',
             code=("class Loader:\n    def run(self):\n        return f'{self.extract()} -> load'\n\n    def extract(self):\n"
                   "        return 'base extract'\n\nclass S3Loader(Loader):\n    def extract(self):\n        return 's3 extract'\n\n"
                   'print(S3Loader().run())'),
             options=['s3 extract -> load', 'base extract -> load', 'AttributeError', 'base extract'], answer=0,
             explain=('Methods are looked up on the actual object, so <code>run()</code>, defined in the base class, calls the '
                      'overriding <code>extract()</code> of S3Loader. This is the template method pattern: the base class fixes the '
                      'steps, and subclasses override individual steps.')),
        dict(domain='Inheritance & overriding', mono=True, run=True,
             q='What does this print?',
             code=("class Base:\n    def __init__(self):\n        self.name = 'base'\n\nclass Child(Base):\n    def __init__(self):\n"
                   "        self.size = 1\n\nc = Child()\nprint(hasattr(c, 'name'), c.size)"),
             options=['False 1', 'True 1', "base 1", 'TypeError'], answer=0,
             explain=('Overriding <code>__init__</code> replaces the parent\'s initialiser completely. Unless Child calls '
                      '<code>super().__init__()</code>, the attributes Base sets up never exist.')),
        dict(domain='Inheritance & overriding', mono=True, run=True,
             q='What does this print?',
             code=('class Calc:\n    def add(self, a, b):\n        return a + b\n\n    def add(self, a, b, c):\n        return a + b + c\n\n'
                   "try:\n    print(Calc().add(1, 2))\nexcept TypeError:\n    print('TypeError')"),
             options=['TypeError', '3', 'None', 'SyntaxError'], answer=0,
             explain=('Python has no method overloading: the second <code>def add</code> simply replaces the first, so '
                      '<code>add</code> now requires three arguments. Use default values, <code>*args</code> or '
                      '<code>functools.singledispatchmethod</code> instead.')),
        dict(domain='Inheritance & overriding', mono=True, run=True,
             q='What does this print?',
             code='print(isinstance(True, int), issubclass(bool, int), True + True)',
             options=['True True 2', 'False False TypeError', 'True False 2', 'False True True'], answer=0,
             explain=('<code>bool</code> is a subclass of <code>int</code>, so True behaves like 1 in arithmetic. It matters when '
                      'validating input: <code>isinstance(x, int)</code> also accepts booleans.')),
        dict(domain='Dunder methods', mono=True, run=True,
             q='What does this print?',
             code=('class Point:\n    def __init__(self, x):\n        self.x = x\n\n    def __eq__(self, other):\n        return self.x == other.x\n\n'
                   "try:\n    print(len({Point(1), Point(1)}))\nexcept TypeError:\n    print('TypeError')"),
             options=['TypeError', '1', '2', '0'], answer=0,
             explain=('Defining <code>__eq__</code> without <code>__hash__</code> sets <code>__hash__</code> to None, so instances '
                      'cannot go in sets or be dict keys. Define <code>__hash__</code> from the same fields, or use '
                      '<code>@dataclass(frozen=True)</code>.')),
        dict(domain='Dunder methods', mono=True, run=True,
             q='What does this print?',
             code="class Table:\n    def __repr__(self):\n        return 'Table(orders)'\n\nprint(str(Table()), [Table()])",
             options=['Table(orders) [Table(orders)]', '<__main__.Table object> [Table(orders)]', 'Table(orders) [<Table>]', 'TypeError'], answer=0,
             explain=('<code>str()</code> falls back to <code>__repr__</code> when there is no <code>__str__</code>, and containers '
                      'always show their items\' repr. Defining a clear <code>__repr__</code> makes logs and debugging far easier.')),
        dict(domain='Dunder methods', mono=True, run=True,
             q='What does this print?',
             code=('class Batch:\n    def __init__(self, rows):\n        self.rows = rows\n\n    def __len__(self):\n        return len(self.rows)\n\n'
                   'print(bool(Batch([])), bool(Batch([1, 2])))'),
             options=['False True', 'True True', 'False False', 'TypeError'], answer=0,
             explain=('Without <code>__bool__</code>, Python uses <code>__len__</code> for truthiness, so an empty Batch is falsy. '
                      'Handy, but surprising in <code>if batch:</code> checks if you expected "is not None".')),
        dict(domain='Dunder methods', mono=True, run=True,
             q='What does this print?',
             code=('class Money:\n    def __init__(self, v):\n        self.v = v\n\n    def __add__(self, other):\n        return Money(self.v + other.v)\n\n'
                   "try:\n    print(sum([Money(1), Money(2)]).v)\nexcept TypeError:\n    print('TypeError')"),
             options=['TypeError', '3', '0', 'AttributeError'], answer=0,
             explain=('<code>sum()</code> starts from 0, so the first step is <code>0 + Money(1)</code>. int cannot add a Money, and '
                      'Money has no <code>__radd__</code>, so it fails. Add <code>__radd__</code> (treating 0 as the start value) or '
                      'pass a start: <code>sum(items, Money(0))</code>.')),
        dict(domain='Class design', mono=True, run=True,
             q='What does this print?',
             code=("class Config:\n    def __init__(self, env):\n        self.env = env\n\n    @classmethod\n    def from_dict(cls, d):\n"
                   "        return cls(d['env'])\n\nclass ProdConfig(Config):\n    pass\n\n"
                   "print(type(ProdConfig.from_dict({'env': 'prod'})).__name__)"),
             options=['ProdConfig', 'Config', 'dict', 'TypeError'], answer=0,
             explain=('A classmethod receives the class it was called on as <code>cls</code>, so alternative constructors return the '
                      'right subclass. A staticmethod that hard-codes <code>Config(...)</code> would always return a Config.')),
        dict(domain='Class design', mono=True, run=True,
             q='What does this print?',
             code=("class Row:\n    __slots__ = ('id', 'value')\n\n    def __init__(self, id, value):\n        self.id, self.value = id, value\n\n"
                   "r = Row(1, 'a')\ntry:\n    r.extra = True\n    print('added')\nexcept AttributeError:\n    print('AttributeError')"),
             options=['AttributeError', 'added', 'TypeError', 'None'], answer=0,
             explain=('<code>__slots__</code> replaces the per-instance <code>__dict__</code> with fixed attributes. That saves memory '
                      'when you create millions of small objects and catches typos in attribute names, at the cost of flexibility.')),
        dict(domain='Context managers & generators', mono=True, run=True,
             q='What does this print?',
             code=("class Suppress:\n    def __enter__(self):\n        return self\n\n    def __exit__(self, exc_type, exc, tb):\n"
                   "        print('exit', exc_type.__name__, end=' ')\n        return True\n\nwith Suppress():\n    1 / 0\nprint('after')"),
             options=['exit ZeroDivisionError after', 'ZeroDivisionError', 'exit ZeroDivisionError', 'after'], answer=0,
             explain=('<code>__exit__</code> always runs and receives the exception. Returning True tells Python the exception was '
                      'handled, so execution continues after the block. Return False (or None) to let it propagate; '
                      'swallowing errors silently is rarely what a pipeline wants.')),
        dict(domain='Context managers & generators', mono=True, run=True,
             q='What does this print?',
             code=("def read():\n    for i in range(3):\n        print('read', i, end='; ')\n        yield i\n\n"
                   "def double(rows):\n    for r in rows:\n        print('double', r, end='; ')\n        yield r * 2\n\n"
                   'for x in double(read()):\n    pass'),
             options=['read 0; double 0; read 1; double 1; read 2; double 2;',
                      'read 0; read 1; read 2; double 0; double 1; double 2;',
                      'double 0; double 1; double 2; read 0; read 1; read 2;',
                      'read 0; double 0;'], answer=0,
             explain=('Generators are lazy and pull one item at a time through the whole chain, so each row is read and then doubled '
                      'before the next is read. That is how generator pipelines process files larger than memory.')),
    ],
)

PY_NUMPY_PANDAS = dict(
    slug='numpy-pandas',
    path='practice/python/numpy-pandas/',
    title='NumPy and pandas: practice set',
    kicker='Python practice',
    about='Python',
    topics=['Python', 'NumPy', 'pandas', 'Practice'],
    source='tools/quiz_python.py',
    shuffle=True,
    intro=('15 questions on the NumPy and pandas behaviour that causes real bugs: dtypes and overflow, axes, views and copies, '
           'loc and iloc, missing data, groupby and joins. Every "what does this print" answer was checked by running the code '
           'with NumPy 2 and pandas 2. At the end you get a score per topic.'),
    more=[('Python for Data Engineers Reference.html', 'Python for Data Engineers guide'), ('Python Reference.html', 'Python guide')],
    questions=[
        dict(domain='NumPy arrays & dtypes', mono=True, run=True,
             q='What does this print?',
             code='import numpy as np\n\nprint(np.array([1, 2.5, 3]).dtype)',
             options=['float64', 'int64', 'object', 'mixed'], answer=0,
             explain=('An array has one dtype for all elements, so NumPy upcasts the integers to float. Mixing strings in would '
                      'produce a string dtype; check <code>.dtype</code> after loading data.')),
        dict(domain='NumPy arrays & dtypes', mono=True, run=True,
             q='What does this print?',
             code="import numpy as np\n\na = np.array([200], dtype=np.uint8)\nprint((a + a)[0])",
             options=['144', '400', 'OverflowError', '255'], answer=0,
             explain=('Array arithmetic keeps the dtype and wraps around silently: 400 does not fit in an unsigned 8-bit integer '
                      '(0 to 255), so it becomes 400 − 256 = 144. Choose dtypes wide enough for your results, especially for sums.')),
        dict(domain='NumPy indexing', mono=True, run=True,
             q='What does this print?',
             code='import numpy as np\n\na = np.array([5, -1, 3, -7])\na[a < 0] = 0\nprint(a.tolist())',
             options=['[5, 0, 3, 0]', '[5, 3]', '[0, -1, 0, -7]', '[False, True, False, True]'], answer=0,
             explain=('<code>a &lt; 0</code> is a boolean mask; assigning through it changes only the matching positions, in place '
                      'and without a Python loop.')),
        dict(domain='NumPy indexing', mono=True, run=True,
             q='What does this print?',
             code='import numpy as np\n\na = np.array([5, 6, 7])\nb = a[[0, 1]]\nb[0] = 99\nc = a[0:2]\nc[1] = 42\nprint(a.tolist())',
             options=['[5, 42, 7]', '[99, 42, 7]', '[5, 6, 7]', '[99, 6, 7]'], answer=0,
             explain=('Indexing with a list (fancy indexing) returns a copy, so changing <code>b</code> leaves <code>a</code> alone. '
                      'A slice returns a view, so changing <code>c</code> changes <code>a</code>. Use <code>np.shares_memory</code> when unsure.')),
        dict(domain='NumPy computation', mono=True, run=True,
             q='What does this print?',
             code='import numpy as np\n\na = np.arange(6).reshape(2, 3)\nprint(a.sum(axis=0).tolist(), a.sum(axis=1).tolist())',
             options=['[3, 5, 7] [3, 12]', '[3, 12] [3, 5, 7]', '[15] [15]', '[0, 3] [1, 4, 2, 5]'], answer=0,
             explain=('The array is [[0, 1, 2], [3, 4, 5]]. <code>axis=0</code> collapses the rows, giving one total per column; '
                      '<code>axis=1</code> collapses the columns, giving one total per row.')),
        dict(domain='NumPy computation', mono=True, run=True,
             q='What does this print?',
             code="import numpy as np\n\nx = np.array([1, 5, 10])\nprint(np.where(x > 4, 'big', 'small').tolist())",
             options=["['small', 'big', 'big']", '[1, 2]', "['big', 'big']", "['small', 'small', 'big']"], answer=0,
             explain=('With three arguments, <code>np.where</code> is a vectorised if/else that picks from the second or third argument '
                      'element by element. With one argument it returns the indices where the condition is true instead.')),
        dict(domain='pandas selection', mono=True, run=True,
             q='What does this print?',
             code='import pandas as pd\n\ns = pd.Series([10, 20, 30], index=[2, 0, 1])\nprint(s.loc[0], s.iloc[0])',
             options=['20 10', '10 10', '10 20', '20 20'], answer=0,
             explain=('<code>loc</code> selects by index label (label 0 is the second value), <code>iloc</code> by position. '
                      'With an integer index that is not 0, 1, 2… the two differ, which is a common source of silent bugs.')),
        dict(domain='pandas selection', mono=True, run=True,
             q='What does this print?',
             code="import pandas as pd\n\ndf = pd.DataFrame({'v': range(5)})\nprint(len(df.loc[1:3]), len(df.iloc[1:3]))",
             options=['3 2', '2 2', '3 3', '2 3'], answer=0,
             explain=('Label slices with <code>loc</code> include the end label; position slices with <code>iloc</code> exclude the '
                      'end, like normal Python slicing.')),
        dict(domain='Missing data', mono=True, run=True,
             q='What does this print?',
             code="import pandas as pd\n\nprint(pd.Series(['a', None, 'a', 'b']).value_counts().to_dict())",
             options=["{'a': 2, 'b': 1}", "{'a': 2, None: 1, 'b': 1}", "{'a': 2, 'b': 1, 'NaN': 1}", "{'a': 3, 'b': 1}"], answer=0,
             explain=('<code>value_counts()</code> drops missing values by default, which can hide data quality problems. '
                      'Pass <code>dropna=False</code> to count them.')),
        dict(domain='Missing data', mono=True, run=True,
             q='What does this print?',
             code=("import pandas as pd\n\ndf = pd.DataFrame({'a': [1, None, 3], 'b': [None, None, 6]})\n"
                   "print(len(df.dropna()), df['b'].fillna(0).sum())"),
             options=['1 6.0', '2 6.0', '0 6', '1 NaN'], answer=0,
             explain=('<code>dropna()</code> removes any row with at least one missing value, so only the last row survives; use '
                      '<code>subset=</code> or <code>how="all"</code> to be less aggressive. The column is float because it holds NaN.')),
        dict(domain='Missing data', mono=True, run=True,
             q='What does this print?',
             code='import pandas as pd\n\nprint(pd.Series([1, 2, None]).dtype, pd.Series([1, 2, None], dtype="Int64").dtype)',
             options=['float64 Int64', 'int64 Int64', 'object Int64', 'float64 float64'], answer=0,
             explain=('NaN is a float, so a missing value turns an integer column into float64 and IDs like 1001 become 1001.0. '
                      'The nullable <code>Int64</code> dtype (capital I) keeps integers and stores missing values as <code>&lt;NA&gt;</code>.')),
        dict(domain='Groupby & joins', mono=True, run=True,
             q='What does this print?',
             code=("import pandas as pd\n\ndf = pd.DataFrame({'k': ['a', 'a', 'b'], 'v': [1, 3, 5]})\n"
                   "df['share'] = df['v'] / df.groupby('k')['v'].transform('sum')\nprint(df['share'].tolist())"),
             options=['[0.25, 0.75, 1.0]', '[0.1111, 0.3333, 0.5556]', '[4, 4, 5]', 'ValueError: length mismatch'], answer=0,
             explain=('<code>transform</code> returns a result the same length as the input, aligned to each row, so it can be used '
                      'directly in a calculation. <code>agg</code> would return one row per group instead.')),
        dict(domain='Groupby & joins', mono=True, run=True,
             q='What does this print?',
             code=("import pandas as pd\n\nleft = pd.DataFrame({'id': [1, 2, 3]})\nright = pd.DataFrame({'id': [1, 3], 'name': ['x', 'z']})\n"
                   "m = left.merge(right, on='id', how='left')\nprint(len(m), m['name'].isna().sum())"),
             options=['3 1', '2 0', '3 0', '2 1'], answer=0,
             explain=('A left merge keeps every row of the left table and fills NaN where there is no match. Count the unmatched rows '
                      '(or use <code>indicator=True</code>) after every join, so silent mismatches show up.')),
        dict(domain='Time series & best practice', mono=True, run=True,
             q='What does this print?',
             code=("import pandas as pd\n\nidx = pd.to_datetime(['2026-01-01 09:00', '2026-01-01 18:00', '2026-01-03 10:00'])\n"
                   "s = pd.Series([1, 2, 3], index=idx)\nprint(s.resample('D').sum().tolist())"),
             options=['[3, 0, 3]', '[3, 3]', '[1, 2, 3]', '[3, NaN, 3]'], answer=0,
             explain=('<code>resample</code> creates every period in the range, including 2 January with no data, which gets 0 from '
                      '<code>sum()</code>. <code>groupby(s.index.date)</code> would skip the empty day; know which one your report needs.')),
        dict(domain='Time series & best practice',
             q='You need to set <code>status</code> to <code>"refund"</code> for rows where <code>amount &lt; 0</code>. Which line '
               'works reliably in every pandas version?',
             options=["df.loc[df['amount'] < 0, 'status'] = 'refund'",
                      "df[df['amount'] < 0]['status'] = 'refund'",
                      "df['status'][df['amount'] < 0] = 'refund'",
                      "for row in df.itertuples(): row.status = 'refund'"], answer=0,
             explain=('<code>.loc[row_mask, column]</code> assigns in a single step on the original DataFrame. The chained forms '
                      'assign to a temporary object: older pandas warns (SettingWithCopyWarning), and with Copy-on-Write they never '
                      'change <code>df</code>. itertuples yields read-only tuples.')),
    ],
)

PYTHON_SETS = [PY_FUNDAMENTALS, PY_OOP, PY_DATA_ENGINEERING, PY_NUMPY_PANDAS]
