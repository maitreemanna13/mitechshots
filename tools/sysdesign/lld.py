"""System Design track 4: Low-Level Design (modules 21 to 23 here; case studies in lld_cases.py)."""
from sysdesign.kit import (chapter, concept, p, h3, h4, ul, ol, table, defs, tip, why, warn, answer, mistakes, followups, refs,
                           see, link, py, untested, diagram, pros_cons, inline, esc)

TRACK = {
    'title': 'Low-Level', 'accent': 'Design',
    'lead': 'Object-oriented design, SOLID, the 22 classic design patterns, concurrency in Python, and complete low-level design '
            'problems with tested implementations.',
    'desc': 'Low-level design in Python: SOLID principles, creational, structural and behavioural design patterns, threads, processes, '
            'asyncio, locks and deadlocks, and LLD case studies such as a parking lot, elevator, vending machine and expense sharing.',
    'when': 'alongside High-Level Design. LLD rounds ask for working, extensible code; every implementation here runs with tests.',
}

GOF = 'https://en.wikipedia.org/wiki/Design_Patterns'
PYDOC = 'https://docs.python.org/3/library/'


def pattern(name, *, problem, sketch, code, real, pros, cons, avoid, follow):
    """One design pattern card: problem, class sketch, tested Python, real-world use, trade-offs, when not to use it."""
    hid = 'pat-' + name.lower().replace(' ', '-')
    return (f'<div class="sd-pat" id="{hid}"><h3>{esc(name)}</h3>' + p('**Problem it solves:** ' + problem)
            + diagram(sketch) + py(code) + p('**Real-world use:** ' + real) + pros_cons(pros, cons)
            + p('**When not to use it:** ' + avoid)
            + '<p><strong>Interview follow-ups:</strong></p>' + ul(*follow) + '</div>')


def oo_design():
    return chapter('sd-oo-design', 'Object-Oriented Design and SOLID', 'Beginner',
        defs(('Class and object', 'A class defines state and behaviour; an object is one instance with its own state.'),
             ('Encapsulation', 'Hide internal state behind methods that keep it valid (a balance changed only through deposit and withdraw).'),
             ('Abstraction', 'Expose what something does, not how (a `PaymentGateway` with `charge()`, whatever the provider).'),
             ('Inheritance', 'A subclass reuses and specialises a base class. Use for true "is-a" relationships; deep hierarchies become rigid.'),
             ('Polymorphism', 'Code works with the abstraction and each implementation behaves in its own way.'),
             ('Composition', 'An object is built from other objects it owns ("has-a"); their lifetimes are tied (an order and its line items).'),
             ('Aggregation', 'An object refers to others that live independently (a team and its members).'),
             ('Association', 'Any relationship in which objects know about each other (a driver and a car).'),
             ('Dependency injection', 'Pass collaborators in (constructor parameters) instead of creating them inside, so they can be replaced in tests and configuration.'),
             ('Interface / abstract class', 'In Python: `abc.ABC` with `@abstractmethod`, or structural `typing.Protocol`.')),
        h3('SOLID'),
        table(('Principle', 'Meaning', 'Smell it prevents'),
              ('Single responsibility', 'A class has one reason to change', 'A `ReportService` that queries, formats and emails'),
              ('Open/closed', 'Add behaviour by adding code, not editing working code', 'A growing `if provider == ...` chain'),
              ('Liskov substitution', 'Subclasses must honour the base class\'s contract', 'A `ReadOnlyFile` subclass whose `write()` raises'),
              ('Interface segregation', 'Small, focused interfaces', 'Clients forced to implement methods they never use'),
              ('Dependency inversion', 'High-level code depends on abstractions, and concrete classes are injected', 'Business logic importing a specific database driver')),
        py('''
            from abc import ABC, abstractmethod

            class Notifier(ABC):                                  # dependency inversion: depend on this, not on email or SMS
                @abstractmethod
                def send(self, to: str, text: str) -> str: ...

            class EmailNotifier(Notifier):
                def send(self, to, text): return f"email to {to}: {text}"

            class SmsNotifier(Notifier):
                def send(self, to, text): return f"sms to {to}: {text[:20]}"

            class DiscountRule(ABC):                              # open/closed: new rules are new classes
                @abstractmethod
                def apply(self, total: float) -> float: ...

            class PercentOff(DiscountRule):
                def __init__(self, pct): self.pct = pct
                def apply(self, total): return total * (1 - self.pct / 100)

            class FlatOff(DiscountRule):
                def __init__(self, amount): self.amount = amount
                def apply(self, total): return max(0.0, total - self.amount)

            class Checkout:                                       # single responsibility: pricing; notification is injected
                def __init__(self, rules, notifier: Notifier):
                    self.rules, self.notifier = rules, notifier
                def total(self, amount):
                    for r in self.rules:
                        amount = r.apply(amount)
                    return round(amount, 2)
                def complete(self, customer, amount):
                    t = self.total(amount)
                    return self.notifier.send(customer, f"Paid {t}")

            print(Checkout([PercentOff(10), FlatOff(5)], EmailNotifier()).complete("asha@example.com", 200))
            print(Checkout([FlatOff(50)], SmsNotifier()).complete("+91-90000-00000", 40))

            class FakeNotifier(Notifier):                          # injected in a test: no email is sent
                def __init__(self): self.sent = []
                def send(self, to, text): self.sent.append((to, text)); return "recorded"
            fake = FakeNotifier()
            Checkout([PercentOff(50)], fake).complete("test", 10)
            assert fake.sent == [("test", "Paid 5.0")]
            print("test with an injected fake passed")
        '''),
        h3('DRY, KISS, YAGNI and separation of concerns'),
        ul('**DRY** (don\'t repeat yourself): one authoritative place for each piece of knowledge. Duplicated code that changes for different reasons is not real duplication; merging it couples unrelated things.',
           '**KISS** (keep it simple): the simplest design that meets today\'s requirements and is easy to change.',
           '**YAGNI** (you aren\'t gonna need it): do not build extension points for imagined requirements.',
           '**Separation of concerns:** keep domain logic, persistence, transport and presentation apart, so each can change alone.'),
        tip('Prefer composition to inheritance. Inheritance couples the subclass to the parent\'s internals; composition lets you swap '
            'parts at runtime and keeps classes small.', 'Design tip'),
        answer('I model the domain with small classes that each have one responsibility, depend on abstractions that I inject, extend by '
               'adding classes rather than editing working ones, prefer composition over inheritance, and keep the design no more general '
               'than the requirements demand.'),
        followups(('When is inheritance the right choice?', 'For a genuine "is-a" relationship where subclasses honour the parent\'s contract '
                   '(Liskov) and share behaviour, such as different shapes of a vehicle in a parking lot. Even then, keep hierarchies shallow.'),
                  ('ABC or Protocol in Python?', 'ABC for a nominal contract you control and want enforced at instantiation; Protocol for '
                   'structural typing when you want to accept any object with the right methods, including third-party ones.')),
        refs(('Python: abc module', PYDOC + 'abc.html'), ('Python typing: Protocol', PYDOC + 'typing.html#typing.Protocol'),
             ('Robert C. Martin: The Principles of OOD', 'http://butunclebob.com/ArticleS.UncleBob.PrinciplesOfOod')),
    )


def creational():
    return chapter('sd-patterns-creational', 'Design Patterns: Creational', 'Intermediate',
        p('Creational patterns control how objects are made, so code depends on what it needs rather than how it is constructed.'),
        pattern('Singleton', problem='Exactly one instance of something shared, such as a configuration registry or connection pool.',
                sketch='Config\n  - _instance: Config (class attribute)\n  + instance() -> Config',
                code='''
                    class Config:
                        _instance = None
                        def __new__(cls):
                            if cls._instance is None:
                                cls._instance = super().__new__(cls)
                                cls._instance.values = {}
                            return cls._instance
                    a, b = Config(), Config()
                    a.values["env"] = "prod"
                    print(b.values, a is b)
                ''', real='Logging configuration, a process-wide connection pool.',
                pros=('One shared instance, created lazily.',), cons=('Global state hides dependencies and makes tests share state.', 'Needs locking for thread-safe lazy creation.'),
                avoid='In most Python code: a module-level object is already a singleton, and passing the instance in (dependency injection) keeps tests isolated.',
                follow=('How would you make it thread-safe?', 'Why do many teams call Singleton an anti-pattern?')),
        pattern('Factory Method', problem='Create objects without the caller naming concrete classes, so new types can be added in one place.',
                sketch='ReaderFactory\n  + create(path) -> Reader\nReader <- CsvReader, JsonReader, ParquetReader',
                code='''
                    import json
                    class CsvReader:
                        def read(self, text): return [line.split(",") for line in text.strip().splitlines()]
                    class JsonReader:
                        def read(self, text): return json.loads(text)
                    READERS = {".csv": CsvReader, ".json": JsonReader}
                    def reader_for(path):
                        ext = path[path.rfind("."):]
                        if ext not in READERS: raise ValueError(f"no reader for {ext}")
                        return READERS[ext]()
                    print(reader_for("orders.csv").read("id,amt\\n1,20"))
                    print(reader_for("orders.json").read('[{"id": 1}]'))
                ''', real='Choosing a file reader, database dialect or payment provider by configuration.',
                pros=('Callers depend on an interface.', 'New types register in one place.'), cons=('An extra indirection for simple cases.',),
                avoid='When there is only one implementation and no sign of a second.', follow=('How would plugins register themselves?', 'Factory function or factory class in Python?')),
        pattern('Abstract Factory', problem='Create families of related objects that must match (a cloud provider\'s storage, queue and secret clients).',
                sketch='CloudFactory\n  + storage(); + queue()\nAwsFactory, AzureFactory implement CloudFactory',
                code='''
                    class AwsFactory:
                        def storage(self): return "S3Client"
                        def queue(self): return "SqsClient"
                    class AzureFactory:
                        def storage(self): return "BlobClient"
                        def queue(self): return "ServiceBusClient"
                    def build_pipeline(factory):
                        return f"pipeline using {factory.storage()} and {factory.queue()}"
                    print(build_pipeline(AwsFactory())); print(build_pipeline(AzureFactory()))
                ''', real='Multi-cloud SDK wrappers, UI toolkits with themed widget families.',
                pros=('Guarantees consistent families.', 'Swaps a whole family at once.'), cons=('Adding a new product type changes every factory.',),
                avoid='When products do not need to match each other.', follow=('Abstract Factory versus Factory Method?', 'How does this relate to dependency injection containers?')),
        pattern('Builder', problem='Construct complex objects step by step, with validation, without huge constructors.',
                sketch='JobBuilder\n  + source(); + transform(); + target(); + build() -> Job',
                code='''
                    class SparkJobBuilder:
                        def __init__(self): self._cfg = {"conf": {}}
                        def name(self, n): self._cfg["name"] = n; return self
                        def source(self, s): self._cfg["source"] = s; return self
                        def conf(self, k, v): self._cfg["conf"][k] = v; return self
                        def build(self):
                            missing = {"name", "source"} - self._cfg.keys()
                            if missing: raise ValueError(f"missing {missing}")
                            return dict(self._cfg)
                    job = (SparkJobBuilder().name("daily_orders").source("s3://bucket/orders/")
                           .conf("spark.sql.shuffle.partitions", 400).build())
                    print(job)
                ''', real='HTTP request builders, query builders, Spark\'s `SparkSession.builder`.',
                pros=('Readable construction; validation at build time.',), cons=('More code than a dataclass with defaults.',),
                avoid='When a dataclass with keyword arguments and defaults is clear enough, which in Python is often.', follow=('How is this different from keyword arguments?', 'How would you make built objects immutable?')),
        pattern('Prototype', problem='Create new objects by copying a configured template, when construction is expensive or the configuration is complex.',
                sketch='Prototype\n  + clone() -> Prototype',
                code='''
                    import copy
                    template = {"retries": 3, "alerts": ["oncall@example.com"], "tags": {"team": "data"}}
                    job_a = copy.deepcopy(template); job_a["tags"]["pipeline"] = "orders"
                    job_b = copy.deepcopy(template); job_b["alerts"].append("finance@example.com")
                    print(template); print(job_a); print(job_b)
                ''', real='Copying a pipeline template per source; game entities spawned from templates.',
                pros=('Cheap creation of preconfigured objects.',), cons=('Shallow versus deep copy mistakes share nested state.',),
                avoid='When objects are cheap to create from parameters.', follow=('What goes wrong with copy.copy here?', 'How would you clone objects holding open connections?')),
        refs(('Design Patterns (Gamma et al., 1994)', GOF), ('Python: copy module', PYDOC + 'copy.html')),
    )


def structural():
    return chapter('sd-patterns-structural', 'Design Patterns: Structural', 'Intermediate',
        p('Structural patterns compose classes and objects into larger structures while keeping them flexible.'),
        pattern('Adapter', problem='Make an existing class work with an interface it was not written for.',
                sketch='Client -> Target interface <- Adapter -> Adaptee (third-party API)',
                code='''
                    class LegacyPayments:                       # third-party: amounts in paise, different method name
                        def make_payment(self, paise, ref): return {"ok": True, "ref": ref, "paise": paise}
                    class PaymentAdapter:                       # our interface: charge(amount_rupees, order_id)
                        def __init__(self, legacy): self.legacy = legacy
                        def charge(self, amount, order_id):
                            r = self.legacy.make_payment(round(amount * 100), order_id)
                            return "charged" if r["ok"] else "failed"
                    print(PaymentAdapter(LegacyPayments()).charge(499.5, "o-1"))
                ''', real='Wrapping vendor SDKs, legacy systems, or different cloud APIs behind one interface.',
                pros=('Reuse without changing either side.',), cons=('An extra layer; leaky if the interfaces differ in meaning.',),
                avoid='When you own both sides and can align the interfaces.', follow=('Adapter versus Facade?', 'How do you test the adapter?')),
        pattern('Decorator', problem='Add behaviour (retries, caching, logging) to an object or function without changing it.',
                sketch='Component <- ConcreteComponent\nComponent <- Decorator (wraps a Component)',
                code='''
                    import functools
                    def retry(times):
                        def wrap(fn):
                            @functools.wraps(fn)
                            def inner(*a, **k):
                                for attempt in range(1, times + 1):
                                    try: return fn(*a, **k)
                                    except ConnectionError as e:
                                        print(f"attempt {attempt} failed: {e}")
                                raise ConnectionError("gave up")
                            return inner
                        return wrap
                    calls = {"n": 0}
                    @retry(times=3)
                    def fetch():
                        calls["n"] += 1
                        if calls["n"] < 3: raise ConnectionError("timeout")
                        return "data"
                    print(fetch())
                ''', real='Python function decorators, middleware stacks, I/O stream wrappers.',
                pros=('Composable behaviours; open/closed.',), cons=('Many layers make stack traces and ordering harder to follow.',),
                avoid='When the behaviour belongs in the class itself and is always needed.', follow=('Python decorators versus the GoF Decorator?', 'Why use functools.wraps?')),
        pattern('Facade', problem='Give a simple interface to a complex subsystem.',
                sketch='Client -> IngestFacade -> (Validator, Storage, Catalog, Notifier)',
                code='''
                    class Validator:
                        def check(self, rows): return [r for r in rows if r.get("id") is not None]
                    class Storage:
                        def write(self, rows): return f"s3://lake/bronze/batch-{len(rows)}.parquet"
                    class Catalog:
                        def register(self, path): return f"registered {path}"
                    class IngestFacade:
                        def __init__(self): self.v, self.s, self.c = Validator(), Storage(), Catalog()
                        def ingest(self, rows):
                            good = self.v.check(rows)
                            return self.c.register(self.s.write(good))
                    print(IngestFacade().ingest([{"id": 1}, {"id": None}, {"id": 3}]))
                ''', real='SDK clients that hide many service calls; a pipeline "run" method.',
                pros=('Simplifies use and decouples clients from internals.',), cons=('Can grow into a god object.',),
                avoid='When clients genuinely need fine-grained control.', follow=('How do you stop a facade becoming a god class?', 'Facade versus API gateway?')),
        pattern('Proxy', problem='Control access to an object: lazy loading, caching, access checks or remote calls.',
                sketch='Client -> Subject <- RealSubject\n                 <- Proxy (holds RealSubject)',
                code='''
                    class Warehouse:
                        def query(self, sql): return f"rows for {sql!r}"
                    class CachingAuthProxy:
                        def __init__(self, real, allowed): self.real, self.allowed, self.cache = real, allowed, {}
                        def query(self, user, sql):
                            if user not in self.allowed: return "denied"
                            if sql not in self.cache:
                                self.cache[sql] = self.real.query(sql)
                            return self.cache[sql]
                    p_ = CachingAuthProxy(Warehouse(), {"asha"})
                    print(p_.query("asha", "SELECT 1")); print(p_.query("ben", "SELECT 1")); print(len(p_.cache), "cached query")
                ''', real='ORM lazy loading, gRPC client stubs, access-control wrappers.',
                pros=('Transparent extra behaviour.',), cons=('Hidden cost: a local-looking call may be remote and slow.',),
                avoid='When the indirection hides latency that callers must reason about.', follow=('Proxy versus Decorator?', 'What are the dangers of remote proxies?')),
        pattern('Composite', problem='Treat individual objects and groups of objects uniformly (trees).',
                sketch='Node <- Task (leaf)\nNode <- Group (children: list[Node])',
                code='''
                    class Task:
                        def __init__(self, name, minutes): self.name, self.minutes = name, minutes
                        def duration(self): return self.minutes
                    class Group:
                        def __init__(self, name, *children): self.name, self.children = name, children
                        def duration(self): return sum(c.duration() for c in self.children)
                    dag = Group("daily", Group("ingest", Task("orders", 10), Task("customers", 5)), Task("report", 7))
                    print("total minutes if run sequentially:", dag.duration())
                ''', real='File systems, UI trees, nested pipeline task groups.',
                pros=('Uniform recursive operations.',), cons=('Hard to restrict which children a group may contain.',),
                avoid='When the structure is flat.', follow=('How would you compute duration if groups run in parallel?', 'How do you prevent cycles?')),
        pattern('Bridge', problem='Vary an abstraction and its implementation independently, avoiding a class for every combination.',
                sketch='Report (abstraction) -> Renderer (implementation)\nDailyReport, AuditReport x HtmlRenderer, CsvRenderer',
                code='''
                    class HtmlRenderer:
                        def render(self, title, rows): return f"<h1>{title}</h1>" + "".join(f"<p>{r}</p>" for r in rows)
                    class CsvRenderer:
                        def render(self, title, rows): return "\\n".join([title] + [str(r) for r in rows])
                    class Report:
                        def __init__(self, renderer): self.renderer = renderer
                    class DailyReport(Report):
                        def output(self): return self.renderer.render("Daily", [1, 2])
                    print(DailyReport(HtmlRenderer()).output()); print(DailyReport(CsvRenderer()).output())
                ''', real='Drivers (JDBC-style) behind a database API; reports times output formats.',
                pros=('Avoids a combinatorial explosion of subclasses.',), cons=('More upfront structure.',),
                avoid='When only one dimension varies.', follow=('Bridge versus Strategy?', 'Where do database drivers fit?')),
        pattern('Flyweight', problem='Share common state between huge numbers of small objects to save memory.',
                sketch='FlyweightFactory -> shared intrinsic state\nobjects keep only extrinsic state',
                code='''
                    import sys
                    class Currency:
                        _pool = {}
                        def __new__(cls, code):
                            if code not in cls._pool:
                                obj = super().__new__(cls); obj.code = code; cls._pool[code] = obj
                            return cls._pool[code]
                    rows = [(i, 10.0, Currency("INR" if i % 2 else "USD")) for i in range(100_000)]
                    print("distinct currency objects:", len({id(r[2]) for r in rows}))
                    print("interned strings share memory too:", sys.intern("customer_id") is sys.intern("customer_id"))
                ''', real='String interning, dictionary encoding in Parquet, glyph caches.',
                pros=('Large memory savings for repeated values.',), cons=('Shared state must be immutable.',),
                avoid='When objects are few or mostly unique.', follow=('How does dictionary encoding in columnar files apply this idea?', 'Why must flyweights be immutable?')),
        refs(('Design Patterns (Gamma et al., 1994)', GOF), ('Python: functools.wraps', PYDOC + 'functools.html#functools.wraps')),
    )


def behavioural():
    return chapter('sd-patterns-behavioural', 'Design Patterns: Behavioural', 'Intermediate',
        p('Behavioural patterns organise how objects communicate and divide responsibilities.'),
        pattern('Strategy', problem='Choose an algorithm at runtime without conditionals spread through the code.',
                sketch='Context -> Strategy <- FifoStrategy, PriorityStrategy',
                code='''
                    def fifo(jobs): return sorted(jobs, key=lambda j: j["submitted"])
                    def shortest_first(jobs): return sorted(jobs, key=lambda j: j["minutes"])
                    class Scheduler:
                        def __init__(self, strategy): self.strategy = strategy
                        def order(self, jobs): return [j["name"] for j in self.strategy(jobs)]
                    jobs = [{"name": "a", "submitted": 1, "minutes": 30}, {"name": "b", "submitted": 2, "minutes": 5}]
                    print(Scheduler(fifo).order(jobs), Scheduler(shortest_first).order(jobs))
                ''', real='Pricing rules, compression codecs, retry policies, scheduling policies.',
                pros=('Swappable behaviour, easy to test.',), cons=('Clients must know which strategy to pick.',),
                avoid='When there is one algorithm.', follow=('Strategy versus State?', 'In Python, when is a plain function enough?')),
        pattern('Observer', problem='Notify many dependents when something changes, without the subject knowing them concretely.',
                sketch='Subject -> [Observer]  (subscribe, notify)',
                code='''
                    class EventBus:
                        def __init__(self): self.subs = {}
                        def subscribe(self, topic, fn): self.subs.setdefault(topic, []).append(fn)
                        def publish(self, topic, event):
                            return [fn(event) for fn in self.subs.get(topic, [])]
                    bus = EventBus()
                    bus.subscribe("order_placed", lambda e: f"email for {e['id']}")
                    bus.subscribe("order_placed", lambda e: f"stock reserved for {e['id']}")
                    print(bus.publish("order_placed", {"id": "o-1"}))
                ''', real='UI events, in-process domain events, webhooks; Kafka is the distributed version.',
                pros=('Loose coupling; easy to add reactions.',), cons=('Hard to trace flows; slow or failing observers affect the publisher if called synchronously.',),
                avoid='When the order and failure handling of reactions matter: use explicit orchestration.', follow=('How do you stop a failing observer breaking the publisher?', 'In-process observer versus a message broker?')),
        pattern('Command', problem='Turn a request into an object so it can be queued, logged, retried or undone.',
                sketch='Invoker -> Command(execute, undo) -> Receiver',
                code='''
                    class AddColumn:
                        def __init__(self, schema, col): self.schema, self.col = schema, col
                        def execute(self): self.schema.append(self.col)
                        def undo(self): self.schema.remove(self.col)
                    schema, history = ["id", "amount"], []
                    for c in (AddColumn(schema, "currency"), AddColumn(schema, "country")):
                        c.execute(); history.append(c)
                    history.pop().undo()
                    print(schema)
                ''', real='Task queues, migrations with up and down steps, editor undo.',
                pros=('Queueing, logging, undo and retries come naturally.',), cons=('Many small classes.',),
                avoid='For simple direct calls with no need to defer or undo.', follow=('How do database migrations use this pattern?', 'How do you make commands idempotent?')),
        pattern('State', problem='An object changes behaviour with its state; replace large if/else on a status field with state objects.',
                sketch='Order -> State <- Pending, Paid, Shipped (each decides allowed transitions)',
                code='''
                    TRANSITIONS = {"PENDING": {"pay": "PAID", "cancel": "CANCELLED"},
                                   "PAID": {"ship": "SHIPPED", "refund": "REFUNDED"},
                                   "SHIPPED": {}, "CANCELLED": {}, "REFUNDED": {}}
                    class Order:
                        def __init__(self): self.state = "PENDING"
                        def apply(self, action):
                            nxt = TRANSITIONS[self.state].get(action)
                            if nxt is None: raise ValueError(f"cannot {action} when {self.state}")
                            self.state = nxt; return self.state
                    o = Order(); print(o.apply("pay"), o.apply("ship"))
                    try: o.apply("cancel")
                    except ValueError as e: print(e)
                ''', real='Order lifecycles, connection states, workflow steps.',
                pros=('Illegal transitions are impossible; each state is testable.',), cons=('Many states make many classes (a table, as here, is often enough).',),
                avoid='For two or three states with trivial rules.', follow=('Transition table or state classes?', 'How do you persist state machines?')),
        pattern('Template Method', problem='Fix the steps of an algorithm in a base class and let subclasses fill in some steps.',
                sketch='Pipeline.run(): extract() -> transform() -> load()   (subclasses override steps)',
                code='''
                    class Pipeline:
                        def run(self):
                            rows = self.extract()
                            return self.load(self.transform(rows))
                        def transform(self, rows): return rows          # default step
                    class OrdersPipeline(Pipeline):
                        def extract(self): return [{"amt": 10}, {"amt": -1}]
                        def transform(self, rows): return [r for r in rows if r["amt"] > 0]
                        def load(self, rows): return f"loaded {len(rows)} rows"
                    print(OrdersPipeline().run())
                ''', real='Framework hooks (unittest setUp and tearDown), ETL base classes.',
                pros=('Reuses the skeleton, enforces order.',), cons=('Inheritance coupling; hard to combine variations.',),
                avoid='When steps vary independently: inject strategies instead.', follow=('Template Method versus Strategy?', 'What is the Hollywood principle?')),
        pattern('Chain of Responsibility', problem='Pass a request along handlers until one handles it, or let each handler process and pass it on.',
                sketch='Handler -> next Handler -> next Handler',
                code='''
                    def auth(req, nxt): return "401" if not req.get("token") else nxt(req)
                    def rate(req, nxt): return "429" if req.get("count", 0) > 100 else nxt(req)
                    def handler(req): return "200 OK"
                    def chain(*mws, end):
                        def call(req, i=0):
                            return end(req) if i == len(mws) else mws[i](req, lambda r: call(r, i + 1))
                        return call
                    app = chain(auth, rate, end=handler)
                    print(app({"token": "t"}), app({}), app({"token": "t", "count": 500}))
                ''', real='HTTP middleware, logging handlers, approval workflows.',
                pros=('Add or reorder steps easily.',), cons=('A request may fall off the end unhandled; ordering bugs.',),
                avoid='When every request must go through a fixed, known sequence: just call them.', follow=('How is middleware ordering decided?', 'How do you guarantee a request is handled?')),
        pattern('Iterator', problem='Traverse a collection without exposing how it is stored; produce items lazily.',
                sketch='Iterable -> Iterator(__next__)',
                code='''
                    def paginate(fetch_page):
                        cursor = None
                        while True:
                            items, cursor = fetch_page(cursor)
                            yield from items
                            if cursor is None: return
                    pages = {None: ([1, 2], "c1"), "c1": ([3, 4], "c2"), "c2": ([5], None)}
                    print(list(paginate(lambda c: pages[c])))
                ''', real='Python generators, database cursors, paginated API clients.',
                pros=('Lazy, memory-efficient, uniform traversal.',), cons=('Single pass; state hidden in the generator.',),
                avoid='When random access is needed.', follow=('How would you add retry to a paginating generator?', 'Why are generators good for large files?')),
        pattern('Mediator', problem='Many objects interacting directly become tangled; route their interactions through one coordinator.',
                sketch='Colleagues -> Mediator -> Colleagues',
                code='''
                    class ControlTower:
                        def __init__(self): self.runway_free, self.queue = True, []
                        def request_landing(self, flight):
                            if self.runway_free:
                                self.runway_free = False; return f"{flight} cleared to land"
                            self.queue.append(flight); return f"{flight} hold, position {len(self.queue)}"
                        def runway_cleared(self):
                            self.runway_free = True
                            return self.request_landing(self.queue.pop(0)) if self.queue else "runway idle"
                    t = ControlTower()
                    print(t.request_landing("AI101")); print(t.request_landing("6E202")); print(t.runway_cleared())
                ''', real='Chat rooms, UI dialogs, workflow orchestrators.',
                pros=('Reduces many-to-many coupling.',), cons=('The mediator can become complex and central.',),
                avoid='When interactions are few.', follow=('Mediator versus Observer?', 'How does an orchestrator saga resemble a mediator?')),
        pattern('Visitor', problem='Add operations to a stable object structure without changing its classes.',
                sketch='Node.accept(visitor) -> visitor.visit_<Node>(node)',
                code='''
                    class Col:
                        def __init__(self, name): self.name = name
                        def accept(self, v): return v.visit_col(self)
                    class Add:
                        def __init__(self, l, r): self.l, self.r = l, r
                        def accept(self, v): return v.visit_add(self)
                    class ToSql:
                        def visit_col(self, c): return c.name
                        def visit_add(self, a): return f"({a.l.accept(self)} + {a.r.accept(self)})"
                    class Columns:
                        def visit_col(self, c): return {c.name}
                        def visit_add(self, a): return a.l.accept(self) | a.r.accept(self)
                    expr = Add(Col("price"), Add(Col("tax"), Col("fee")))
                    print(expr.accept(ToSql()), sorted(expr.accept(Columns())))
                ''', real='Compilers and query planners walking expression trees (column pruning, SQL generation).',
                pros=('New operations without touching node classes.',), cons=('Adding a node type changes every visitor.',),
                avoid='When the node types change often.', follow=('How does Python\'s ast.NodeVisitor work?', 'How would structural pattern matching replace this?')),
        pattern('Memento', problem='Capture and restore an object\'s state without exposing its internals.',
                sketch='Originator.save() -> Memento; Caretaker keeps Mementos; Originator.restore(m)',
                code='''
                    import copy
                    class StreamState:
                        def __init__(self): self.offsets = {}
                        def save(self): return copy.deepcopy(self.offsets)           # the memento (a checkpoint)
                        def restore(self, m): self.offsets = copy.deepcopy(m)
                    s = StreamState(); s.offsets = {"p0": 100, "p1": 250}
                    checkpoint = s.save()
                    s.offsets["p0"] = 180                                           # processing continues, then fails
                    s.restore(checkpoint)
                    print("restored offsets:", s.offsets)
                ''', real='Checkpoints in stream processing, editor undo, game saves.',
                pros=('Encapsulated snapshots; simple recovery.',), cons=('Snapshots can be large and frequent.',),
                avoid='When state can be rebuilt cheaply from a log.', follow=('How do streaming engines checkpoint state?', 'Memento versus event sourcing?')),
        refs(('Design Patterns (Gamma et al., 1994)', GOF), ('Python: ast.NodeVisitor', PYDOC + 'ast.html#ast.NodeVisitor')),
    )


def concurrency():
    return chapter('sd-concurrency', 'Concurrency and Multithreading', 'Advanced',
        table(('Term', 'Meaning'),
              ('Concurrency', 'Several tasks in progress at once; they may take turns on one core'),
              ('Parallelism', 'Several tasks executing at the same instant on several cores'),
              ('Process', 'Separate memory space; communication by pipes, queues or shared memory; more expensive to start'),
              ('Thread', 'Shares memory with other threads of the process; cheap, but shared state needs synchronisation'),
              ('I/O-bound', 'Time spent waiting on network or disk: threads or asyncio help'),
              ('CPU-bound', 'Time spent computing: needs parallel processes (or native code that releases the GIL)')),
        h3('The GIL and runtime differences'),
        p('In the standard CPython build, the **global interpreter lock** lets only one thread execute Python bytecode at a time, so '
          'threads speed up I/O-bound work but not pure-Python CPU-bound work. Libraries such as NumPy release the GIL inside native code. '
          'CPython 3.13 added an optional free-threaded build (PEP 703) without the GIL, initially experimental; other runtimes differ. '
          'Check which build you run before assuming either behaviour.'),
        table(('Workload', 'Tool', 'Why'),
              ('Many network calls', '`asyncio`, or a `ThreadPoolExecutor`', 'Waiting overlaps; little CPU'),
              ('CPU-heavy pure Python', '`ProcessPoolExecutor` / `multiprocessing`', 'Separate processes, separate GILs'),
              ('Heavy numeric work', 'NumPy, Polars, Arrow (native code)', 'Vectorised code releases the GIL and is far faster'),
              ('Data larger than one machine', 'Spark, Dask, Ray', 'Distributed processing')),
        h3('Race conditions and locks'),
        p('A race condition happens when the result depends on how operations interleave. `counter += 1` is a read, an add and a write; '
          'two threads can read the same old value. The example forces the bad interleaving deterministically, then shows the fix.'),
        py('''
            import threading
            balance = {"v": 100}
            both_read = threading.Barrier(2)
            first_written = threading.Event()
            def withdraw_unsafe(amount, write_first):
                seen = balance["v"]            # read
                both_read.wait()               # force the bad interleaving: both threads read before either writes
                if not write_first: first_written.wait()
                balance["v"] = seen - amount   # write based on a stale read
                if write_first: first_written.set()

            ts = [threading.Thread(target=withdraw_unsafe, args=(50, True)), threading.Thread(target=withdraw_unsafe, args=(30, False))]
            for t in ts: t.start()
            for t in ts: t.join()
            print("without a lock:", balance["v"], "(expected 20: the 50 withdrawal was overwritten and lost)")

            balance["v"] = 100
            lock = threading.Lock()
            def withdraw_safe(amount):
                with lock:                     # read-modify-write as one critical section
                    balance["v"] -= amount
            ts = [threading.Thread(target=withdraw_safe, args=(a,)) for a in (30, 50)]
            for t in ts: t.start()
            for t in ts: t.join()
            print("with a lock:", balance["v"])
        '''),
        h3('Deadlock, starvation and how to avoid them'),
        p('A **deadlock** needs four conditions together: mutual exclusion, hold-and-wait, no preemption and a circular wait. Break the '
          'circle by always acquiring locks in one global order, or use timeouts and back off. **Starvation** is a task never getting '
          'the resource because others keep winning; fair queues and bounded priority inversion prevent it.'),
        py('''
            import threading
            a, b = threading.Lock(), threading.Lock()
            both_hold_first = threading.Barrier(2)
            out = []

            def worker(name, first, second, timeout):
                with first:
                    both_hold_first.wait()                 # each thread now holds one lock and wants the other
                    if second.acquire(timeout=timeout):
                        second.release(); out.append(f"{name}: done")
                    else:
                        out.append(f"{name}: would deadlock, timed out and backed off")

            # opposite lock order: a circular wait. Without timeouts both threads would wait forever.
            th = [threading.Thread(target=worker, args=("t1", a, b, 0.1)), threading.Thread(target=worker, args=("t2", b, a, 1.0))]
            for t in th: t.start()
            for t in th: t.join()
            print(sorted(out))

            # the real fix: one global lock order (always a, then b), so a circular wait cannot form
            out = []
            def ordered(name):
                with a:
                    with b:
                        out.append(f"{name}: done")
            th = [threading.Thread(target=ordered, args=(n,)) for n in ("t1", "t2")]
            for t in th: t.start()
            for t in th: t.join()
            print(sorted(out))
        '''),
        h3('Producer-consumer with a bounded queue'),
        py('''
            import queue, threading
            q = queue.Queue(maxsize=5)          # bounded: producers block when consumers fall behind (backpressure)
            results, lock = [], threading.Lock()
            def producer(n):
                for i in range(n): q.put(i)
                q.put(None)                     # one stop signal per consumer
                q.put(None)
            def consumer():
                while (item := q.get()) is not None:
                    with lock: results.append(item * item)
            threads = [threading.Thread(target=producer, args=(20,)), threading.Thread(target=consumer), threading.Thread(target=consumer)]
            for t in threads: t.start()
            for t in threads: t.join()
            print(len(results), "items processed; sum of squares =", sum(results), "(expected", sum(i * i for i in range(20)), ")")
        '''),
        h3('Thread pools, futures and asyncio'),
        py('''
            import asyncio, time
            from concurrent.futures import ThreadPoolExecutor

            def fetch(i):                         # stands in for a blocking HTTP call
                time.sleep(0.1); return i * 10
            t0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=10) as pool:
                futures = [pool.submit(fetch, i) for i in range(10)]
                values = [f.result() for f in futures]
            print(f"thread pool: {values[:3]}... 10 calls of 0.1 s took {time.perf_counter() - t0:.1f} s, not 1.0 s")

            async def fetch_async(i):
                await asyncio.sleep(0.1); return i * 10
            async def main():
                sem = asyncio.Semaphore(5)        # at most 5 calls in flight: protect the remote service
                async def limited(i):
                    async with sem: return await fetch_async(i)
                return await asyncio.gather(*(limited(i) for i in range(10)))
            t0 = time.perf_counter()
            res = asyncio.run(main())
            print(f"asyncio with a semaphore of 5: {len(res)} results in {time.perf_counter() - t0:.1f} s (two waves)")
        '''),
        untested('''
            from concurrent.futures import ProcessPoolExecutor

            def checksum(path):                    # CPU-bound: hash a large file
                import hashlib
                h = hashlib.sha256()
                with open(path, "rb") as f:
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        h.update(chunk)
                return path, h.hexdigest()

            if __name__ == "__main__":             # required on Windows and macOS (spawn start method)
                with ProcessPoolExecutor() as pool:
                    for path, digest in pool.map(checksum, ["a.bin", "b.bin"]):
                        print(path, digest)
        ''', 'Python', 'process pools need importable functions and real files; the page builder runs examples in an in-memory namespace, which worker processes cannot import.'),
        defs(('Mutex / Lock', 'One holder at a time.'), ('RLock', 'A lock the same thread may acquire again (re-entrant).'),
             ('Semaphore', 'Up to N holders: limits concurrency to a resource.'), ('Condition / Event', 'Wait until another thread signals a state change.'),
             ('Thread-safe structures', '`queue.Queue` is thread-safe; plain lists and dicts are safe only for single operations under the GIL, not for read-modify-write sequences.')),
        answer('I match the tool to the bottleneck: asyncio or threads for I/O-bound work, processes or native vectorised code for CPU-bound '
               'work, and distributed engines beyond one machine. I keep shared state minimal, protect read-modify-write sequences with '
               'locks, avoid deadlocks with a global lock order and timeouts, use bounded queues for backpressure, and limit concurrency '
               'to remote services with semaphores.'),
        mistakes('Expecting threads to speed up pure-Python CPU work on the standard build.', 'Unbounded queues between producers and consumers.',
                 'Taking locks in different orders in different code paths.', 'Calling blocking functions inside asyncio coroutines (blocks the event loop).'),
        refs(('Python: threading', PYDOC + 'threading.html'), ('Python: asyncio', PYDOC + 'asyncio.html'), ('Python: concurrent.futures', PYDOC + 'concurrent.futures.html'),
             ('PEP 703: Making the GIL optional', 'https://peps.python.org/pep-0703/')),
    )


def chapters():
    from sysdesign import lld_cases
    return [oo_design(), creational(), structural(), behavioural(), concurrency()] + lld_cases.chapters()
