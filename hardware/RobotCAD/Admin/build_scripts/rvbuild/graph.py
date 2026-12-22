"""Dependency graph over steps: order, staleness propagation, target selection, scheduling."""
from collections import deque


def _children(steps):
    kids = {s: [] for s in steps}
    for sid, st in steps.items():
        for d in st.deps:
            if d in kids:
                kids[d].append(sid)
    return kids


def topo_order(steps):
    indeg = {sid: sum(1 for d in st.deps if d in steps) for sid, st in steps.items()}
    kids = _children(steps)
    q = deque(sorted(s for s, n in indeg.items() if n == 0))
    out = []
    while q:
        s = q.popleft()
        out.append(s)
        for k in sorted(kids[s]):
            indeg[k] -= 1
            if indeg[k] == 0:
                q.append(k)
    if len(out) != len(steps):
        left = {s for s in steps if s not in out}
        path = _find_cycle(steps, left)
        raise ValueError("cycle: " + " -> ".join(path))
    return out


def _find_cycle(steps, left):
    start = sorted(left)[0]
    seen, path = {}, []
    node = start
    while node not in seen:
        seen[node] = len(path)
        path.append(node)
        node = next(d for d in steps[node].deps if d in left)
    return path[seen[node]:] + [node]


def downstream(steps, ids):
    kids = _children(steps)
    out, stack = set(ids), list(ids)
    while stack:
        for k in kids.get(stack.pop(), []):
            if k not in out:
                out.add(k)
                stack.append(k)
    return out


def upstream(steps, ids):
    out, stack = set(ids), list(ids)
    while stack:
        for d in steps[stack.pop()].deps:
            if d in steps and d not in out:
                out.add(d)
                stack.append(d)
    return out


def matches(step, token):
    """A token names a step by id (chunk ids 'x#i' match 'x'), by tag, or by part number such as RV-306."""
    base = step.id.split("#", 1)[0]
    return token in (step.id, base) or token in step.tags or base.split(":", 1)[-1] == token


def select(steps, only, skip, stale):
    if only:
        targets = {s for s, st in steps.items() if s in stale and any(matches(st, t) for t in only)}
        chosen = {s for s in upstream(steps, targets) if s in stale}
    else:
        chosen = set(stale) & set(steps)
    skipped = {s for s in chosen if any(matches(steps[s], t) for t in skip)}
    return chosen - downstream(steps, skipped)


class Scheduler:
    def __init__(self, steps, todo):
        self.steps, self.todo = steps, set(todo)
        self.handed, self.ok, self.failed = set(), set(), set()
        self.skipped = {}

    def ready(self):
        out = []
        for s in topo_order({k: v for k, v in self.steps.items() if k in self.todo}):
            if s in self.handed or s in self.skipped:
                continue
            if all(d in self.ok for d in self.steps[s].deps if d in self.todo):
                out.append(s)
                self.handed.add(s)
        return out

    def finish(self, sid, ok, reason=""):
        (self.ok if ok else self.failed).add(sid)
        if not ok:
            for d in downstream(self.steps, {sid}) - {sid}:
                if d in self.todo and d not in self.handed and d not in self.skipped:
                    self.skipped[d] = f"skipped: {sid} failed"

    def done(self):
        return all(s in self.ok or s in self.failed or s in self.skipped for s in self.todo)
