"""Python-only steps (FEA, sight lines, videos) as subprocesses, several at once."""
import concurrent.futures as cf
import os
import subprocess
import sys
import threading
import time

from rvbuild.swpool import JobResult, log_path

BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class PyPool:
    def __init__(self, n, log_dir, root=None, **_):
        self.log_dir, self.root = log_dir, root
        self.ex = cf.ThreadPoolExecutor(max_workers=n)
        self.procs, self.lock, self.closed = set(), threading.Lock(), False

    def start(self):
        return self.ex._max_workers

    def _run(self, step):
        _, script, args = step.action
        path = script if os.path.isabs(script) else os.path.join(BUILD, script)
        env = dict(os.environ, OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2",
                   PYTHONIOENCODING="utf-8")
        os.makedirs(self.log_dir, exist_ok=True)
        t0 = time.time()
        with open(log_path(self.log_dir, step.id), "w", encoding="utf-8") as log:
            with self.lock:
                if self.closed:
                    return JobResult(step.id, False, 0, error="interrupted")
                p = subprocess.Popen([sys.executable, path, *args], cwd=BUILD, env=env, stdout=log,
                                     stderr=subprocess.STDOUT)
                self.procs.add(p)
            code = p.wait()
            with self.lock:
                self.procs.discard(p)
        if code != 0:
            return JobResult(step.id, False, time.time() - t0, error=f"exit code {code} (see log)")
        return JobResult(step.id, True, time.time() - t0)

    def submit(self, step):
        return self.ex.submit(self._run, step)

    def close(self):
        with self.lock:
            self.closed = True
            for p in list(self.procs):
                p.kill()
        self.ex.shutdown(wait=True, cancel_futures=True)
