import os

import pytest
import win32con
import win32file

from fakes import fake_factory, marks
from rvbuild.steps import Step
from rvbuild.swpool import SwPool

TESTS = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture
def env(tmp_path, monkeypatch):
    root = tmp_path / "root"
    root.mkdir()
    marks = tmp_path / "marks"
    marks.mkdir()
    monkeypatch.setenv("RVTEST_ROOT", str(root))
    monkeypatch.setenv("RVTEST_DIR", str(marks))
    monkeypatch.setenv("RVBUILD_PROJECT_DIRS", TESTS)
    return root, marks, tmp_path / "logs"


def part(key, output):
    return Step(f"part:{key}", "sw", ("table", "fake_build", "PARTS", key), outputs=[output])




def test_table_job_records_globals_and_success(env):
    root, marksdir, logs = env
    pool = SwPool(1, str(logs), session_factory=fake_factory, root=str(root))
    try:
        assert pool.start() == 1
        r = pool.submit(part("1", "out1.txt")).result(timeout=60)
    finally:
        pool.close()
    assert r.ok, r.error
    assert r.globals_read == {"A": 5.0}
    assert (root / "out1.txt").read_text() == "A=5.0"
    assert "built part 1" in (logs / "part_1.log").read_text()


def test_dependency_trace_error_does_not_fail_job(env, monkeypatch):
    root, marksdir, logs = env
    monkeypatch.setenv("RVTEST_DEPS_RAISE", "1")
    (root / "part.SLDPRT").write_text("x")
    step = Step("part:dep", "sw", ("table", "fake_build", "PARTS", "1"), outputs=["out1.txt", "part.SLDPRT"])
    pool = SwPool(1, str(logs), session_factory=fake_factory, root=str(root))
    try:
        pool.start()
        r = pool.submit(step).result(timeout=60)
        r2 = pool.submit(part("1", "out1.txt")).result(timeout=60)
    finally:
        pool.close()
    assert r.ok and r.inputs == []
    assert r2.ok                                            # the worker survived
    assert "dependency trace failed" in (logs / "part_dep.log").read_text()


def test_locked_output_fails_step(env):
    root, marksdir, logs = env
    target = root / "locked.txt"
    target.write_text("original")
    h = win32file.CreateFile(str(target), win32con.GENERIC_READ, 0, None, win32con.OPEN_EXISTING, 0, None)
    pool = SwPool(1, str(logs), session_factory=fake_factory, root=str(root))
    try:
        pool.start()
        r = pool.submit(part("locked", "locked.txt")).result(timeout=60)
    finally:
        h.Close()
        pool.close()
    assert r.ok is False
    assert r.error == "close locked.txt in SolidWorks"
    assert target.read_text() == "original"


def test_poisoned_session_relaunch_and_retry(env):
    root, marksdir, logs = env
    pool = SwPool(1, str(logs), session_factory=fake_factory, root=str(root))
    try:
        pool.start()
        r1 = pool.submit(part("poison_once", "out2.txt")).result(timeout=60)
        r2 = pool.submit(part("poison_always", "never.txt")).result(timeout=60)
        r3 = pool.submit(part("1", "out1.txt")).result(timeout=60)
    finally:
        pool.close()
    assert r1.ok, r1.error
    assert r2.ok is False and "server threw an exception" in r2.error.lower()
    assert r3.ok
    assert len(marks(str(marksdir), "launches.txt")) == 4        # start + relaunch for r1 + two relaunches for r2


def test_start_with_fewer_sessions(env, monkeypatch):
    root, marksdir, logs = env
    monkeypatch.setenv("RVTEST_DEAD_WORKERS", "2,3")
    pool = SwPool(4, str(logs), session_factory=fake_factory, root=str(root))
    try:
        assert pool.start() == 2
    finally:
        pool.close()


def test_start_all_refused_raises(env, monkeypatch):
    root, marksdir, logs = env
    monkeypatch.setenv("RVTEST_DEAD_WORKERS", "0,1")
    pool = SwPool(2, str(logs), session_factory=fake_factory, root=str(root))
    with pytest.raises(RuntimeError, match="no SolidWorks session"):
        pool.start()
    pool.close()


def test_close_shuts_every_session(env):
    root, marksdir, logs = env
    pool = SwPool(3, str(logs), session_factory=fake_factory, root=str(root))
    pool.start()
    pool.close()
    pool.close()                                            # idempotent
    assert sorted(marks(str(marksdir), "exited.txt")) == ["0", "1", "2"]
