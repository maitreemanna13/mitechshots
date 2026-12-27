"""A tiny state-graph runtime that mirrors the ideas in LangGraph, using only the standard library.

Nodes are functions that take the state and return a partial update. Edges are fixed or conditional. Reducers say
how an update merges into a field (replace by default, or append). A checkpointer saves the state after every node,
so a run can pause for a person (interrupt) or resume after a crash without repeating finished nodes.
This is a teaching model, not LangGraph's implementation.
"""
import copy

START, END = '__start__', '__end__'


class Interrupt(Exception):
    """Raised by a node to pause the run and ask a person for a value."""

    def __init__(self, payload):
        super().__init__(payload)
        self.payload = payload


class RecursionLimit(Exception):
    pass


def append(old, new):
    return (old or []) + list(new)


class StateGraph:
    def __init__(self, reducers=None):
        self.nodes, self.edges, self.cond = {}, {}, {}
        self.reducers = reducers or {}

    def add_node(self, name, fn):
        self.nodes[name] = fn

    def add_edge(self, a, b):
        self.edges[a] = b

    def add_conditional_edges(self, a, router, mapping):
        self.cond[a] = (router, mapping)

    def compile(self, checkpointer=None, limit=25):
        return Graph(self, checkpointer, limit)


class MemorySaver:
    """Keeps every checkpoint per thread: the state, the next node, and a step number."""

    def __init__(self):
        self.store = {}

    def put(self, thread, cp):
        self.store.setdefault(thread, []).append(copy.deepcopy(cp))

    def latest(self, thread):
        return copy.deepcopy(self.store[thread][-1]) if self.store.get(thread) else None

    def history(self, thread):
        return self.store.get(thread, [])


class Graph:
    def __init__(self, g, saver, limit):
        self.g, self.saver, self.limit = g, saver, limit

    def _merge(self, state, update):
        for k, v in (update or {}).items():
            red = self.g.reducers.get(k)
            state[k] = red(state.get(k), v) if red else v
        return state

    def _next(self, node, state):
        if node in self.g.cond:
            router, mapping = self.g.cond[node]
            return mapping[router(state)]
        return self.g.edges[node]

    def invoke(self, state=None, thread='t1', resume=None, trace=None):
        """Run from START, or continue a thread from its last checkpoint. `resume` answers a pending interrupt."""
        cp = self.saver.latest(thread) if self.saver else None
        if cp and cp['next'] != END and state is None:
            state, node, step = cp['state'], cp['next'], cp['step']
        else:
            state, node, step = dict(state or {}), self._next(START, state or {}), 0
        while node != END:
            if step >= self.limit:
                raise RecursionLimit(f'stopped after {step} steps without reaching END')
            fn = self.g.nodes[node]
            try:
                update = fn(state, resume) if fn.__code__.co_argcount == 2 else fn(state)
            except Interrupt as it:
                if self.saver:
                    self.saver.put(thread, {'state': state, 'next': node, 'step': step, 'interrupt': it.payload})
                return {'status': 'interrupted', 'node': node, 'ask': it.payload, 'state': state}
            resume = None
            state = self._merge(state, update)
            if trace is not None:
                trace.append(node)
            node, step = self._next(node, state), step + 1
            if self.saver:
                self.saver.put(thread, {'state': state, 'next': node, 'step': step, 'interrupt': None})
        return {'status': 'done', 'state': state}
