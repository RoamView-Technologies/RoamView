"""Private, hidden SolidWorks sessions for the runner. Never attaches to a session it did not start:
Dispatch/DispatchEx return the first running SolidWorks, so we start SLDWORKS.exe ourselves and find it in the
Running Object Table under its moniker SolidWorks_PID_<pid>."""
import subprocess
import time

import pythoncom
import pywintypes
import win32com.client as w32

from rv_sw import cast

SLDWORKS_EXE = r"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"
POISONED_HR = {-2147023170, -2147023174, -2147417851, -2147418111}   # RPC failed/unavailable, server threw, call rejected


def launch_private(timeout=240):
    proc = subprocess.Popen([SLDWORKS_EXE])
    want = f"SolidWorks_PID_{proc.pid}"
    rot = pythoncom.GetRunningObjectTable()
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"SLDWORKS.exe exited with code {proc.returncode} (licence refused?)")
        for mk in rot:
            try:
                name = mk.GetDisplayName(pythoncom.CreateBindCtx(0), None)
            except pythoncom.com_error:
                continue
            if want in name:
                obj = rot.GetObject(mk).QueryInterface(pythoncom.IID_IDispatch)
                return proc, cast(w32.Dispatch(obj), "ISldWorks")
        time.sleep(1)
    proc.kill()
    raise RuntimeError(f"{want} never appeared in the Running Object Table")


def set_fast(sw, on):
    sw.Visible = not on
    sw.CommandInProgress = on
    doc = sw.ActiveDoc
    if doc is not None:
        doc = cast(doc, "IModelDoc2")
        view = cast(doc.ActiveView, "IModelView")
        if view is not None:
            view.EnableGraphicsUpdate = not on
        doc.FeatureManager.EnableFeatureTree = not on


def shutdown(proc, sw, grace=20):
    try:
        sw.CloseAllDocuments(True)
        sw.ExitApp()
    except Exception:  # noqa: BLE001 - a dead session is what we are cleaning up
        pass
    try:
        proc.wait(grace)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(10)


def is_locked(path):
    try:
        with open(path, "r+b"):
            return False
    except FileNotFoundError:
        return False
    except PermissionError:
        return True


def is_poisoned(exc):
    if isinstance(exc, pywintypes.com_error):
        return exc.hresult in POISONED_HR or "server threw an exception" in str(exc).lower()
    return "server threw an exception" in str(exc).lower()
