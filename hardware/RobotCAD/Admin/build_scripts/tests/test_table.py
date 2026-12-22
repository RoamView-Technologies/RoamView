import importlib

import pytest

import rv_sw
from rvbuild.graph import select, topo_order
from rvbuild.table import PART_MODULES, build_steps


@pytest.fixture(scope="module")
def steps():
    return build_steps(rv_sw.ROOT)


def test_every_parts_key_has_a_step(steps):
    for mod in PART_MODULES:
        for key in importlib.import_module(mod).PARTS:
            assert f"part:RV-{key}" in steps, (mod, key)
    for key in importlib.import_module("build_100_assemblies").BUILD:
        assert f"asm:RV-{key}" in steps


def test_graph_is_acyclic(steps):
    order = topo_order(steps)
    assert order.index("layout") < order.index("part:RV-306") < order.index("masses") < order.index("asm:RV-100")


def test_dock_tag_covers_dock_chain(steps):
    from rvbuild.graph import downstream
    stale = downstream(steps, {"part:RV-601"})            # one dock part changed
    got = select(steps, only=["dock"], skip=[], stale=stale)
    for sid in ("part:RV-601", "asm:RV-600", "asm:RV-190", "check:dock_tolerance", "media:dock_video"):
        assert sid in got
    assert not any(s.startswith("part:RV-3") for s in got)


def test_no_step_runs_export_urdf_with_export_flag(steps):
    for s in steps.values():
        if s.action[0] == "script" and s.action[1] == "export_urdf.py":
            assert "--export" not in s.action[2]


def test_masses_touches_part_files(steps):
    assert "3DPrinted/RV-*.SLDPRT" in steps["masses"].touches


def test_traced_inputs_replace_asm_chain(tmp_path):
    from rvbuild.state import BuildState
    from rvbuild.table import apply_traced
    s = build_steps(rv_sw.ROOT)
    assert "part:RV-301" in s["asm:RV-600"].deps                   # declared fallback: every part + previous asm
    st = BuildState(str(tmp_path / "state.json"))
    st.record("asm:RV-600", "fp", {}, {"Dock/RV-601_DockBasePlate.SLDPRT": "h",
                                       "Assemblies/RV-620_PoleContact.SLDASM": "h"}, {})
    apply_traced(s, st, rv_sw.ROOT)
    assert set(s["asm:RV-600"].deps) == {"masses", "part:RV-601", "asm:RV-620"}


def test_fea_needs_its_step_export(steps):
    assert "export:RV-434" in steps["fea:bracket"].deps
    assert "calc:hand" in steps["fea:bracket"].deps


class FakeDoc:
    def __init__(self, saved):
        self.saved = saved

    def GetTitle(self):
        return "doc"

    def SaveAs3(self, out, a, b):
        open(out, "wb").write(b"x")
        self.saved.append(out)
        return 0


class FakeSw:
    def __init__(self):
        self.saved = []

    def OpenDoc6(self, path, *a):
        return FakeDoc(self.saved), 0, 0

    def ActivateDoc3(self, *a):
        return None

    def CloseDoc(self, *a):
        return None

    def SetUserPreferenceIntegerValue(self, *a):
        return True

    def SetUserPreferenceToggle(self, *a):
        return True


@pytest.mark.parametrize("rel, kinds", [
    (r"3DPrinted\RV-306_ChargePadHolder.SLDPRT", {"STEP", "STL"}),
    (r"COTS\Compute\RV-521_RaspberryPi5_ActiveCooler.SLDPRT", {"STEP"}),
])
def test_export_doc_rules(monkeypatch, tmp_path, rel, kinds):
    import export_all
    monkeypatch.setattr(export_all, "EXP", str(tmp_path))
    monkeypatch.setattr(export_all, "cast", lambda obj, iface: obj)
    rows = export_all.export_doc(FakeSw(), rv_sw.ROOT + "\\" + rel)
    assert {k for _, k, ok in rows if ok} == kinds
