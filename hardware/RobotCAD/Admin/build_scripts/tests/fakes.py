"""Stand-ins for SolidWorks sessions used by the worker-pool tests. They run inside worker processes, so they
report through files in RVTEST_DIR instead of in-memory state."""
import os
import uuid


def _mark(name, text=""):
    """One file per event: concurrent appends to one file from several processes lose writes on Windows."""
    d = os.environ.get("RVTEST_DIR")
    if d:
        open(os.path.join(d, f"{name}~{text}~{uuid.uuid4().hex}"), "w").close()


def marks(d, name):
    return [f.split("~")[1] for f in os.listdir(d) if f.startswith(name + "~")]


class FakeProc:
    pid = 4242

    def wait(self, timeout=None):
        return 0

    def kill(self):
        _mark("killed.txt", os.environ.get("RV_WORKER_INDEX", "?"))

    def poll(self):
        return None


class FakeSw:
    Visible = True
    CommandInProgress = False
    ActiveDoc = None

    def __init__(self, idx):
        self.idx = idx

    def CloseAllDocuments(self, include_unsaved):
        return True

    def ExitApp(self):
        _mark("exited.txt", self.idx)

    def GetDocumentDependencies2(self, *a):
        if os.environ.get("RVTEST_DEPS_RAISE"):
            raise RuntimeError("COM: GetDocumentDependencies2 failed")
        return None

    def GetProcessID(self):
        return 4242


def fake_factory():
    idx = os.environ.get("RV_WORKER_INDEX", "0")
    _mark("launches.txt", idx)
    if idx in os.environ.get("RVTEST_DEAD_WORKERS", "").split(","):
        raise RuntimeError("licence refused")
    return FakeProc(), FakeSw(idx)
