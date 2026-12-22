"""Minimal S-expression reader/writer for KiCad files."""

import re

_tok = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))')


class Sym(str):
    """Unquoted atom."""


def parse(text):
    stack, cur = [], []
    pos = 0
    n = len(text)
    while pos < n:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("bad token at %d" % pos)
        pos = m.end()
        lp, rp, s, a = m.groups()
        if lp:
            stack.append(cur)
            cur = []
        elif rp:
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif s is not None:
            cur.append(s[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        elif a is not None:
            cur.append(Sym(a))
    return cur[0]


def q(s):
    return (
        '"'
        + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        + '"'
    )


def fmt(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return str(v)
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def dump(e, ind=0):
    if not isinstance(e, list):
        if isinstance(e, Sym):
            return str(e)
        if isinstance(e, (int, float, bool)):
            return fmt(e)
        return q(e)
    if all(not isinstance(x, list) for x in e):
        return "(" + " ".join(dump(x) for x in e) + ")"
    pad = "\t" * (ind + 1)
    out = "(" + dump(e[0])
    for x in e[1:]:
        if isinstance(x, list):
            out += "\n" + pad + dump(x, ind + 1)
        else:
            out += " " + dump(x)
    return out + "\n" + "\t" * ind + ")"


def find(e, key):
    for x in e:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def findall(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]
