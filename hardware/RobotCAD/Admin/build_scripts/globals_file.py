"""RV_globals.txt in Python: the one parser every script uses. No SolidWorks imports, so the offline tools
(hand_calcs, fea, fov_check, export_urdf, the videos) run without pywin32."""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
GLOBALS = os.path.join(ROOT, "Admin", "RV_globals.txt")


def read_globals(path=GLOBALS):
    """Evaluate RV_globals.txt in Python too, so scripts can place geometry near its final spot.
    Order-independent, like SolidWorks' automatic solve order."""
    pending = {}
    for line in open(path, encoding="utf-8"):
        if "=" in line:
            name, expr = line.split("=", 1)
            pending[name.strip().strip('"')] = expr.strip()
    vals = {}
    while pending:
        progress = False
        for name, expr in list(pending.items()):
            refs = re.findall(r'"([^"]+)"', expr)
            if all(r in vals for r in refs):
                e = expr
                for r in sorted(refs, key=len, reverse=True):
                    e = e.replace(f'"{r}"', repr(vals[r]))
                vals[name] = float(eval(e, {"__builtins__": {}, "abs": abs}))
                del pending[name]
                progress = True
        if not progress:
            raise ValueError(f"unresolvable globals: {pending}")
    return vals
