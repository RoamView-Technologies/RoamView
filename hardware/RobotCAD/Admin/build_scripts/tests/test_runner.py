import concurrent.futures as cf
import json
import os

import pytest

from rvbuild.runner import Options, run
from rvbuild.steps import Step
from rvbuild.swpool import JobResult


class Env:
    def __init__(self, tmp_path):
        self.root = tmp_path / "root"
        (self.root / "out").mkdir(parents=True)
        self.globals = tmp_path / "RV_globals.txt"
        self.set_globals(A=1, B=2)
        self.script = tmp_path / "calc.py"
        self.script.write_text('G["B"]\n')
        self.created = []

    def set_globals(self, **kw):
        self.globals.write_text("".join(f'"{k}"= {v}\n' for k, v in kw.items()))

    def steps(self, root):
        return {
            "part:a": Step("part:a", "sw", ("table", "m", "PARTS", "a"), ["out/a.txt"], [], {"robot"}),
            "fea:x": Step("fea:x", "py", ("script", str(self.script), ()), ["out/x.txt"], ["part:a"], {"fea"}),
            "media:v": Step("media:v", "py", ("script", str(self.script), ("v",)), ["out/v.txt"], ["part:a"],
                            {"media"}),
        }

    def opts(self, **kw):
        base = dict(root=str(self.root), state_path=str(self.root / "Admin" / "build_state.json"),
                    log_root=str(self.root / "Admin" / "logs"), globals_path=str(self.globals), sw_jobs=1, jobs=2)
        base.update(kw)
        return Options(**base)


class FakePool:
    """Writes each step's outputs and returns a finished JobResult."""
    instances = []
    fail = set()
    interrupt_after = None

    def __init__(self, n, log_dir, **kw):
        self.n, self.closed, self.ran = n, False, []
        FakePool.instances.append(self)

    def start(self):
        return self.n

    def submit(self, step):
        if FakePool.interrupt_after is not None and sum(len(p.ran) for p in FakePool.instances) >= FakePool.interrupt_after:
            raise KeyboardInterrupt
        self.ran.append(step.id)
        root = os.environ["RVTEST_ROOT"]
        f = cf.Future()
        if step.id in FakePool.fail:
            f.set_result(JobResult(step.id, False, 0.1, error="boom"))
            return f
        for pat in step.outputs:
            with open(os.path.join(root, pat), "w") as fh:
                fh.write(f"{step.id} {len(self.ran)}")
        f.set_result(JobResult(step.id, True, 0.1, {"A": 1.0} if step.kind == "sw" else {}))
        return f

    def close(self):
        self.closed = True


@pytest.fixture
def env(tmp_path, monkeypatch):
    e = Env(tmp_path)
    monkeypatch.setenv("RVTEST_ROOT", str(e.root))
    FakePool.instances, FakePool.fail, FakePool.interrupt_after = [], set(), None
    return e


def go(env, capsys, **kw):
    code = run(env.opts(**kw), sw_pool_factory=FakePool, py_pool_factory=FakePool, steps_factory=env.steps)
    return code, capsys.readouterr().out


def ran(kind=None):
    return [s for p in FakePool.instances for s in p.ran]


def test_first_run_builds_everything(env, capsys):
    code, out = go(env, capsys)
    assert code == 0
    assert sorted(ran()) == ["fea:x", "media:v", "part:a"]
    assert "3 ok" in out


def test_fresh_steps_not_run(env, capsys):
    go(env, capsys)
    FakePool.instances = []
    code, out = go(env, capsys)
    assert code == 0 and ran() == []
    assert "0 steps to run" in out


def test_dry_run_lists_reasons_and_starts_nothing(env, capsys):
    go(env, capsys)
    FakePool.instances = []
    env.set_globals(A=3, B=2)
    code, out = go(env, capsys, dry_run=True)
    assert code == 0 and FakePool.instances == []
    assert "part:a  global changed: A 1.0 -> 3.0" in out
    assert "fea:x  upstream: part:a" in out


def test_py_step_tracks_globals_named_in_its_source(env, capsys):
    go(env, capsys)
    FakePool.instances = []
    env.set_globals(A=1, B=5)
    code, out = go(env, capsys, dry_run=True)
    assert "fea:x  global changed: B 2.0 -> 5.0" in out
    assert "part:a" not in out


def test_no_solidworks_when_only_py_steps(env, capsys):
    go(env, capsys)
    FakePool.instances = []
    env.set_globals(A=1, B=5)
    go(env, capsys, only=["fea"])
    assert [p.ran for p in FakePool.instances] == [["fea:x"]]          # one pool (Python), SolidWorks never made


def test_hand_edit_guard_exit_2(env, capsys):
    go(env, capsys)
    (env.root / "out" / "a.txt").write_text("edited by hand")
    env.set_globals(A=2, B=2)
    FakePool.instances = []
    code, out = go(env, capsys)
    assert code == 2 and ran() == []
    assert "out/a.txt" in out and "--force" in out


def test_force_overrides_guard(env, capsys):
    go(env, capsys)
    (env.root / "out" / "a.txt").write_text("edited by hand")
    env.set_globals(A=2, B=2)
    code, out = go(env, capsys, force=True)
    assert code == 0


def test_bad_globals_stops_before_sessions(env, capsys):
    env.globals.write_text('"A"= "MISSING" + 1\n')
    code, out = go(env, capsys)
    assert code == 3 and FakePool.instances == []
    assert "RV_globals.txt" in out


def test_failure_exit_1_and_dependents_skipped(env, capsys):
    FakePool.fail = {"part:a"}
    code, out = go(env, capsys)
    assert code == 1
    assert "FAIL part:a" in out and "SKIP fea:x" in out
    assert ran() == ["part:a"]


def test_skip_media(env, capsys):
    go(env, capsys, skip=["media"])
    assert "media:v" not in ran()


def test_state_saved_after_each_step(env, capsys):
    go(env, capsys)
    data = json.load(open(env.root / "Admin" / "build_state.json"))
    assert set(data["steps"]) == {"part:a", "fea:x", "media:v"}
    assert data["steps"]["part:a"]["globals"] == {"A": 1.0}


def test_interrupt_kills_sessions_and_keeps_finished_state(env, capsys):
    FakePool.interrupt_after = 1
    code, out = go(env, capsys)
    assert code == 130
    assert all(p.closed for p in FakePool.instances)
    data = json.load(open(env.root / "Admin" / "build_state.json"))
    assert set(data["steps"]) == {"part:a"}
