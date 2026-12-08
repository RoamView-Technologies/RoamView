import os
import types

import rv_sw
from rvbuild import trace
from rvbuild.trace import RecordingGlobals, doc_dependencies, instrument

BUILD = os.path.dirname(rv_sw.__file__)


def fake_module(name, inside=True, **attrs):
    m = types.ModuleType(name)
    m.__file__ = os.path.join(BUILD if inside else r"C:\Python\Lib\site-packages", name + ".py")
    for k, v in attrs.items():
        setattr(m, k, v)
    return m


def test_recording_globals_tracks_reads():
    g = RecordingGlobals({"A": 1.0, "B": 2.0, "C": 3.0})
    g["A"]
    g.get("B")
    assert "C" in g
    assert "Z" not in g
    assert g.read == {"A": 1.0, "B": 2.0, "C": 3.0}
    g.reset()
    assert g.read == {}


def test_instrument_replaces_module_G_and_read_globals(monkeypatch):
    monkeypatch.setattr(rv_sw, "read_globals", rv_sw.read_globals)       # restored after the test
    a = fake_module("fake_a", G={"X": 1.0, "Y": 2.0}, read_globals=lambda: {"X": 1.0, "Y": 2.0})
    b = fake_module("fake_b", read_globals=lambda: {"X": 1.0, "Y": 2.0})
    rec = instrument([a, b])
    a.G["X"]
    b.read_globals()["Y"]
    assert rec.read == {"X": 1.0, "Y": 2.0}
    assert rv_sw.read_globals() is rec


def test_instrument_ignores_foreign_modules(monkeypatch):
    monkeypatch.setattr(rv_sw, "read_globals", rv_sw.read_globals)
    foreign = fake_module("numpyish", inside=False, G={"X": 1.0})
    before = foreign.G
    instrument([foreign])
    assert foreign.G is before


def test_doc_dependencies_reads_name_path_pairs():
    class FakeSw:
        def GetDocumentDependencies2(self, path, traverse, search, add_read_only):
            return ("RV-501_Gearmotor.SLDPRT", r"C:\cad\COTS\RV-501_Gearmotor.SLDPRT",
                    "RV-000_Layout.SLDPRT", r"C:\cad\Layout\RV-000_Layout.SLDPRT")
    assert doc_dependencies(FakeSw(), r"C:\cad\Assemblies\RV-110.SLDASM") == [
        r"C:\cad\COTS\RV-501_Gearmotor.SLDPRT", r"C:\cad\Layout\RV-000_Layout.SLDPRT"]


def test_doc_dependencies_none_is_empty():
    class FakeSw:
        def GetDocumentDependencies2(self, *a):
            return None
    assert doc_dependencies(FakeSw(), "x") == []
    assert trace is not None
