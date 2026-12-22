"""Split A3 schematic sheets into US Letter pages by moving whole regions (blocks).

Each region is a rectangle in the source sheet. Every item whose anchor lies in the region
(first matching region wins) moves to the target page with the region's offset. Wires that
cross between regions are cut at the region edge and both ends get a label with the net
name. Local labels whose name ends up on more than one page become global labels.
"""
import copy
import sys

import sch
import sexpr
from sexpr import Sym, find, findall

KINDS = ("symbol", "wire", "junction", "no_connect", "label", "global_label", "text", "rectangle")


def anchor(it):
    k = it[0]
    if k == "wire":
        return None
    if k == "rectangle":
        s = find(it, "start")
        return (float(s[1]), float(s[2]))
    a = find(it, "at")
    return (float(a[1]), float(a[2]))


def inside(p, r, eps=1e-6):
    return r[0] - eps <= p[0] <= r[2] + eps and r[1] - eps <= p[1] <= r[3] + eps


def region_of(p, regions):
    for i, rg in enumerate(regions):
        if inside(p, rg["rect"]):
            return i
    return None


def shift_xy(node, dx, dy):
    """Shift every (at x y ...), (start/end x y), (xy x y) inside node."""
    if not isinstance(node, list):
        return
    if node and node[0] in ("at", "start", "end", "xy") and len(node) >= 3:
        node[1] = sch.r2(float(node[1]) + dx)
        node[2] = sch.r2(float(node[2]) + dy)
        return
    for x in node:
        if isinstance(x, list):
            shift_xy(x, dx, dy)


def cut_point(a, b, rect):
    """Point where segment a->b leaves rect (a inside). Orthogonal segments only."""
    x0, y0, x1, y1 = rect
    import math
    g = 1.27
    if abs(a[1] - b[1]) < 1e-6:  # horizontal: snap to the grid point just inside rect
        x = math.floor(x1 / g) * g if b[0] > a[0] else math.ceil(x0 / g) * g
        return (sch.r2(x), a[1])
    y = math.floor(y1 / g) * g if b[1] > a[1] else math.ceil(y0 / g) * g
    return (a[0], sch.r2(y))


def make_wire(a, b):
    return [Sym("wire"), [Sym("pts"), [Sym("xy"), sch.r2(a[0]), sch.r2(a[1])], [Sym("xy"), sch.r2(b[0]), sch.r2(b[1])]],
            [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]], [Sym("uuid"), sch.uid()]]


def make_label(text, pt, d):
    ang = {(-1, 0): 180, (1, 0): 0, (0, -1): 90, (0, 1): 270}[d]
    just = "right" if ang in (180, 270) else "left"
    return [Sym("label"), text, [Sym("at"), sch.r2(pt[0]), sch.r2(pt[1]), ang],
            [Sym("effects"), sch.font(), [Sym("justify"), Sym(just), Sym("bottom")]], [Sym("uuid"), sch.uid()]]


def split(src_path, regions, cut_names, dry=False):
    """Return {page_key: [items]} (already shifted) for one source sheet.

    regions: list of dict(rect=(x0,y0,x1,y1), page=key, to=(x,y)) - 'to' is where rect's top-left lands.
    cut_names: {(round x, round y): net} naming wires cut at the given source point.
    """
    t = sexpr.parse(open(src_path, encoding="utf8").read())
    pages = {}
    problems = []
    for it in t:
        if not (isinstance(it, list) and it and it[0] in KINDS):
            continue
        if it[0] == "wire":
            pts = [(float(p[1]), float(p[2])) for p in findall(find(it, "pts"), "xy")]
            a, b = pts
            ra, rb = region_of(a, regions), region_of(b, regions)
            if ra is None or rb is None:
                problems.append(("wire outside regions", a, b))
                continue
            if ra == rb:
                _put(pages, regions[ra], copy.deepcopy(it))
                continue
            # cut, possibly through several regions
            cur, rcur = a, ra
            guard = 0
            while rcur != rb and guard < 10:
                guard += 1
                p = cut_point(cur, b, regions[rcur]["rect"])
                k = (round(p[0]), round(p[1]))
                name = cut_names.get(k)
                if name is None:
                    problems.append(("unnamed cut", p, cur, b))
                    name = "CUT_%d_%d" % k
                d_out = (int((b[0] > cur[0]) - (b[0] < cur[0])), int((b[1] > cur[1]) - (b[1] < cur[1])))
                _put(pages, regions[rcur], make_wire(cur, p), make_label(name, p, d_out))
                nxt = (p[0] + d_out[0] * 1.3, p[1] + d_out[1] * 1.3)
                rcur_new = region_of(nxt, regions)
                if rcur_new is None:
                    problems.append(("gap between regions", p))
                    break
                d_in = (-d_out[0], -d_out[1])
                # the next piece starts at p, labelled, in the next region
                pages.setdefault(regions[rcur_new]["page"], []).append(
                    _shifted(make_label(name, p, d_in), regions[rcur_new]))
                cur, rcur = p, rcur_new
            if rcur == rb:
                _put(pages, regions[rb], make_wire(cur, b))
            continue
        p = anchor(it)
        r = region_of(p, regions)
        if r is None:
            problems.append(("item outside regions", it[0], it[1] if len(it) > 1 and not isinstance(it[1], list) else "", p))
            continue
        it2 = copy.deepcopy(it)
        if it[0] == "rectangle":
            rect = regions[r]["rect"]
            e = find(it2, "end")
            e[1] = min(float(e[1]), rect[2] - 1)
            e[2] = min(float(e[2]), rect[3] - 1)
        _put(pages, regions[r], it2)
    return t, pages, problems


def _shifted(item, rg):
    dx, dy = offset(rg)
    shift_xy(item, dx, dy)
    return item


def offset(rg):
    """Region move, snapped to the 1.27 mm connection grid."""
    g = 1.27
    return (round((rg["to"][0] - rg["rect"][0]) / g) * g, round((rg["to"][1] - rg["rect"][1]) / g) * g)


def _put(pages, rg, *items):
    for it in items:
        pages.setdefault(rg["page"], []).append(_shifted(it, rg))


if __name__ == "__main__":
    print("library module; see build_rv532.py")
    sys.exit(0)


# ---------------------------------------------------------------- page writing
import uuid as _uuid

LABEL_DIR = {0: (1, 0), 180: (-1, 0), 90: (0, -1), 270: (0, 1)}


def page_uuid(key):
    return str(_uuid.uuid5(_uuid.NAMESPACE_URL, "roamview/rv532/letter/" + key))


def build_pages(proj, root_uuid, layout, src_sheet_uuids, already_global):
    """Split every source sheet and write the Letter pages. Returns [(key, file, name, sheet_uuid)]."""
    import os
    out = {}
    header = {}
    local_by_src = {}
    for src, regs in layout.REGIONS.items():
        path = os.path.join(proj, src)
        t, pages, probs = split(path, regs, layout.CUT_NAMES.get(src, {}))
        if probs:
            raise SystemExit("%s: %s" % (src, probs))
        drop_t = set(layout.DROP_TEXT.get(src, []))
        drop_r = set(layout.DROP_RECT_START.get(src, []))
        for key, items in pages.items():
            keep = []
            for it in items:
                if it[0] == "text" and it[1] in drop_t:
                    continue
                if it[0] == "rectangle":
                    st = find(it, "start")
                    reg = [r for r in regs if r["page"] == key]
                    # match against source start: undo shift by checking every region offset
                    hit = False
                    for r in reg:
                        sx = float(st[1]) - offset(r)[0]
                        sy = float(st[2]) - offset(r)[1]
                        if (round(sx), round(sy)) in drop_r:
                            hit = True
                    if hit:
                        continue
                keep.append(it)
            out.setdefault(key, []).extend(keep)
            header[key] = (t, src)
        local_by_src[src] = {x[1] for x in t if isinstance(x, list) and x[:1] == ["label"]}

    # local labels shared between pages -> global
    names_pages = {}
    for key, items in out.items():
        for it in items:
            if it[0] == "label":
                names_pages.setdefault(it[1], set()).add(key)
    to_global = {n for n, ks in names_pages.items() if len(ks) > 1}
    for n in to_global:
        srcs = [s for s, names in local_by_src.items() if n in names]
        if len(srcs) > 1:
            raise SystemExit("label %s is local on several source sheets: %s" % (n, srcs))
    for key, items in out.items():
        for i, it in enumerate(items):
            if it[0] == "label" and it[1] in to_global:
                at = find(it, "at")
                ang = int(float(at[3])) if len(at) > 3 else 0
                d = LABEL_DIR[ang]
                just = "right" if ang in (180, 270) else "left"
                pt = (float(at[1]), float(at[2]))
                items[i] = [Sym("global_label"), it[1], [Sym("shape"), Sym("passive")],
                            [Sym("at"), sch.r2(pt[0]), sch.r2(pt[1]), ang], [Sym("fields_autoplaced"), Sym("yes")],
                            [Sym("effects"), sch.font(), [Sym("justify"), Sym(just)]], [Sym("uuid"), sch.uid()],
                            [Sym("property"), "Intersheetrefs", "${INTERSHEET_REFS}", [Sym("at"), sch.r2(pt[0]), sch.r2(pt[1]), 0],
                             [Sym("hide"), Sym("yes")], [Sym("show_name"), Sym("no")], [Sym("do_not_autoplace"), Sym("no")],
                             [Sym("effects"), sch.font(), [Sym("justify"), Sym(just)]]]]

    written = []
    for key in layout.PAGES:
        fname, sname, title = layout.PAGES[key]
        t, src = header[key]
        primary = fname == src
        suu = src_sheet_uuids[src] if primary else page_uuid(key)
        file_uuid = find(t, "uuid")[1] if primary else page_uuid(key + "/file")
        hdr = [x for x in t if not (isinstance(x, list) and x and x[0] in KINDS) and
               not (isinstance(x, list) and x and x[0] in ("sheet_instances",))]
        page = copy.deepcopy(hdr)
        find(page, "uuid")[1] = file_uuid
        find(page, "paper")[1] = "USLetter"
        find(find(page, "title_block"), "title")[1] = title
        items = out[key]
        for it in items:
            if it[0] == "symbol":
                inst = find(find(find(it, "instances"), "project"), "path")
                inst[1] = "/%s/%s" % (root_uuid, suu)
        page += items
        sh = sch.Sheet.__new__(sch.Sheet)
        sh.t = page
        sh.path = os.path.join(proj, fname)
        for title_b, x0, y0, x1, y1 in layout.NEW_BLOCKS.get(key, []):
            sch.Sheet.add_block(sh, title_b, x0, y0, x1, y1)
        open(sh.path, "w", encoding="utf8", newline="\n").write(sexpr.dump(page) + "\n")
        written.append((key, fname, sname, suu))
    return written, sorted(to_global)
