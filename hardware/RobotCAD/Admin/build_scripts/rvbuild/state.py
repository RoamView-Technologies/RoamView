"""Fingerprints and Admin/build_state.json: what was built from which inputs, and what it wrote."""
import glob
import hashlib
import json
import os
import time


def file_hash(path, cache):
    st = os.stat(path)
    key = (os.path.abspath(path), st.st_size, st.st_mtime_ns)
    if key not in cache:
        h = hashlib.sha1()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        cache[key] = h.hexdigest()
    return cache[key]


def fingerprint(step, scripts, globals_read, input_hashes, cache=None):
    cache = {} if cache is None else cache
    h = hashlib.sha1()
    h.update(repr(step.action).encode())
    for s in sorted(scripts):
        h.update(file_hash(s, cache).encode())
    h.update(repr(sorted(globals_read.items())).encode())
    h.update(repr(sorted(input_hashes.items())).encode())
    return h.hexdigest()


class BuildState:
    def __init__(self, path):
        self.path, self.steps, self.warning = path, {}, ""

    @classmethod
    def load(cls, path):
        st = cls(path)
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    st.steps = json.load(f)["steps"]
            except (ValueError, KeyError, TypeError) as e:
                st.warning = f"{os.path.basename(path)} unreadable ({e}); treating every step as never built"
                st.steps = {}
        return st

    def save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "steps": self.steps}, f, indent=1, sort_keys=True)
        os.replace(tmp, self.path)

    def entry(self, step_id):
        return self.steps.get(step_id)

    def record(self, step_id, fp, globals_read, inputs, outputs):
        """inputs: {relpath: hash} (or a list of relpaths); outputs: {relpath: hash}; all relative to ROOT."""
        if not isinstance(inputs, dict):
            inputs = {p: "" for p in inputs}
        self.steps[step_id] = {"fp": fp, "globals": dict(globals_read), "inputs": dict(inputs),
                               "outputs": dict(outputs), "t": time.strftime("%Y-%m-%d %H:%M:%S")}


def _rel(path, root):
    return os.path.relpath(path, root).replace("\\", "/")


def resolve_outputs(step, root):
    """ROOT-relative files currently matching the step's output globs."""
    out = []
    for pat in step.outputs:
        out += [_rel(p, root) for p in glob.glob(os.path.join(root, pat), recursive=True)]
    return sorted(set(out))


def is_stale(step, state, current_globals, fp_now, root, cache=None):
    cache = {} if cache is None else cache
    e = state.entry(step.id)
    if e is None:
        return True, "never built"
    for name, old in sorted(e["globals"].items()):
        if name not in current_globals:
            return True, f"global removed: {name}"
        if current_globals[name] != old:
            return True, f"global changed: {name} {old} -> {current_globals[name]}"
    for p, old in sorted(e["inputs"].items()):
        full = os.path.join(root, p)
        if not os.path.exists(full):
            return True, f"input missing: {p}"
        if old and file_hash(full, cache) != old:
            return True, f"input changed: {p}"
    for p in sorted(e["outputs"]):
        if not os.path.exists(os.path.join(root, p)):
            return True, f"output missing: {p}"
    for pat in step.outputs:
        if not glob.glob(os.path.join(root, pat), recursive=True):
            return True, f"output missing: {pat}"
    if e["fp"] != fp_now:
        return True, "script changed"
    return False, ""


def hand_edited(step, state, root, cache):
    e = state.entry(step.id)
    if e is None:
        return []
    out = []
    for p, old in sorted(e["outputs"].items()):
        full = os.path.join(root, p)
        if old and os.path.exists(full) and file_hash(full, cache) != old:
            out.append(p)
    return out
