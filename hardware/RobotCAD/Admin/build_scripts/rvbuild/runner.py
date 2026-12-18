"""rebuild.py's engine: find what is stale, run it in parallel, record what was built."""
import ast
import concurrent.futures as cf
import glob
import os
import re
import time
from dataclasses import dataclass, field

import rv_sw
from rvbuild.graph import Scheduler, select, topo_order
from rvbuild.state import BuildState, file_hash, fingerprint, hand_edited, is_stale, resolve_outputs

BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Options:
    dry_run: bool = False
    only: list = None
    skip: list = field(default_factory=list)
    all: bool = False
    force: bool = False
    sw_jobs: int = 4
    jobs: int = 16
    root: str = rv_sw.ROOT
    state_path: str = os.path.join(rv_sw.ROOT, "Admin", "build_state.json")
    log_root: str = os.path.join(rv_sw.ROOT, "Admin", "logs")
    globals_path: str = rv_sw.GLOBALS


# ------------------------------------------------------------------ what a step's fingerprint covers

_IMPORTS = {}


def _project_imports(path):
    """The script plus every build_scripts module it imports, transitively."""
    out, todo = set(), [path]
    while todo:
        p = todo.pop()
        if p in out or not os.path.exists(p):
            continue
        out.add(p)
        if p not in _IMPORTS:
            names = set()
            try:
                tree = ast.parse(open(p, encoding="utf-8").read())
            except (SyntaxError, UnicodeDecodeError):
                tree = None
            for node in ast.walk(tree) if tree else []:
                if isinstance(node, ast.Import):
                    names |= {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    names.add(node.module.split(".")[0])
            _IMPORTS[p] = [os.path.join(BUILD, n + ".py") for n in names if os.path.exists(os.path.join(BUILD, n + ".py"))]
        todo += _IMPORTS[p]
    return sorted(out)


def _script_path(step):
    if step.action[0] == "table":
        return os.path.join(BUILD, step.action[1] + ".py")
    s = step.action[1]
    return s if os.path.isabs(s) else os.path.join(BUILD, s)


def _static_globals(step, G):
    """Python-only steps are not traced: track every global whose quoted name appears in their source."""
    names = set()
    for p in _project_imports(_script_path(step)):
        if os.path.basename(p) in ("rv_sw.py",):
            continue
        names |= set(re.findall(r'["\']([A-Z][A-Z0-9_]*)["\']', open(p, encoding="utf-8", errors="ignore").read()))
    return {n: G[n] for n in sorted(names) if n in G}


class _Context:
    def __init__(self, opts, steps, state, G):
        self.opts, self.steps, self.state, self.G = opts, steps, state, G
        self.cache = {}

    def globals_for(self, step, read=None):
        if step.kind == "py":
            return _static_globals(step, self.G)
        if read is not None:
            return read
        e = self.state.entry(step.id)
        return {k: self.G[k] for k in (e or {}).get("globals", {}) if k in self.G}

    def input_hashes(self, step):
        out = {}
        for d in step.deps:
            if d in self.steps:
                for rel in resolve_outputs(self.steps[d], self.opts.root):
                    out[rel] = file_hash(os.path.join(self.opts.root, rel), self.cache)
        return out

    def fp(self, step, read=None):
        return fingerprint(step, _project_imports(_script_path(step)), self.globals_for(step, read),
                           self.input_hashes(step), self.cache)


# ------------------------------------------------------------------ the run

def _say(msg):
    print(msg, flush=True)


def run(opts, sw_pool_factory=None, py_pool_factory=None, steps_factory=None):
    if sw_pool_factory is None:
        from rvbuild.swpool import SwPool as sw_pool_factory
    if py_pool_factory is None:
        from rvbuild.pypool import PyPool as py_pool_factory
    if steps_factory is None:
        from rvbuild.table import build_steps as steps_factory
    try:
        G = rv_sw.read_globals(opts.globals_path)
    except Exception as e:  # noqa: BLE001
        _say(f"RV_globals.txt cannot be evaluated: {e}")
        return 3
    state = BuildState.load(opts.state_path)
    if state.warning:
        _say(f"warning: {state.warning}")
    steps = steps_factory(opts.root)
    from rvbuild.table import apply_traced
    apply_traced(steps, state, opts.root)
    ctx = _Context(opts, steps, state, G)

    reasons = {}
    for sid in topo_order(steps):
        st = steps[sid]
        if opts.all:
            reasons[sid] = "--all"
            continue
        e = state.entry(sid)
        g_now = ctx.globals_for(st) if st.kind == "py" else {k: G[k] for k in (e or {}).get("globals", {}) if k in G}
        stale, why = is_stale(st, state, dict(G), fingerprint(st, _project_imports(_script_path(st)), g_now,
                                                               ctx.input_hashes(st), ctx.cache), opts.root, ctx.cache)
        if st.kind == "py" and e is not None and not stale:
            for k, v in g_now.items():                          # globals named in the source but read nowhere else
                if e["globals"].get(k) != v:
                    stale, why = True, (f"global changed: {k} {e['globals'][k]} -> {v}" if k in e["globals"]
                                        else f"global added: {k}")
                    break
        if stale:
            reasons[sid] = why
    for sid in topo_order(steps):                               # propagate: anything downstream of a stale step
        if sid not in reasons:
            up = next((d for d in steps[sid].deps if d in reasons), None)
            if up:
                reasons[sid] = f"upstream: {up}"
    todo = select(steps, opts.only, opts.skip, set(reasons))
    order = [s for s in topo_order(steps) if s in todo]
    if not order:
        _say("0 steps to run: everything is up to date")
        return 0

    edited = []
    for sid in order:
        if steps[sid].kind == "sw":
            edited += hand_edited(steps[sid], state, opts.root, ctx.cache)
    if edited and not opts.force:
        _say("These files changed since rebuild.py last wrote them (edited by hand in SolidWorks?):")
        for p in edited:
            _say(f"  {p}")
        _say("Move the change into the build script or RV_globals.txt, or run again with --force to overwrite.")
        return 2

    if opts.dry_run:
        _say(f"{len(order)} steps to run:")
        for sid in order:
            _say(f"{sid}  {reasons[sid]}")
        return 0
    return _execute(opts, steps, state, ctx, order, sw_pool_factory, py_pool_factory)


def _execute(opts, steps, state, ctx, order, sw_pool_factory, py_pool_factory):
    log_dir = os.path.join(opts.log_root, time.strftime("%Y%m%d-%H%M%S"))
    sched = Scheduler(steps, set(order))
    pools, futures, results = {}, {}, {}
    t0 = time.time()
    _say(f"{len(order)} steps to run; logs in {log_dir}")

    def pool(kind):
        if kind not in pools:
            if kind == "sw":
                p = sw_pool_factory(opts.sw_jobs, log_dir, root=opts.root)
                n = p.start()
                _say(f"started {n} SolidWorks session(s)")
            else:
                p = py_pool_factory(opts.jobs, log_dir, root=opts.root)
            pools[kind] = p
        return pools[kind]

    shown_skips = set()
    try:
        while True:
            for sid in sched.ready():
                _say(f"RUN  {sid}")
                try:
                    futures[pool(steps[sid].kind).submit(steps[sid])] = sid
                except RuntimeError as e:                    # no SolidWorks session could start
                    from rvbuild.swpool import JobResult
                    f = cf.Future()
                    f.set_result(JobResult(sid, False, error=str(e)))
                    futures[f] = sid
            for sid, why in sched.skipped.items():
                if sid not in shown_skips:
                    shown_skips.add(sid)
                    _say(f"SKIP {sid}  {why}")
            if not futures:
                if not sched.done():                             # nothing running and nothing ready: never spin
                    _say("stopped: steps left that can never become ready: "
                         + ", ".join(sorted(s for s in order if s not in results and s not in sched.skipped)))
                break
            done, _ = cf.wait(list(futures), return_when=cf.FIRST_COMPLETED)
            for f in done:
                sid = futures.pop(f)
                r = f.result()
                results[sid] = r
                if r.ok:
                    _record(opts, steps[sid], state, ctx, r)
                    _say(f"OK   {sid}  {r.seconds:.1f}s")
                else:
                    _say(f"FAIL {sid}  {r.error}")
                sched.finish(sid, r.ok, r.error or "")
    except KeyboardInterrupt:
        _say("interrupted: closing SolidWorks sessions and worker processes")
        for p in pools.values():
            p.close()
        state.save()
        return 130
    finally:
        for p in pools.values():
            p.close()
    return _summary(results, sched, t0, log_dir)


def _record(opts, step, state, ctx, r):
    ctx.cache.clear()                                          # outputs just changed on disk
    outputs = {rel: file_hash(os.path.join(opts.root, rel), ctx.cache) for rel in resolve_outputs(step, opts.root)}
    inputs = {rel: file_hash(os.path.join(opts.root, rel), ctx.cache) for rel in r.inputs
              if os.path.exists(os.path.join(opts.root, rel))}
    read = r.globals_read if step.kind == "sw" else None
    state.record(step.id, ctx.fp(step, read), ctx.globals_for(step, read), inputs, outputs)
    for pat in step.touches:                                   # e.g. set_masses re-saves the part files
        for p in glob.glob(os.path.join(opts.root, pat), recursive=True):
            rel = os.path.relpath(p, opts.root).replace("\\", "/")
            for e in state.steps.values():
                if rel in e["outputs"]:
                    e["outputs"][rel] = file_hash(p, ctx.cache)
    state.save()


def _summary(results, sched, t0, log_dir):
    ok = sum(1 for r in results.values() if r.ok)
    failed = [s for s, r in results.items() if not r.ok]
    _say("")
    _say(f"{ok} ok, {len(failed)} failed, {len(sched.skipped)} skipped in {time.time() - t0:.0f}s")
    slow = sorted(results.values(), key=lambda r: -r.seconds)[:5]
    if slow:
        _say("slowest: " + ", ".join(f"{r.step_id} {r.seconds:.0f}s" for r in slow))
    for s in failed:
        _say(f"failed: {s}  {results[s].error}")
    _say(f"logs: {log_dir}")
    return 1 if failed else 0
