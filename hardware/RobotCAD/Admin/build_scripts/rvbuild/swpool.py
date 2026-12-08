"""A pool of worker processes, each owning one private hidden SolidWorks session for the whole run."""
import concurrent.futures as cf
import glob
import importlib
import multiprocessing as mp
import os
import queue
import runpy
import sys
import threading
import time
import traceback
from dataclasses import dataclass, field

BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class JobResult:
    step_id: str
    ok: bool
    seconds: float = 0.0
    globals_read: dict = field(default_factory=dict)
    inputs: list = field(default_factory=list)       # ROOT-relative documents the outputs reference
    error: str = None


def log_path(log_dir, step_id):
    return os.path.join(log_dir, step_id.replace(":", "_").replace("#", "_") + ".log")


def _rel(p, root):
    return os.path.relpath(p, root).replace("\\", "/")


# ---------------------------------------------------------------- worker side (runs in the child process)

class _Session:
    def __init__(self, factory):
        self.factory, self.proc, self.sw = factory, None, None

    def launch(self):
        import rv_sw
        from rvbuild.sw_session import set_fast
        self.proc, self.sw = self.factory()
        set_fast(self.sw, True)
        rv_sw._SESSION = self.sw

    def relaunch(self):
        self.stop()
        self.launch()

    def stop(self):
        from rvbuild.sw_session import shutdown
        if self.sw is not None:
            shutdown(self.proc, self.sw)
        self.proc = self.sw = None


def _project_modules():
    from rvbuild.trace import _ours
    return [m for m in list(sys.modules.values()) if m is not None and _ours(m)]


def _run_action(sw, step, root):
    """Run one step; returns the globals it read."""
    import rv_sw
    from rvbuild.trace import instrument
    kind = step.action[0]
    if kind == "table":
        _, mod, table, key = step.action
        module = importlib.import_module(mod)
        rec = instrument(_project_modules() + [rv_sw])
        rec.reset()
        getattr(module, table)[key](sw)
        return dict(rec.read)
    if kind == "script":
        _, script, args = step.action
        rec = instrument(_project_modules() + [rv_sw])
        rec.reset()
        path = script if os.path.isabs(script) else os.path.join(BUILD, script)
        old_argv = sys.argv
        sys.argv = [path, *args]
        try:
            runpy.run_path(path, run_name="__main__")
        except SystemExit as e:
            if e.code not in (None, 0):
                raise RuntimeError(f"{os.path.basename(path)} exited with code {e.code}") from None
        finally:
            sys.argv = old_argv
        return dict(rec.read)
    raise ValueError(f"unknown action {step.action!r}")


def _outputs(step, root):
    out = []
    for pat in step.outputs:
        out += glob.glob(os.path.join(root, pat), recursive=True)
    return sorted(set(out))


def _do_job(sess, step, root, log_dir):
    from rvbuild.sw_session import is_locked, is_poisoned
    from rvbuild.trace import doc_dependencies
    t0 = time.time()
    for p in _outputs(step, root):
        if is_locked(p):
            return JobResult(step.id, False, time.time() - t0, error=f"close {_rel(p, root)} in SolidWorks")
    os.makedirs(log_dir, exist_ok=True)
    log = open(log_path(log_dir, step.id), "w", encoding="utf-8")
    old = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = log
    try:
        for attempt in (1, 2):
            try:
                sess.sw.CloseAllDocuments(True)
                read = _run_action(sess.sw, step, root)
                break
            except Exception as e:  # noqa: BLE001 - reported as the step's failure
                traceback.print_exc()
                if is_poisoned(e):
                    print(f"[rebuild] SolidWorks session poisoned (attempt {attempt}); relaunching", flush=True)
                    sess.relaunch()
                    if attempt == 1:
                        continue
                return JobResult(step.id, False, time.time() - t0, error=f"{type(e).__name__}: {e}")
        missing = [pat for pat in step.outputs if not glob.glob(os.path.join(root, pat), recursive=True)]
        if missing:
            return JobResult(step.id, False, time.time() - t0, read, error=f"no output written: {missing[0]}")
        inputs = set()
        for p in _outputs(step, root):
            if p.upper().endswith((".SLDPRT", ".SLDASM")):
                try:
                    deps = doc_dependencies(sess.sw, p)
                except Exception as e:  # noqa: BLE001 - the build succeeded; only the trace is lost
                    print(f"[rebuild] dependency trace failed for {_rel(p, root)}: {e}", flush=True)
                    deps = []
                for d in deps:
                    if os.path.normcase(d).startswith(os.path.normcase(root)) and os.path.normcase(d) != os.path.normcase(p):
                        inputs.add(_rel(d, root))
        return JobResult(step.id, True, time.time() - t0, read, sorted(inputs))
    finally:
        sys.stdout, sys.stderr = old
        log.close()


def _worker_main(idx, factory, root, log_dir, jobs, results):
    os.environ["RV_WORKER_INDEX"] = str(idx)
    import pythoncom
    pythoncom.CoInitialize()
    sess = _Session(factory)
    try:
        sess.launch()
    except Exception as e:  # noqa: BLE001
        results.put(("dead", idx, f"{type(e).__name__}: {e}"))
        return
    results.put(("ready", idx, None))
    try:
        while True:
            step = jobs.get()
            if step is None:
                break
            try:
                res = _do_job(sess, step, root, log_dir)
            except Exception as e:  # noqa: BLE001 - e.g. a relaunch that failed: report, then stop this worker
                results.put(("result", idx, JobResult(step.id, False, error=f"{type(e).__name__}: {e}")))
                results.put(("dead", idx, str(e)))
                return
            results.put(("result", idx, res))
    finally:
        sess.stop()
        results.put(("stopped", idx, None))


# ---------------------------------------------------------------- parent side

class SwPool:
    def __init__(self, n, log_dir, session_factory=None, root=None):
        if session_factory is None:
            from rvbuild.sw_session import launch_private
            session_factory = launch_private
        if root is None:
            import rv_sw
            root = rv_sw.ROOT
        self.n, self.log_dir, self.factory, self.root = n, log_dir, session_factory, root
        ctx = mp.get_context("spawn")
        self.jobs, self.results = ctx.Queue(), ctx.Queue()
        self.procs = [ctx.Process(target=_worker_main, args=(i, session_factory, root, log_dir, self.jobs, self.results),
                                  daemon=True) for i in range(n)]
        self.futures, self.alive, self.closed = {}, set(), False
        self._lock = threading.Lock()
        self._reader = None

    def start(self):
        for p in self.procs:
            p.start()
        reported = 0
        while reported < self.n:
            kind, idx, info = self.results.get(timeout=600)
            if kind == "ready":
                self.alive.add(idx)
                reported += 1
            elif kind == "dead":
                print(f"[rebuild] SolidWorks worker {idx} did not start: {info}", flush=True)
                reported += 1
        if not self.alive:
            raise RuntimeError("no SolidWorks session could be started")
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()
        return len(self.alive)

    def _read(self):
        while True:
            try:
                kind, idx, info = self.results.get(timeout=0.5)
            except queue.Empty:
                if self.closed:
                    return
                continue
            with self._lock:
                if kind == "result":
                    fut = self.futures.pop(info.step_id, None)
                    if fut is not None:
                        fut.set_result(info)
                elif kind in ("dead", "stopped"):
                    self.alive.discard(idx)
                    if not self.alive and not self.closed:
                        for sid, fut in list(self.futures.items()):
                            fut.set_result(JobResult(sid, False, error="every SolidWorks session died"))
                        self.futures.clear()
                    if kind == "stopped" and self.closed and not self.alive:
                        return

    def submit(self, step):
        fut = cf.Future()
        with self._lock:
            if not self.alive:
                fut.set_result(JobResult(step.id, False, error="every SolidWorks session died"))
                return fut
            self.futures[step.id] = fut
        self.jobs.put(step)
        return fut

    def close(self):
        if self.closed:
            return
        self.closed = True
        for _ in self.procs:
            self.jobs.put(None)
        for p in self.procs:
            if p.pid is not None:
                p.join(60)
                if p.is_alive():
                    p.kill()
        if self._reader is not None:
            self._reader.join(5)
