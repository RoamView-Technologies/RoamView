"""Record which globals a step reads and which documents its outputs reference."""
import os

import rv_sw

BUILD = os.path.normcase(os.path.dirname(os.path.abspath(rv_sw.__file__)))


class RecordingGlobals(dict):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.read = {}

    def __getitem__(self, key):
        v = super().__getitem__(key)
        self.read[key] = v
        return v

    def get(self, key, default=None):
        if key in self:
            return self[key]
        return default

    def __contains__(self, key):
        found = super().__contains__(key)
        if found:
            self.read[key] = super().__getitem__(key)
        return found

    def reset(self):
        self.read = {}


def project_dirs():
    """build_scripts, plus any extra folders in RVBUILD_PROJECT_DIRS (used by the tests)."""
    extra = [os.path.normcase(os.path.abspath(d)) for d in os.environ.get("RVBUILD_PROJECT_DIRS", "").split(os.pathsep) if d]
    return [BUILD] + extra


def _ours(module):
    f = getattr(module, "__file__", None)
    return bool(f) and os.path.normcase(os.path.dirname(os.path.abspath(f))) in project_dirs()


def instrument(modules):
    """One shared recorder: every project module's G and read_globals (and rv_sw.read_globals) return it."""
    values = {}
    for m in modules:
        if _ours(m) and isinstance(getattr(m, "G", None), dict):
            values.update(dict(m.G))
    rec = RecordingGlobals(values)
    _original = getattr(rv_sw.read_globals, "__wrapped__", rv_sw.read_globals)

    def recorded(path=None):
        if not dict.__len__(rec):                      # no module had G yet: load the file once
            dict.update(rec, _original() if path is None else _original(path))
        return rec

    recorded.__wrapped__ = _original
    rv_sw.read_globals = recorded
    for m in modules:
        if not _ours(m):
            continue
        if isinstance(getattr(m, "G", None), dict):
            m.G = rec
        if callable(getattr(m, "read_globals", None)) and m is not rv_sw:
            m.read_globals = recorded
    return rec


def doc_dependencies(sw, path):
    """Absolute paths of the documents `path` references (flat [name, path, name, path, ...] array)."""
    arr = sw.GetDocumentDependencies2(path, False, True, False)
    if not arr:
        return []
    return [p for p in list(arr)[1::2] if p]
