import json
import os

from rvbuild.state import BuildState, file_hash, fingerprint, hand_edited, is_stale
from rvbuild.steps import Step


def setup(tmp_path, globals_read=None):
    root = tmp_path / "RobotCAD"
    (root / "3DPrinted").mkdir(parents=True)
    out = root / "3DPrinted" / "RV-306_ChargePadHolder.SLDPRT"
    out.write_bytes(b"part v1")
    step = Step("part:RV-306", "sw", ("table", "build_300_printed", "PARTS", "306"),
                outputs=["3DPrinted/RV-306_*.SLDPRT"])
    st = BuildState.load(str(root / "Admin" / "build_state.json"))
    g = globals_read if globals_read is not None else {"DOCK_POLE_H": 40.0}
    fp = fingerprint(step, [], g, {})
    st.record(step.id, fp, g, [], {"3DPrinted/RV-306_ChargePadHolder.SLDPRT": file_hash(str(out), {})})
    return root, out, step, st, fp


def test_unchanged_step_is_fresh(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    assert is_stale(step, st, {"DOCK_POLE_H": 40.0, "OTHER": 1.0}, fp, str(root)) == (False, "")


def test_changed_global_reason(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    assert is_stale(step, st, {"DOCK_POLE_H": 42.0}, fp, str(root)) == (
        True, "global changed: DOCK_POLE_H 40.0 -> 42.0")


def test_removed_global_marks_reader_stale(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    assert is_stale(step, st, {"OTHER": 1.0}, fp, str(root)) == (True, "global removed: DOCK_POLE_H")


def test_unread_global_change_ignored(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    assert is_stale(step, st, {"DOCK_POLE_H": 40.0, "BODY_L": 999.0}, fp, str(root)) == (False, "")


def test_script_change_is_stale(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    assert is_stale(step, st, {"DOCK_POLE_H": 40.0}, "different", str(root)) == (True, "script changed")


def test_missing_output_is_stale(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    out.unlink()
    stale, why = is_stale(step, st, {"DOCK_POLE_H": 40.0}, fp, str(root))
    assert stale and why.startswith("output missing:")


def test_never_built(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    other = Step("part:RV-307", "sw", ("table", "m", "PARTS", "307"), outputs=[])
    assert is_stale(other, st, {}, "x", str(root)) == (True, "never built")


def test_corrupt_state_means_all_stale(tmp_path):
    p = tmp_path / "build_state.json"
    p.write_text("{not json")
    st = BuildState.load(str(p))
    assert "build_state.json" in st.warning
    step = Step("part:RV-306", "sw", ("table", "m", "PARTS", "306"), outputs=[])
    assert is_stale(step, st, {}, "x", str(tmp_path)) == (True, "never built")


def test_hand_edit_detected(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    assert hand_edited(step, st, str(root), {}) == []
    out.write_bytes(b"edited by hand in SolidWorks")
    assert hand_edited(step, st, str(root), {}) == ["3DPrinted/RV-306_ChargePadHolder.SLDPRT"]


def test_paths_relative(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    st.save()
    text = open(st.path, encoding="utf-8").read()
    assert ":\\" not in text and ":/" not in text
    data = json.loads(text)
    assert "part:RV-306" in data["steps"]


def test_save_is_atomic_roundtrip(tmp_path):
    root, out, step, st, fp = setup(tmp_path)
    st.save()
    again = BuildState.load(st.path)
    assert again.entry("part:RV-306")["fp"] == fp
    assert not os.path.exists(st.path + ".tmp")


def test_fingerprint_depends_on_inputs():
    s = Step("a", "py", ("script", "x.py", ()))
    assert fingerprint(s, [], {}, {"f": "1"}) != fingerprint(s, [], {}, {"f": "2"})
    assert fingerprint(s, [], {"A": 1.0}, {}) == fingerprint(s, [], {"A": 1.0}, {})
