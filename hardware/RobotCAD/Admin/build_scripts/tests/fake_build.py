"""A build module shaped like build_300_printed.py, for the worker-pool tests."""
import os

import pywintypes

G = {"A": 5.0, "B": 6.0}
_calls = {"poison_once": 0}


def _out(name):
    return os.path.join(os.environ["RVTEST_ROOT"], name)


def p1(sw):
    with open(_out("out1.txt"), "w") as f:
        f.write(f"A={G['A']}")
    print("built part 1")
    return {"part": "RV-1"}


def p_poison_once(sw):
    _calls["poison_once"] += 1
    if _calls["poison_once"] == 1:
        raise pywintypes.com_error(-2147417851, "The server threw an exception.", None, None)
    with open(_out("out2.txt"), "w") as f:
        f.write("ok")
    return {"part": "RV-2"}


def p_poison_always(sw):
    raise pywintypes.com_error(-2147417851, "The server threw an exception.", None, None)


def p_locked(sw):
    with open(_out("locked.txt"), "w") as f:
        f.write("overwritten")
    return {"part": "RV-3"}


PARTS = {"1": p1, "poison_once": p_poison_once, "poison_always": p_poison_always, "locked": p_locked}
