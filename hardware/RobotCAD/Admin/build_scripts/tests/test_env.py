import ast
import glob
import os
import re
import sys

import rv_sw

BUILD = os.path.dirname(os.path.abspath(rv_sw.__file__))
DIST = {"PIL": "pillow", "skfem": "scikit-fem", "win32com": "pywin32", "pythoncom": "pywin32", "pywintypes": "pywin32",
        "win32con": "pywin32", "win32file": "pywin32", "cairo": "pycairo", "imageio_ffmpeg": "imageio-ffmpeg",
        "matplotlib": "matplotlib", "vtk": "vtk"}
DOCS = [os.path.join(rv_sw.ROOT, "README.md"), os.path.join(rv_sw.ROOT, "Simulation", "HOW_TO_RUN_SIMULATIONS.md"),
        os.path.join(rv_sw.ROOT, "Simulation", "MATLAB", "README.md")]


def scripts():
    return sorted(glob.glob(os.path.join(BUILD, "*.py")) + glob.glob(os.path.join(BUILD, "rvbuild", "*.py"))
                  + glob.glob(os.path.join(BUILD, "tests", "*.py")))


def third_party_imports():
    local = {os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(BUILD, "*.py"))}
    local |= {"rvbuild", "fakes", "fake_build"}
    names = set()
    for p in scripts():
        for node in ast.walk(ast.parse(open(p, encoding="utf-8").read())):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names.add(node.module.split(".")[0])
    return {n for n in names if n not in sys.stdlib_module_names and n not in local}


def test_every_third_party_import_in_requirements():
    req = open(os.path.join(BUILD, "requirements.txt"), encoding="utf-8").read().lower()
    pinned = {m.group(1) for m in re.finditer(r"^([a-z0-9_.-]+)==", req, re.M)}
    missing = sorted(DIST.get(n, n).lower() for n in third_party_imports() if DIST.get(n, n).lower() not in pinned)
    assert missing == []


def test_no_stale_venv_paths():
    bad = []
    for p in scripts() + DOCS:
        if os.path.basename(p) == "test_env.py":
            continue
        text = open(p, encoding="utf-8").read()
        for word in ("rvcv", "rv-venv", "build_001_reference_dock", "docking_video"):
            if word in text:
                bad.append(f"{os.path.basename(p)}: {word}")
    assert bad == []
