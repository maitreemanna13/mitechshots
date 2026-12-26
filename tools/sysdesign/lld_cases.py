"""Low-Level Design case studies. Every implementation runs with its tests (assertions) when the site is built."""
from sysdesign.kit import chapter, p, lld


def parking_and_elevator():
    return chapter('sd-lld-classic', 'LLD Case Studies: Parking Lot, Elevator, Vending Machine', 'Intermediate',
        p('Classic object-modelling problems. Interviewers look for clear entities, sensible responsibilities, extensibility '
          '(new vehicle types, new pricing) and correct handling of edge cases and concurrency.'),
        lld('LLD-01', 'Parking lot', 'Intermediate',
            requirements=('Several floors with spots of sizes small, compact and large.', 'Motorcycles fit any spot, cars compact or large, buses only large.',
                          'Issue a ticket on entry; compute the fee on exit with a pluggable pricing policy.', 'Report free spots per floor and size.'),
            entities=(('ParkingLot', 'Owns floors; assigns spots; issues and closes tickets'), ('Floor', 'Holds spots; finds a free spot that fits'),
                      ('Spot', 'Size, id, current vehicle'), ('Vehicle', 'Type and plate; knows which spot sizes fit it'),
                      ('Ticket', 'Vehicle, spot, entry time'), ('PricingPolicy', 'Computes the fee from duration and vehicle type (strategy)')),
            diagram_='''
                ParkingLot 1──* Floor 1──* Spot
                ParkingLot ──> PricingPolicy (interface) <── HourlyPricing
                Ticket ──> Vehicle, Spot
                Vehicle: MOTORCYCLE | CAR | BUS  ──fits──> {SMALL, COMPACT, LARGE}
            ''',
            patterns='Strategy for pricing; a simple factory mapping vehicle type to allowed spot sizes; the lot acts as a facade.',
            code='''
                import math, threading, itertools
                FITS = {"MOTORCYCLE": ("SMALL", "COMPACT", "LARGE"), "CAR": ("COMPACT", "LARGE"), "BUS": ("LARGE",)}

                class Spot:
                    def __init__(self, sid, size): self.sid, self.size, self.vehicle = sid, size, None

                class HourlyPricing:
                    RATES = {"MOTORCYCLE": 10, "CAR": 30, "BUS": 100}
                    def fee(self, vtype, minutes):
                        return self.RATES[vtype] * max(1, math.ceil(minutes / 60))     # first hour always charged

                class ParkingLot:
                    def __init__(self, floors, pricing):
                        self.floors, self.pricing, self.tickets = floors, pricing, {}
                        self.lock, self.ids = threading.Lock(), itertools.count(1)
                    def park(self, plate, vtype, now):
                        with self.lock:                                   # spot search and assignment are one step
                            for size in FITS[vtype]:                      # smallest fitting size first
                                for f, spots in enumerate(self.floors):
                                    for s in spots:
                                        if s.size == size and s.vehicle is None:
                                            s.vehicle = plate
                                            tid = next(self.ids)
                                            self.tickets[tid] = (plate, vtype, s, now)
                                            return tid
                            raise LookupError(f"no free spot for {vtype}")
                    def leave(self, tid, now):
                        with self.lock:
                            plate, vtype, spot, start = self.tickets.pop(tid)       # KeyError: unknown or already used ticket
                            spot.vehicle = None
                            return self.pricing.fee(vtype, now - start)
                    def free(self):
                        return {(f, s.size): sum(1 for x in spots if x.size == s.size and x.vehicle is None)
                                for f, spots in enumerate(self.floors) for s in spots}

                lot = ParkingLot([[Spot("0-S1", "SMALL"), Spot("0-C1", "COMPACT"), Spot("0-L1", "LARGE")],
                                  [Spot("1-C1", "COMPACT")]], HourlyPricing())
                m = lot.park("MH01", "MOTORCYCLE", now=0)               # takes the small spot
                c1 = lot.park("KA05", "CAR", now=0)                     # compact 0-C1
                c2 = lot.park("DL07", "CAR", now=5)                     # compact 1-C1
                c3 = lot.park("UP16", "CAR", now=5)                     # compacts full: the large spot
                try:
                    lot.park("BUS1", "BUS", now=6); raise AssertionError("bus should not fit")
                except LookupError as e:
                    print("bus:", e)
                assert lot.leave(c1, now=61) == 60                      # 61 minutes -> 2 hours x 30
                assert lot.leave(m, now=10) == 10                       # minimum one hour
                assert lot.leave(c3, now=65) == 30
                assert lot.park("BUS1", "BUS", now=70) > 0              # the large spot is free again
                try:
                    lot.leave(c1, now=100); raise AssertionError("ticket reused")
                except KeyError:
                    pass
                print("tests passed")
            ''',
            concurrency='A single lock makes "find a free spot and take it" atomic, so two entry gates never assign the same spot. With many gates, '
                        'lock per floor and size, or keep a queue of free spot ids per size and pop from it.',
            extend='New vehicle types add an entry to FITS; new pricing (weekend rates, subscriptions) is a new policy class; electric charging spots become a spot attribute checked during the search.',
            edges='Lost tickets (look up by plate), a vehicle already inside, exit without payment, a full lot (reject at the gate and show counts), clock changes (use a monotonic or server time).',
            follow=(('How would you find a free spot in O(1)?', 'Keep a set or deque of free spot ids per (floor, size); pop on park and push on leave.'),
                    ('How would you support reservations?', 'A reserved state with an expiry on spots, like seat holds in the ticket booking case.'))),
        lld('LLD-02', 'Elevator system', 'Advanced',
            requirements=('N elevators serve F floors.', 'Hall calls (floor + direction) and car calls (destination buttons).', 'Minimise waiting time; never skip a stop the car committed to.',
                          'Scheduling policy must be replaceable.'),
            entities=(('ElevatorController', 'Receives hall calls and assigns them to cars using a dispatch strategy'), ('Elevator', 'Current floor, direction, stop set; moves one floor per tick'),
                      ('DispatchStrategy', 'Chooses the car for a hall call (nearest suitable car)'), ('Request', 'Floor and direction')),
            diagram_='''
                ElevatorController ──> DispatchStrategy (interface) <── NearestCarStrategy
                ElevatorController 1──* Elevator
                Elevator: floor, direction (UP | DOWN | IDLE), stops: set[int]
                Elevator.step(): move toward the next stop in the current direction (LOOK algorithm)
            ''',
            patterns='Strategy for dispatching; the State of each car (moving up, moving down, idle) drives its step logic.',
            code='''
                class Elevator:
                    def __init__(self, eid, floor=0):
                        self.eid, self.floor, self.dir, self.stops, self.log = eid, floor, 0, set(), []
                    def add_stop(self, f): self.stops.add(f)
                    def step(self):
                        """LOOK: keep going in the current direction while stops remain ahead, then reverse."""
                        if self.floor in self.stops:
                            self.stops.discard(self.floor); self.log.append(self.floor); return
                        if not self.stops: self.dir = 0; return
                        ahead = [s for s in self.stops if (s - self.floor) * self.dir > 0]
                        if self.dir == 0 or not ahead:
                            nearest = min(self.stops, key=lambda s: abs(s - self.floor))
                            self.dir = 1 if nearest > self.floor else -1
                        self.floor += self.dir

                class NearestCar:
                    def choose(self, cars, floor, direction):
                        def cost(c):
                            on_the_way = c.dir == 0 or (c.dir == direction and (floor - c.floor) * c.dir >= 0)
                            return abs(c.floor - floor) + (0 if on_the_way else 2 * 10)   # penalise cars moving away
                        return min(cars, key=cost)

                class Controller:
                    def __init__(self, cars, strategy): self.cars, self.strategy = cars, strategy
                    def hall_call(self, floor, direction):
                        car = self.strategy.choose(self.cars, floor, direction); car.add_stop(floor); return car.eid
                    def tick(self, n=1):
                        for _ in range(n):
                            for c in self.cars: c.step()

                ctl = Controller([Elevator("A", 0), Elevator("B", 9)], NearestCar())
                assert ctl.hall_call(2, 1) == "A"           # A at floor 0 is nearest for floor 2 going up
                assert ctl.hall_call(8, -1) == "B"
                ctl.cars[0].add_stop(6)                       # passenger in A presses 6
                ctl.cars[0].add_stop(1)                       # someone presses 1 while A goes up
                ctl.tick(30)
                print("A served floors in order:", ctl.cars[0].log)
                print("B served floors in order:", ctl.cars[1].log)
                assert ctl.cars[0].log == [1, 2, 6]           # LOOK: 1 and 2 are on the way up, then 6
                assert all(not c.stops for c in ctl.cars)
                print("tests passed")
            ''',
            concurrency='Button presses arrive from many threads; the controller serialises assignment (a lock or a single event loop) while cars step on a timer.',
            extend='Swap NearestCar for a destination-dispatch strategy; add capacity limits, express elevators serving a subset of floors, or a maintenance state.',
            edges='Calls at the car\'s current floor, all cars busy in the wrong direction, power failure (move to the nearest floor and open), duplicate presses (stops is a set).',
            follow=(('Why LOOK instead of first-come-first-served?', 'FCFS makes the car zig-zag; LOOK serves everything on the way before reversing, cutting travel and waiting time.'),
                    ('How would you test fairness?', 'Simulate random calls and measure maximum and P95 waiting time per floor.'))),
        lld('LLD-03', 'Vending machine', 'Intermediate',
            requirements=('Select a product, insert coins, receive the product and change.', 'Cancel returns inserted money.', 'Reject selections that are sold out or cost more than inserted without dispensing.'),
            entities=(('VendingMachine', 'Context: inventory, coins inserted, current state'), ('State', 'Idle, HasMoney, Dispensing: each allows some actions'),
                      ('Inventory', 'Products, prices and counts'), ('ChangeMaker', 'Returns change with the available coins')),
            diagram_='''
                VendingMachine ──> State <── Idle, HasMoney
                VendingMachine ──> Inventory, ChangeMaker
                Idle --insert--> HasMoney --select (enough money)--> dispense --> Idle
                HasMoney --cancel--> refund --> Idle
            ''',
            patterns='State pattern for the machine\'s modes; a greedy change-making strategy (valid for this coin system, checked by tests).',
            code='''
                class Machine:
                    def __init__(self, stock, coins):
                        self.stock, self.coins, self.inserted, self.state = stock, coins, 0, "IDLE"
                    def insert(self, coin):
                        assert coin in (1, 2, 5, 10), "unknown coin"
                        self.inserted += coin; self.coins[coin] = self.coins.get(coin, 0) + 1; self.state = "HAS_MONEY"
                    def cancel(self):
                        refund = self._change(self.inserted); self.inserted, self.state = 0, "IDLE"; return refund
                    def select(self, item):
                        if self.state != "HAS_MONEY": return "insert money first"
                        price, count = self.stock.get(item, (None, 0))
                        if count == 0: return "sold out"
                        if self.inserted < price: return f"insert {price - self.inserted} more"
                        change = self._change(self.inserted - price)
                        if change is None: return "exact change only"
                        self.stock[item] = (price, count - 1); self.inserted, self.state = 0, "IDLE"
                        return item, change
                    def _change(self, amount):
                        out, left = [], amount
                        for c in sorted(self.coins, reverse=True):
                            while left >= c and self.coins[c] > 0:
                                self.coins[c] -= 1; out.append(c); left -= c
                        if left:                                         # could not make change: put coins back
                            for c in out: self.coins[c] += 1
                            return None
                        return out

                vm = Machine({"water": (15, 2), "chips": (20, 0)}, {1: 5, 2: 5, 5: 2, 10: 2})
                assert vm.select("water") == "insert money first"
                vm.insert(10); vm.insert(10)
                assert vm.select("chips") == "sold out"
                result = vm.select("water")
                print("bought:", result)
                assert result == ("water", [5])
                vm.insert(10)
                assert vm.select("water") == "insert 5 more"
                assert vm.cancel() == [10]
                print("tests passed")
            ''',
            concurrency='A physical machine handles one customer at a time; a networked fleet needs inventory updates to be atomic per machine and reconciled centrally.',
            extend='Card payments become another payment state; new products are inventory rows; pricing by time of day is a strategy.',
            edges='Cannot make change (refuse or require exact change before dispensing), sold out after payment, coin jam, power loss mid-transaction (persist state).',
            follow=(('Is greedy change-making always correct?', 'No: it is optimal for canonical coin systems like 1, 2, 5, 10, but not for arbitrary ones (coins 1, 3, 4 and amount 6). A general solution uses dynamic programming.'),
                    ('Where does the State pattern help here?', 'Each state accepts different actions; adding a "maintenance" state does not touch the others.'))),
    )


def utilities():
    return chapter('sd-lld-utilities', 'LLD Case Studies: LRU Cache with TTL, Task Scheduler, Expense Sharing', 'Advanced',
        lld('LLD-04', 'Thread-safe LRU cache with TTL', 'Intermediate',
            requirements=('get and put in O(1).', 'Evict the least recently used entry beyond capacity.', 'Entries expire after a TTL.', 'Safe under concurrent use; report hit ratio.'),
            entities=(('LRUCache', 'Ordered map of key to (value, expiry); lock; stats'), ('Clock', 'Injectable time source so tests are deterministic')),
            diagram_='''
                LRUCache
                  - data: OrderedDict[key -> (value, expires_at)]
                  - lock: RLock;  clock: () -> float
                  + get(key) -> value | None;  + put(key, value, ttl)
            ''',
            patterns='Dependency injection of the clock; OrderedDict gives a hash map plus doubly linked list.',
            code='''
                import threading
                from collections import OrderedDict

                class LRUCache:
                    def __init__(self, capacity, clock):
                        self.cap, self.clock, self.data, self.lock = capacity, clock, OrderedDict(), threading.Lock()
                        self.hits = self.misses = 0
                    def get(self, key):
                        with self.lock:
                            item = self.data.get(key)
                            if item is None or item[1] <= self.clock():
                                self.data.pop(key, None); self.misses += 1; return None
                            self.data.move_to_end(key); self.hits += 1; return item[0]
                    def put(self, key, value, ttl):
                        with self.lock:
                            self.data[key] = (value, self.clock() + ttl); self.data.move_to_end(key)
                            while len(self.data) > self.cap:
                                self.data.popitem(last=False)

                now = [0.0]
                c = LRUCache(2, clock=lambda: now[0])
                c.put("a", 1, ttl=10); c.put("b", 2, ttl=10)
                assert c.get("a") == 1                  # a becomes most recent
                c.put("c", 3, ttl=10)                   # evicts b, the least recently used
                assert c.get("b") is None and c.get("c") == 3
                now[0] = 11
                assert c.get("a") is None               # expired
                # concurrency: 8 threads hammer the cache; size never exceeds capacity
                big = LRUCache(100, clock=lambda: 0)
                def work(t):
                    for i in range(2000): big.put((t, i % 150), i, ttl=5); big.get((t, i % 150))
                th = [threading.Thread(target=work, args=(t,)) for t in range(8)]
                for t in th: t.start()
                for t in th: t.join()
                assert len(big.data) <= 100
                print(f"hit ratio {c.hits}/{c.hits + c.misses}; concurrent test kept size at {len(big.data)}; tests passed")
            ''',
            concurrency='One lock is simple and correct; for high contention, shard the cache into N independent LRUs by key hash.',
            extend='Pluggable eviction (LFU), size-aware eviction by bytes, background expiry, loading on miss with single-flight.',
            edges='Capacity 0, updating an existing key (must refresh order), TTL of 0, very large values (evict by size instead of count).',
            follow=(('Why OrderedDict and not a list?', 'Moving an item to the end and removing the oldest are O(1) in OrderedDict; with a list they are O(n).'),
                    ('How would you build this without OrderedDict?', 'A dict from key to node plus a doubly linked list with sentinel head and tail; see the DSA Classical track.'))),
        lld('LLD-05', 'Task scheduler with dependencies and retries', 'Advanced',
            requirements=('Tasks declare dependencies (a DAG); run each when its dependencies succeed.', 'Retry failed tasks up to N times.', 'Skip tasks downstream of a permanent failure.',
                          'Reject cycles at submission.'),
            entities=(('Task', 'Name, function, dependencies, max retries'), ('Scheduler', 'Validates the DAG, orders tasks topologically, runs and records results'),
                      ('RunRecord', 'Per task: status, attempts')),
            diagram_='''
                Scheduler 1──* Task (deps: list[str])
                Scheduler.run(): Kahn topological order -> execute -> retry -> mark SKIPPED downstream of FAILED
                status: PENDING -> SUCCESS | FAILED | SKIPPED
            ''',
            patterns='Command (each task is an executable object), Template Method for the run loop, graph algorithms for ordering.',
            code='''
                from collections import deque

                class Scheduler:
                    def __init__(self): self.tasks = {}
                    def add(self, name, fn, deps=(), retries=0): self.tasks[name] = (fn, list(deps), retries)
                    def order(self):
                        indeg = {t: 0 for t in self.tasks}
                        for t, (_, deps, _) in self.tasks.items():
                            for d in deps:
                                if d not in self.tasks: raise ValueError(f"{t} depends on unknown {d}")
                                indeg[t] += 1
                        q, out = deque(sorted(t for t, n in indeg.items() if n == 0)), []
                        while q:
                            t = q.popleft(); out.append(t)
                            for u, (_, deps, _) in sorted(self.tasks.items()):
                                if t in deps:
                                    indeg[u] -= 1
                                    if indeg[u] == 0: q.append(u)
                        if len(out) != len(self.tasks): raise ValueError("cycle detected")
                        return out
                    def run(self):
                        status, attempts = {}, {}
                        for t in self.order():
                            fn, deps, retries = self.tasks[t]
                            if any(status[d] != "SUCCESS" for d in deps):
                                status[t] = "SKIPPED"; continue
                            for attempt in range(1, retries + 2):
                                attempts[t] = attempt
                                try: fn(); status[t] = "SUCCESS"; break
                                except Exception: status[t] = "FAILED"
                        return status, attempts

                flaky = {"n": 0}
                def sometimes():
                    flaky["n"] += 1
                    if flaky["n"] < 3: raise TimeoutError()
                def broken(): raise ValueError("bad data")
                s = Scheduler()
                s.add("extract", lambda: None)
                s.add("transform", sometimes, deps=["extract"], retries=3)
                s.add("quality", broken, deps=["transform"])
                s.add("publish", lambda: None, deps=["quality"])
                s.add("archive", lambda: None, deps=["extract"])
                status, attempts = s.run()
                print(status); print(attempts)
                assert status == {"extract": "SUCCESS", "archive": "SUCCESS", "transform": "SUCCESS", "quality": "FAILED", "publish": "SKIPPED"}
                assert attempts["transform"] == 3
                c = Scheduler(); c.add("a", None, deps=["b"]); c.add("b", None, deps=["a"])
                try: c.order(); raise AssertionError("cycle not detected")
                except ValueError as e: print(e)
                print("tests passed")
            ''',
            concurrency='Run independent ready tasks in parallel with a worker pool; the scheduler updates in-degrees under a lock and pushes newly ready tasks to the pool.',
            extend='Backoff between retries, timeouts per task, priorities, persistence of run state so a crashed scheduler resumes (as Airflow does with its metadata database).',
            edges='Missing dependencies, cycles, a task that hangs (timeouts), partial reruns after a fix (run only failed and skipped tasks).',
            follow=(('How would you rerun only what failed?', 'Persist statuses per run; on rerun, treat SUCCESS tasks as done and recompute ready tasks from the rest.'),
                    ('How does this relate to Airflow?', 'Same model: DAGs, task states, retries, trigger rules (all_success is the rule used here).'))),
        lld('LLD-06', 'Expense sharing (Splitwise-style)', 'Intermediate',
            requirements=('Record expenses split equally, by exact amounts or by percentages.', 'Show each person\'s net balance.', 'Suggest the minimum set of payments to settle up.',
                          'Amounts are money: no floating-point drift.'),
            entities=(('Expense', 'Payer, amount, split strategy, participants'), ('SplitStrategy', 'Equal, Exact, Percent: returns each participant\'s share'),
                      ('Ledger', 'Net balance per person; settlement plan')),
            diagram_='''
                Ledger 1──* Expense ──> SplitStrategy <── EqualSplit, ExactSplit, PercentSplit
                Ledger.settle(): greedy match of largest creditor with largest debtor
            ''',
            patterns='Strategy for splits; integers in the smallest currency unit (paise) for exact money arithmetic.',
            code='''
                import heapq

                def equal(amount, people):
                    base, extra = divmod(amount, len(people))
                    return {p: base + (1 if i < extra else 0) for i, p in enumerate(sorted(people))}   # spread leftover paise
                def percent(amount, pcts):
                    assert sum(pcts.values()) == 100
                    shares = {p: amount * v // 100 for p, v in pcts.items()}
                    shares[max(pcts)] += amount - sum(shares.values())        # rounding remainder to one person
                    return shares

                class Ledger:
                    def __init__(self): self.net = {}
                    def add(self, payer, amount, shares):
                        assert sum(shares.values()) == amount, "shares must add up to the amount"
                        self.net[payer] = self.net.get(payer, 0) + amount
                        for p, s in shares.items(): self.net[p] = self.net.get(p, 0) - s
                    def settle(self):
                        cred = [(-v, p) for p, v in self.net.items() if v > 0]
                        debt = [(v, p) for p, v in self.net.items() if v < 0]
                        heapq.heapify(cred); heapq.heapify(debt); plan = []
                        while cred and debt:
                            c, cp = heapq.heappop(cred); d, dp = heapq.heappop(debt)
                            pay = min(-c, -d); plan.append((dp, cp, pay))
                            if -c - pay: heapq.heappush(cred, (c + pay, cp))
                            if -d - pay: heapq.heappush(debt, (d + pay, dp))
                        return plan

                L = Ledger()
                L.add("asha", 90000, equal(90000, ["asha", "ben", "chen"]))             # dinner Rs 900.00
                L.add("ben", 30001, equal(30001, ["asha", "ben", "chen"]))              # taxi Rs 300.01: one paisa left over
                L.add("chen", 50000, percent(50000, {"asha": 50, "ben": 30, "chen": 20}))
                print("net (paise):", dict(sorted(L.net.items())))
                assert sum(L.net.values()) == 0                                         # money is conserved
                plan = L.settle()
                print("settle up:", [(f, t, f"Rs {a/100:.2f}") for f, t, a in plan])
                assert len(plan) <= len(L.net) - 1
                print("tests passed")
            ''',
            concurrency='Expenses in a group are appended through one writer per group (or optimistic versioning on the group\'s ledger) so balances never double-count.',
            extend='Multiple currencies (convert at the expense\'s rate and store both), recurring expenses, settlement through payment providers.',
            edges='Rounding remainders (assigned deterministically), percentages not adding to 100, a person leaving a group with a non-zero balance, deleted expenses (store reversals, not edits).',
            follow=(('Is the greedy settlement minimal?', 'It needs at most n−1 payments, which is usually good enough; the true minimum number of payments is NP-hard in general (it relates to partitioning into zero-sum subsets).'),
                    ('Why integers instead of floats?', 'Floating point cannot represent most decimal amounts exactly; sums drift. Store paise (or use Decimal) and round explicitly.'))),
    )


def data_frameworks():
    return chapter('sd-lld-data-frameworks', 'LLD Case Studies: Metadata-Driven ETL and a Data Quality Rule Engine', 'Advanced',
        p('Two designs that data engineering interviews ask for and that real platforms need: configuration instead of copy-pasted '
          'pipelines, and declarative quality rules with quarantine.'),
        lld('LLD-07', 'Metadata-driven ETL framework', 'Advanced',
            requirements=('Onboard a new source by adding configuration, not code.', 'Support full and incremental (watermark) loads.', 'Apply column mappings and type casts.',
                          'Record every run in an audit table: rows read, written, watermark, status.'),
            entities=(('SourceConfig', 'Name, connector type, load type, watermark column, mappings, target'), ('Connector', 'Reads rows from a source (factory chooses by type)'),
                      ('Transformer', 'Applies mappings and casts'), ('Writer', 'Writes to the target idempotently'), ('Runner', 'Orchestrates one config; writes the audit record'),
                      ('AuditLog', 'Run history and last watermark per source')),
            diagram_='''
                Runner ──> SourceConfig
                Runner ──> ConnectorFactory ──> Connector <── TableConnector, ApiConnector
                Runner ──> Transformer ──> Writer (upsert by key)
                Runner ──> AuditLog (run_id, source, rows_in, rows_out, watermark, status)
            ''',
            patterns='Factory for connectors, Template Method for the run (read, transform, write, audit), Strategy for load types.',
            code='''
                import sqlite3, json
                db = sqlite3.connect(":memory:")
                db.executescript("""
                    CREATE TABLE src_orders (id INTEGER, amt TEXT, updated_at INTEGER);
                    INSERT INTO src_orders VALUES (1, '10.5', 100), (2, '7', 150), (3, 'n/a', 160);
                    CREATE TABLE tgt_orders (order_id INTEGER PRIMARY KEY, amount REAL, updated_at INTEGER);
                    CREATE TABLE audit (run_id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, rows_in INT, rows_out INT,
                                        rejected INT, watermark INT, status TEXT);
                """)
                CONFIG = json.loads("""{"name": "orders", "connector": "table", "table": "src_orders", "load": "incremental",
                  "watermark": "updated_at", "key": "order_id", "target": "tgt_orders",
                  "mappings": {"id": ["order_id", "int"], "amt": ["amount", "float"], "updated_at": ["updated_at", "int"]}}""")

                class TableConnector:
                    def read(self, cfg, since):
                        cur = db.execute(f"SELECT * FROM {cfg['table']} WHERE {cfg['watermark']} > ? ORDER BY {cfg['watermark']}", (since,))
                        cols = [d[0] for d in cur.description]
                        return [dict(zip(cols, r)) for r in cur]
                CONNECTORS = {"table": TableConnector}

                CASTS = {"int": int, "float": float}
                def transform(rows, mappings):
                    good, bad = [], []
                    for r in rows:
                        try: good.append({new: CASTS[t](r[old]) for old, (new, t) in mappings.items()})
                        except (ValueError, TypeError): bad.append(r)
                    return good, bad

                def last_watermark(name):
                    row = db.execute("SELECT MAX(watermark) FROM audit WHERE source = ? AND status = 'SUCCESS'", (name,)).fetchone()
                    return row[0] or 0

                def run(cfg):
                    since = last_watermark(cfg["name"]) if cfg["load"] == "incremental" else 0
                    rows = CONNECTORS[cfg["connector"]]().read(cfg, since)
                    good, bad = transform(rows, cfg["mappings"])
                    with db:                                                  # target write and audit commit together
                        cols = list(good[0]) if good else []
                        for g in good:
                            db.execute(f"INSERT OR REPLACE INTO {cfg['target']} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", list(g.values()))
                        wm = max([r[cfg["watermark"]] for r in rows], default=since)
                        db.execute("INSERT INTO audit (source, rows_in, rows_out, rejected, watermark, status) VALUES (?,?,?,?,?, 'SUCCESS')",
                                   (cfg["name"], len(rows), len(good), len(bad), wm))
                    return len(rows), len(good), len(bad)

                print("run 1 (in, out, rejected):", run(CONFIG))
                db.execute("INSERT INTO src_orders VALUES (2, '8', 200)")               # an update arrives
                print("run 2:", run(CONFIG))
                print("run 3 (nothing new):", run(CONFIG))
                print("target:", db.execute("SELECT * FROM tgt_orders ORDER BY order_id").fetchall())
                assert db.execute("SELECT amount FROM tgt_orders WHERE order_id = 2").fetchone()[0] == 8.0
                print("audit:", db.execute("SELECT source, rows_in, rows_out, rejected, watermark FROM audit").fetchall())
                print("tests passed")
            ''',
            concurrency='One run per source at a time (a lock row or the orchestrator\'s concurrency limit); different sources run in parallel. The watermark is committed with the data, so a crash re-reads from the last committed point.',
            extend='New connector types register in the factory; schema drift handling; data quality rules (next problem) between transform and write; the config moves to a database table with versioning and approvals.',
            edges='Late-arriving rows with old watermarks (use a lookback window and idempotent upserts), equal watermark values across batches (use > with a tie-breaker or >= with dedup), rejected rows (quarantine, not silently dropped).',
            follow=(('Why commit the watermark with the data?', 'If they commit separately, a crash between them either skips data (watermark ahead) or duplicates it; committing together makes reruns safe.'),
                    ('How would this run on Spark at scale?', 'The same config drives a generic PySpark job per source: read with the connector, select and cast columns from the mapping, MERGE into a Delta table, and write the audit row.'))),
        lld('LLD-08', 'Data quality rule engine with quarantine', 'Advanced',
            requirements=('Rules are declared as configuration: not null, unique, in range, allowed values, regex, referential.', 'Each rule has a severity: ERROR quarantines the row, WARN only reports.',
                          'Produce a summary per rule and the clean and quarantined row sets.', 'New rule types can be added without changing the engine.'),
            entities=(('Rule', 'Name, column, severity, check(row) or check(dataset)'), ('RuleRegistry', 'Maps rule type names to classes (plugin registration)'),
                      ('Engine', 'Evaluates rules, splits rows, builds the report'), ('Report', 'Per rule: failures, sample keys')),
            diagram_='''
                Engine ──> RuleRegistry ──> Rule <── NotNull, InRange, AllowedValues, Unique
                Engine.run(rows, config) -> (clean_rows, quarantined_rows, report)
            ''',
            patterns='Registry and Factory for rules, Strategy per rule, Composite could group rules per table.',
            code='''
                import re
                REGISTRY = {}
                def rule(name):
                    def reg(cls): REGISTRY[name] = cls; return cls
                    return reg

                @rule("not_null")
                class NotNull:
                    def __init__(self, column, **_): self.c = column
                    def bad_rows(self, rows): return {i for i, r in enumerate(rows) if r.get(self.c) is None}
                @rule("in_range")
                class InRange:
                    def __init__(self, column, min=None, max=None, **_): self.c, self.lo, self.hi = column, min, max
                    def bad_rows(self, rows):
                        return {i for i, r in enumerate(rows) if r.get(self.c) is not None and
                                ((self.lo is not None and r[self.c] < self.lo) or (self.hi is not None and r[self.c] > self.hi))}
                @rule("unique")
                class Unique:
                    def __init__(self, column, **_): self.c = column
                    def bad_rows(self, rows):
                        seen, bad = {}, set()
                        for i, r in enumerate(rows):
                            if r[self.c] in seen: bad |= {i, seen[r[self.c]]}
                            seen.setdefault(r[self.c], i)
                        return bad
                @rule("regex")
                class Regex:
                    def __init__(self, column, pattern, **_): self.c, self.p = column, re.compile(pattern)
                    def bad_rows(self, rows): return {i for i, r in enumerate(rows) if r.get(self.c) and not self.p.fullmatch(r[self.c])}

                def run(rows, config):
                    quarantine, report = set(), {}
                    for spec in config:
                        r = REGISTRY[spec["type"]](**spec)
                        bad = r.bad_rows(rows)
                        report[f"{spec['type']}({spec['column']})"] = (spec["severity"], len(bad))
                        if spec["severity"] == "ERROR": quarantine |= bad
                    clean = [r for i, r in enumerate(rows) if i not in quarantine]
                    return clean, [rows[i] for i in sorted(quarantine)], report

                rows = [{"txn_id": "T1", "amount": 120.0, "ccy": "INR"}, {"txn_id": "T2", "amount": -5.0, "ccy": "INR"},
                        {"txn_id": "T2", "amount": 30.0, "ccy": "inr"}, {"txn_id": "T4", "amount": None, "ccy": "USD"}]
                config = [{"type": "not_null", "column": "amount", "severity": "ERROR"},
                          {"type": "in_range", "column": "amount", "min": 0, "severity": "ERROR"},
                          {"type": "unique", "column": "txn_id", "severity": "ERROR"},
                          {"type": "regex", "column": "ccy", "pattern": "[A-Z]{3}", "severity": "WARN"}]
                clean, bad, report = run(rows, config)
                for k, v in report.items(): print(f"{k:22} {v[0]:5} failures={v[1]}")
                print("clean:", [r["txn_id"] for r in clean], "| quarantined:", [r["txn_id"] for r in bad])
                assert [r["txn_id"] for r in clean] == ["T1"] and len(bad) == 3
                print("tests passed")
            ''',
            concurrency='Row-level rules are independent and parallelise per partition; dataset rules (unique, referential) need a shuffle or a group-by in a distributed engine.',
            extend='New rule types register with the decorator; thresholds (fail the batch if more than 1% quarantined); rules stored in a governed table with owners; results written to a quality history table for trend alerts.',
            edges='Null handling per rule (in_range ignores nulls; not_null catches them), rules on missing columns (fail the run, it is a schema problem), huge quarantines (stop the pipeline instead of publishing a mostly empty table).',
            follow=(('Where should quarantined rows go?', 'A quarantine table with the rule names that failed, the run id and the raw row, so they can be fixed and replayed.'),
                    ('How do you express this in a lakehouse?', 'Delta Live Tables / Lakeflow expectations, Great Expectations or dbt tests implement the same idea; the design here shows what they do inside.'))),
    )


def chapters():
    return [parking_and_elevator(), utilities(), data_frameworks()]
