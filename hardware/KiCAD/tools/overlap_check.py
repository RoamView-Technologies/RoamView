"""Approximate overlap check for KiCad schematic pages.

Builds boxes for: visible symbol texts (reference/value), labels, global labels, free text,
symbol bodies; and segments for wires and pins. Reports text that overlaps other text, a
symbol body that is not its own, or a wire that does not belong to it. Sizes are estimates of
the KiCad stroke font (char width ~0.9 x size), so treat results as a checklist.
Usage: python overlap_check.py file.kicad_sch [...]
"""
import math
import sys

import sch
import sexpr
from sexpr import find, findall

CW = 0.92  # char width / font size
SHRINK = 0.25


def text_len(s, size):
    s = s.replace("~{", "").replace("}", "")
    return len(s) * size * CW


def box_from(x, y, w, h, ang, hj, vj):
    """Text box for anchor (x, y), angle 0/90/180/270, justification."""
    if ang in (90, 270):
        # vertical text reads bottom-to-top; swap roles
        if hj == "left":
            y0, y1 = (y - w, y) if ang == 90 else (y, y + w)
        elif hj == "right":
            y0, y1 = (y, y + w) if ang == 90 else (y - w, y)
        else:
            y0, y1 = y - w / 2, y + w / 2
        if vj == "bottom":
            x0, x1 = x - h, x
        elif vj == "top":
            x0, x1 = x, x + h
        else:
            x0, x1 = x - h / 2, x + h / 2
        return (x0, y0, x1, y1)
    if hj == "left":
        x0, x1 = (x, x + w) if ang == 0 else (x - w, x)
    elif hj == "right":
        x0, x1 = (x - w, x) if ang == 0 else (x, x + w)
    else:
        x0, x1 = x - w / 2, x + w / 2
    if vj == "bottom":
        y0, y1 = y - h, y
    elif vj == "top":
        y0, y1 = y, y + h
    else:
        y0, y1 = y - h / 2, y + h / 2
    return (x0, y0, x1, y1)


def justify(node):
    eff = find(node, "effects")
    j = find(eff, "justify") if eff else None
    hj, vj = "center", "center"
    if j:
        for v in j[1:]:
            if v in ("left", "right"):
                hj = str(v)
            if v in ("top", "bottom"):
                vj = str(v)
    size = 1.27
    if eff and find(eff, "font") and find(find(eff, "font"), "size"):
        size = float(find(find(eff, "font"), "size")[1])
    return hj, vj, size


def shrink(b, d=SHRINK):
    return (b[0] + d, b[1] + d, b[2] - d, b[3] - d)


def hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def seg_box(a, b):
    return (min(a[0], b[0]) - 0.05, min(a[1], b[1]) - 0.05, max(a[0], b[0]) + 0.05, max(a[1], b[1]) + 0.05)


def check(path):
    sh = sch.Sheet(path)
    texts = []   # (box, owner_id, desc, anchor)
    issues_pre = []
    bodies = []  # (box, owner_id, desc)
    psyms = []   # power-symbol graphics: checked against text only
    segs = []    # (a, b, owner_id)
    for s in sh.items("symbol"):
        lib = find(s, "lib_id")[1]
        ref = sh.ref(s)
        at = [float(v) for v in find(s, "at")[1:4]]
        bx = sch.body_bbox(sh.libsyms[lib])
        rot = at[2]
        corners = [sch.transform(x, -y, at) for x, y in ((bx[0], bx[1]), (bx[2], bx[3]))]
        b = (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))
        if not lib.endswith((":GND", ":PWR_FLAG")):
            bodies.append((b, id(s), ref))
        else:
            psyms.append((b, id(s), ref))
        for num, (pt, d, p) in sh.pin_positions(s).items():
            if p["hidden"]:
                continue
            # pin line runs from the connection point toward the body
            ln = 2.54
            segs.append((pt, (pt[0] - d[0] * ln, pt[1] - d[1] * ln), id(s)))
        for prop in findall(s, "property"):
            if find(prop, "hide") or prop[1] not in ("Reference", "Value") or not prop[2]:
                continue
            if ref.startswith("#") and prop[1] == "Reference":
                continue
            pa = find(prop, "at")
            hj, vj, size = justify(prop)
            ang = int(float(pa[3])) % 360 if len(pa) > 3 else 0
            box = box_from(float(pa[1]), float(pa[2]), text_len(prop[2], size), size, ang, hj, vj)
            texts.append((box, id(s), "%s %s '%s'" % (ref, prop[1], prop[2]), None))
    for w in sh.items("wire"):
        a, b = sh.wire_pts(w)
        segs.append((a, b, id(w)))
    for r in sh.items("rectangle"):
        st, en = find(r, "start"), find(r, "end")
        x0, y0, x1, y1 = float(st[1]), float(st[2]), float(en[1]), float(en[2])
        for p0, p1 in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            segs.append((p0, p1, id(r)))
    # pin names drawn inside the body: check left/right names on the same row against each other
    for s_ in sh.items("symbol"):
        lib = find(s_, "lib_id")[1]
        sd = sh.libsyms[lib]
        pn = find(sd, "pin_names")
        if pn is not None and find(pn, "hide") is not None:
            continue
        bx = sch.body_bbox(sd)
        rows = {}
        for p in sch.sym_pins(sd):
            if p["hidden"] or not p["name"] or p["name"] == "~":
                continue
            if int(p["a"]) in (0, 180):
                rows.setdefault(round(p["y"], 2), []).append(p)
        width = bx[2] - bx[0]
        for y, ps in rows.items():
            if len(ps) == 2:
                need = sum(text_len(p["name"], 1.27) for p in ps) + 2 * 1.016 + 2.0
                if need > width:
                    texts.append(((0, 0, 0, 0), id(s_), "", None))
                    issues_pre.append("pin names collide inside %s: %s / %s" % (sh.ref(s_), ps[0]["name"], ps[1]["name"]))
    for k in ("label", "global_label"):
        for lb in sh.items(k):
            at = find(lb, "at")
            x, y, ang = float(at[1]), float(at[2]), int(float(at[3])) % 360
            hj, vj, size = justify(lb)
            w = text_len(lb[1], size)
            if k == "global_label":
                w += 2.6
                d = {0: (1, 0), 180: (-1, 0), 90: (0, -1), 270: (0, 1)}[ang]
                if d[0]:
                    box = (min(x, x + d[0] * w), y - 1.3, max(x, x + d[0] * w), y + 1.3)
                else:
                    box = (x - 1.3, min(y, y + d[1] * w), x + 1.3, max(y, y + d[1] * w))
            else:
                # local label: text runs away from the anchor, sitting just above (or left of) the wire
                if ang == 0:
                    box = (x, y - size - 0.3, x + w, y - 0.3)
                elif ang == 180:
                    box = (x - w, y - size - 0.3, x, y - 0.3)
                elif ang == 90:
                    box = (x - size - 0.3, y - w, x - 0.3, y)
                else:
                    box = (x - size - 0.3, y, x - 0.3, y + w)
            texts.append((box, id(lb), "%s '%s'" % (k, lb[1]), (x, y)))
    for t in sh.items("text"):
        at = find(t, "at")
        hj, vj, size = justify(t)
        box = box_from(float(at[1]), float(at[2]), text_len(t[1], size), size, 0, hj, vj)
        texts.append((box, id(t), "text '%s'" % t[1][:30], None))

    issues = list(issues_pre)
    for i, (ba, oa, da, anc_a) in enumerate(texts):
        if not da:
            continue
        A = shrink(ba)
        for bb, ob, db, anc_b in texts[i + 1:]:
            if oa != ob and hit(A, shrink(bb)):
                issues.append("text/text: %s  <>  %s" % (da, db))
        for bb, ob, db in bodies + psyms:
            if oa != ob and hit(A, shrink(bb, 0.1)):
                issues.append("text/body: %s  <>  %s body" % (da, db))
        for a, b, ow in segs:
            if ow == oa:
                continue
            if anc_a and (sch.key(a) == sch.key(anc_a) or sch.key(b) == sch.key(anc_a) or sch.on_segment(sch.key(anc_a), a, b)):
                continue  # the label's own wire
            if hit(A, seg_box(a, b)):
                issues.append("text/wire: %s  <>  wire %s-%s" % (da, sch.key(a), sch.key(b)))
    for i, (ba, oa, da) in enumerate(bodies):
        for bb, ob, db in bodies[i + 1:]:
            if hit(shrink(ba, 0.1), shrink(bb, 0.1)):
                issues.append("body/body: %s <> %s" % (da, db))
    return sorted(set(issues))


if __name__ == "__main__":
    total = 0
    for p in sys.argv[1:]:
        res = check(p)
        total += len(res)
        print("== %s: %d" % (p.split("/")[-1], len(res)))
        for r in res:
            print("   " + r)
    print("TOTAL", total)
