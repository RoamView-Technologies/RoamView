import subprocess

import pytest
import pywintypes
import win32con
import win32file

import rv_sw
from rvbuild.sw_session import is_locked, is_poisoned, launch_private, shutdown


def test_app_returns_injected_session(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(rv_sw, "_SESSION", sentinel)
    assert rv_sw.app() is sentinel


def test_is_locked_false_for_free_file(tmp_path):
    p = tmp_path / "RV-306.SLDPRT"
    p.write_bytes(b"x")
    assert is_locked(str(p)) is False


def test_is_locked_true_while_held(tmp_path):
    p = tmp_path / "RV-306.SLDPRT"
    p.write_bytes(b"x")
    h = win32file.CreateFile(str(p), win32con.GENERIC_READ, 0, None, win32con.OPEN_EXISTING, 0, None)  # no sharing
    try:
        assert is_locked(str(p)) is True
    finally:
        h.Close()


def test_is_locked_missing_file_is_free(tmp_path):
    assert is_locked(str(tmp_path / "new.SLDPRT")) is False


def test_is_poisoned_classifies():
    assert is_poisoned(pywintypes.com_error(-2147417851, "The server threw an exception.", None, None))
    assert is_poisoned(pywintypes.com_error(-2147023170, "The remote procedure call failed.", None, None))
    assert not is_poisoned(pywintypes.com_error(-2147352567, "Exception occurred.", None, None))
    assert not is_poisoned(ValueError("x"))


def _sw_pids():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq SLDWORKS.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    return {int(l.split('","')[1]) for l in out.splitlines() if "SLDWORKS" in l}


@pytest.mark.sw
def test_launch_private_live():
    before = _sw_pids()
    proc, sw = launch_private()
    try:
        assert sw.GetProcessID() == proc.pid
        assert proc.pid not in before
    finally:
        shutdown(proc, sw)
    assert _sw_pids() == before
