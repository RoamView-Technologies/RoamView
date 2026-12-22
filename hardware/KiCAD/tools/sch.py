"""Edit KiCad 10 schematic files in place: remove parts with their wiring, add parts,
labels, wires and blocks. Coordinates are in mm, schematic frame (y down)."""

import math
import uuid as _uuid

import sexpr
from sexpr import Sym, find, findall

GRID = 1.27
import os

FORCE_ON_BOARD = os.environ.get("RV_FORCE_ON_BOARD") == "1"


def uid():
    return str(_uuid.uuid4())


def r2(v):
    return round(v / 0.01) * 0.01


def key(p):
    return (round(p[0], 2), round(p[1], 2))


def font(size=1.27, bold=False):
    f = [Sym("font"), [Sym("size"), size, size]]
    if bold:
        f.append([Sym("bold"), Sym("yes")])
    return f


# ---------------------------------------------------------------- library
class Lib:
    """Symbols from a .kicad_sym file, keyed by bare name."""

    def __init__(self, path):
        t = sexpr.parse(open(path, encoding="utf8").read())
        self.tree = t
        self.syms = {s[1]: s for s in findall(t, "symbol")}

    def pins(self, name):
        return sym_pins(self.syms[name])


def sym_pins(symdef):
    out = []
    for sub in findall(symdef, "symbol"):
        for p in findall(sub, "pin"):
            at = find(p, "at")
            num = find(p, "number")[1]
            nm = find(p, "name")[1]
            out.append(
                dict(
                    num=num,
                    name=nm,
                    x=float(at[1]),
                    y=float(at[2]),
                    a=float(at[3]) if len(at) > 3 else 0.0,
                    hidden=find(p, "hide") is not None,
                )
            )
    return out


def transform(px, py, at, mirror=None):
    """Lib point -> schematic point for a symbol placed at (x, y, rot)."""
    x, y = px, -py
    if mirror == "x":
        y = -y
    elif mirror == "y":
        x = -x
    rot = math.radians(at[2])
    # KiCad rotates CCW on screen; screen y is down, so use -rot in screen frame
    c, s = round(math.cos(rot)), round(math.sin(rot))
    xr = x * c + y * s
    yr = -x * s + y * c
    return (r2(at[0] + xr), r2(at[1] + yr))


def out_dir(a, at_rot):
    """Direction pointing away from the body for a pin with lib angle a."""
    ang = math.radians(a + 180 + at_rot)
    dx, dy = round(math.cos(ang)), -round(math.sin(ang))
    return dx, dy


# ---------------------------------------------------------------- sheet
class Sheet:
    def __init__(self, path, project="RoamView", inst_path=None):
        self.path = path
        self.t = sexpr.parse(open(path, encoding="utf8").read())
        self.project = project
        self.inst_path = inst_path
        self.libsyms = {s[1]: s for s in findall(find(self.t, "lib_symbols"), "symbol")}

    # ---- queries
    def items(self, kind):
        return [x for x in self.t if isinstance(x, list) and x and x[0] == kind]

    def ref(self, s):
        for p in findall(s, "property"):
            if p[1] == "Reference":
                return p[2]

    def prop(self, s, name):
        for p in findall(s, "property"):
            if p[1] == name:
                return p
        return None

    def symbol(self, ref):
        for s in self.items("symbol"):
            if self.ref(s) == ref:
                return s
        raise KeyError(ref)

    def pin_positions(self, s):
        lib = find(s, "lib_id")[1]
        at = [float(v) for v in find(s, "at")[1:4]]
        m = find(s, "mirror")
        mirror = str(m[1]) if m else None
        res = {}
        for p in sym_pins(self.libsyms[lib]):
            res[p["num"]] = (
                transform(p["x"], p["y"], at, mirror),
                out_dir(p["a"], at[2]),
                p,
            )
        return res

    def all_pin_points(self, exclude=()):
        pts = {}
        for s in self.items("symbol"):
            if id(s) in exclude:
                continue
            for num, (pt, d, p) in self.pin_positions(s).items():
                pts.setdefault(key(pt), []).append((s, num))
        return pts

    @staticmethod
    def wire_pts(w):
        pts = find(w, "pts")
        return [(float(a[1]), float(a[2])) for a in findall(pts, "xy")]

    # ---- removal
    def remove_refs(self, refs, keep_labels=()):
        """Delete symbols and any wiring/labels/power symbols left dangling."""
        dead = [self.symbol(r) for r in refs]
        dead_ids = {id(s) for s in dead}
        frontier = set()
        for s in dead:
            for num, (pt, d, p) in self.pin_positions(s).items():
                frontier.add(key(pt))
        self.t[:] = [x for x in self.t if id(x) not in dead_ids]
        self._cascade(frontier, keep_labels)

    def _connections(self, pt):
        """Things still attached at pt: wire ends, wire mid-points, pins."""
        n = 0
        for w in self.items("wire"):
            a, b = self.wire_pts(w)
            if key(a) == pt or key(b) == pt:
                n += 1
            elif on_segment(pt, a, b):
                n += 2
        pins = self.all_pin_points()
        n += len(pins.get(pt, []))
        return n

    def _cascade(self, frontier, keep_labels=()):
        changed = True
        while changed:
            changed = False
            pins = self.all_pin_points()
            for pt in list(frontier):
                if pt in pins:
                    # a power symbol / flag whose only partner is gone
                    for s, num in pins[pt]:
                        lib = find(s, "lib_id")[1]
                        if (
                            lib in ("RoamView:GND", "RoamView:PWR_FLAG")
                            and self._connections(pt) <= 1
                        ):
                            self.t.remove(s)
                            changed = True
                    continue
                wires = [
                    w
                    for w in self.items("wire")
                    if key(self.wire_pts(w)[0]) == pt or key(self.wire_pts(w)[1]) == pt
                ]
                mids = [
                    w for w in self.items("wire") if on_segment(pt, *self.wire_pts(w))
                ]
                if len(wires) == 1 and not mids:
                    w = wires[0]
                    a, b = self.wire_pts(w)
                    other = key(b) if key(a) == pt else key(a)
                    self.t.remove(w)
                    frontier.add(other)
                    changed = True
                if len(wires) == 0 and not mids:
                    for kind in ("label", "global_label", "no_connect", "junction"):
                        for x in self.items(kind):
                            at = find(x, "at")
                            if key((float(at[1]), float(at[2]))) == pt and (
                                kind == "no_connect"
                                or kind == "junction"
                                or x[1] not in keep_labels
                            ):
                                self.t.remove(x)
                                changed = True
                frontier.discard(pt) if not changed else None
        self.clean_junctions()

    def clean_junctions(self):
        for j in self.items("junction"):
            at = find(j, "at")
            pt = key((float(at[1]), float(at[2])))
            if self._connections(pt) < 3:
                self.t.remove(j)

    def remove_items_in(self, x0, y0, x1, y1, kinds=("rectangle", "text")):
        for kind in kinds:
            for x in self.items(kind):
                if kind == "rectangle":
                    s, e = find(x, "start"), find(x, "end")
                    if (
                        float(s[1]) >= x0
                        and float(s[2]) >= y0
                        and float(e[1]) <= x1
                        and float(e[2]) <= y1
                    ):
                        self.t.remove(x)
                else:
                    at = find(x, "at")
                    if x0 <= float(at[1]) <= x1 and y0 <= float(at[2]) <= y1:
                        self.t.remove(x)

    def remove_text(self, text):
        for x in self.items("text"):
            if x[1] == text:
                self.t.remove(x)

    def remove_label_at(self, pt):
        for kind in ("label", "global_label", "no_connect"):
            for x in self.items(kind):
                at = find(x, "at")
                if key((float(at[1]), float(at[2]))) == key(pt):
                    self.t.remove(x)

    def rename_label(self, old, new, kind=None):
        n = 0
        for k in ([kind] if kind else ["label", "global_label"]):
            for x in self.items(k):
                if x[1] == old:
                    x[1] = new
                    n += 1
        return n

    # ---- adding
    def ensure_lib(self, lib, name):
        full = "RoamView:" + name
        if full in self.libsyms:
            return full
        src = lib.syms[name]
        cp = sexpr.parse(sexpr.dump(src))
        cp[1] = full
        # sub-symbols keep their bare names
        find(self.t, "lib_symbols").append(cp)
        self.libsyms[full] = cp
        return full

    def add_symbol(
        self,
        lib,
        name,
        ref,
        value,
        x,
        y,
        rot=0,
        footprint="",
        datasheet="",
        description="",
        fields=None,
        on_board=True,
        in_bom=True,
        ref_off=None,
        val_off=None,
        hide_value=False,
    ):
        full = self.ensure_lib(lib, name)
        x, y = r2(x), r2(y)
        sym = [
            Sym("symbol"),
            [Sym("lib_id"), full],
            [Sym("at"), x, y, rot],
            [Sym("unit"), 1],
            [Sym("body_style"), 1],
            [Sym("exclude_from_sim"), Sym("no")],
            [Sym("in_bom"), Sym("yes" if in_bom else "no")],
            [Sym("on_board"), Sym("yes" if (on_board or FORCE_ON_BOARD) else "no")],
            [Sym("in_pos_files"), Sym("yes" if on_board else "no")],
            [Sym("dnp"), Sym("no")],
            [Sym("uuid"), uid()],
        ]
        pins = sym_pins(lib.syms[name])
        bx0, by0, bx1, by1 = body_bbox(lib.syms[name])
        sides = {0: "left", 180: "right", 270: "top", 90: "bottom"}
        used = {sides.get(int(p["a"]) % 360) for p in pins if not p["hidden"]}
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        jl = jr = None
        if ref_off is None:
            if "top" not in used and "bottom" not in used:
                ref_off, val_off2 = (cx, by0 - 1.27), (cx, by1 + 2.54)
            elif "right" not in used:
                ref_off, val_off2 = (bx1 + 1.27, cy - 1.27), (bx1 + 1.27, cy + 1.27)
                jl = "left"
            elif "top" not in used:
                ref_off, val_off2 = (cx, by0 - 3.81), (cx, by0 - 1.27)
            elif "bottom" not in used:
                ref_off, val_off2 = (cx, by1 + 2.54), (cx, by1 + 5.08)
            else:
                ref_off, val_off2 = (bx0, by0 - 1.27), (bx1 + 1.27, by1 + 1.27)
                jl = "left"
            if val_off is None:
                val_off = val_off2

        def prop(n, v, off=None, hide=False, just=None):
            ax, ay = (x + off[0], y + off[1]) if off else (x, y)
            eff = [Sym("effects"), font()]
            if just:
                eff.append([Sym("justify"), Sym(just)])
            p = [Sym("property"), n, v, [Sym("at"), r2(ax), r2(ay), 0]]
            if hide:
                p.append([Sym("hide"), Sym("yes")])
            p += [
                [Sym("show_name"), Sym("no")],
                [Sym("do_not_autoplace"), Sym("no")],
                eff,
            ]
            return p

        sym.append(prop("Reference", ref, ref_off, just=jl))
        sym.append(prop("Value", value, val_off, hide=hide_value, just=jl))
        sym.append(prop("Footprint", footprint, hide=True))
        sym.append(prop("Datasheet", datasheet, hide=True))
        sym.append(prop("Description", description, hide=True))
        for k, v in (fields or {}).items():
            sym.append(prop(k, v, hide=True))
        for p in pins:
            sym.append([Sym("pin"), p["num"], [Sym("uuid"), uid()]])
        sym.append(
            [
                Sym("instances"),
                [
                    Sym("project"),
                    self.project,
                    [
                        Sym("path"),
                        self.inst_path,
                        [Sym("reference"), ref],
                        [Sym("unit"), 1],
                    ],
                ],
            ]
        )
        self.t.append(sym)
        return sym

    def add_power(self, lib, name, x, y, rot=0):
        n = len(
            [
                s
                for s in self.items("symbol")
                if find(s, "lib_id")[1].endswith(":" + name)
            ]
        )
        ref = "#PWR%04d" % (9000 + n) if name != "PWR_FLAG" else "#FLG%04d" % (9000 + n)
        voff = {0: (0, 3.81), 180: (0, -3.81), 90: (3.81, 0), 270: (-3.81, 0)}[rot]
        s = self.add_symbol(
            lib,
            name,
            ref,
            "GND" if name == "GND" else name,
            x,
            y,
            rot,
            ref_off=(0, 6),
            val_off=voff,
            in_bom=False,
            on_board=True,
            hide_value=(name == "GND" and rot != 0),
        )
        self.prop(s, "Reference").append([Sym("hide"), Sym("yes")])
        return s

    def add_wire(self, a, b):
        if key(a) == key(b):
            return
        self.t.append(
            [
                Sym("wire"),
                [
                    Sym("pts"),
                    [Sym("xy"), r2(a[0]), r2(a[1])],
                    [Sym("xy"), r2(b[0]), r2(b[1])],
                ],
                [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]],
                [Sym("uuid"), uid()],
            ]
        )

    def add_junction(self, pt):
        self.t.append(
            [
                Sym("junction"),
                [Sym("at"), r2(pt[0]), r2(pt[1])],
                [Sym("diameter"), 0],
                [Sym("color"), 0, 0, 0, 0],
                [Sym("uuid"), uid()],
            ]
        )

    def add_noconnect(self, pt):
        self.t.append(
            [Sym("no_connect"), [Sym("at"), r2(pt[0]), r2(pt[1])], [Sym("uuid"), uid()]]
        )

    def add_label(self, text, pt, d, glob=False):
        """Label at pt for a stub going in direction d (away from the pin)."""
        ang = {(-1, 0): 180, (1, 0): 0, (0, -1): 90, (0, 1): 270}[d]
        if glob:
            just = "right" if ang in (180, 270) else "left"
            self.t.append(
                [
                    Sym("global_label"),
                    text,
                    [Sym("shape"), Sym("passive")],
                    [Sym("at"), r2(pt[0]), r2(pt[1]), ang],
                    [Sym("fields_autoplaced"), Sym("yes")],
                    [Sym("effects"), font(), [Sym("justify"), Sym(just)]],
                    [Sym("uuid"), uid()],
                    [
                        Sym("property"),
                        "Intersheetrefs",
                        "${INTERSHEET_REFS}",
                        [Sym("at"), r2(pt[0]), r2(pt[1]), 0],
                        [Sym("hide"), Sym("yes")],
                        [Sym("show_name"), Sym("no")],
                        [Sym("do_not_autoplace"), Sym("no")],
                        [Sym("effects"), font(), [Sym("justify"), Sym(just)]],
                    ],
                ]
            )
        else:
            just = "right" if ang in (180, 270) else "left"
            self.t.append(
                [
                    Sym("label"),
                    text,
                    [Sym("at"), r2(pt[0]), r2(pt[1]), ang],
                    [
                        Sym("effects"),
                        font(),
                        [Sym("justify"), Sym(just), Sym("bottom")],
                    ],
                    [Sym("uuid"), uid()],
                ]
            )

    def add_text(self, text, x, y, size=1.8, bold=True):
        self.t.append(
            [
                Sym("text"),
                text,
                [Sym("exclude_from_sim"), Sym("no")],
                [Sym("at"), r2(x), r2(y), 0],
                [
                    Sym("effects"),
                    font(size, bold),
                    [Sym("justify"), Sym("left"), Sym("bottom")],
                ],
                [Sym("uuid"), uid()],
            ]
        )

    def add_block(self, title, x0, y0, x1, y1):
        self.t.append(
            [
                Sym("rectangle"),
                [Sym("start"), x0, y0],
                [Sym("end"), x1, y1],
                [
                    Sym("stroke"),
                    [Sym("width"), 0.254],
                    [Sym("type"), Sym("dash")],
                    [Sym("color"), 120, 120, 120, 1],
                ],
                [Sym("fill"), [Sym("type"), Sym("none")]],
                [Sym("uuid"), uid()],
            ]
        )
        self.add_text(title, x0 + 1.27, y0 + 3.3)

    def connect(self, lib, sym, nets, stub=2.54, glob=(), power=("GND",), stubs=None):
        """nets: {pin_num: net | None (no-connect) | '' (leave)}. Adds stub + label per pin."""
        pos = self.pin_positions(sym)
        for num, net in nets.items():
            pt, d, p = pos[num]
            if net is None:
                self.add_noconnect(pt)
                continue
            if net == "":
                continue
            stub_n = (stubs or {}).get(num, stub)
            end = (pt[0] + d[0] * stub_n, pt[1] + d[1] * stub_n)
            if net in power:
                end = (pt[0] + d[0] * stub, pt[1] + d[1] * stub)
                self.add_wire(pt, end)
                rot = {(0, 1): 0, (0, -1): 180, (-1, 0): 270, (1, 0): 90}[d]
                self.add_power(lib, net, end[0], end[1], rot)
                continue
            self.add_wire(pt, end)
            self.add_label(net, end, d, glob=net in glob)

    def global_label_at(self, text, pt, d):
        self.add_label(text, pt, d, glob=True)

    def wire_pins(self, a, b, label=None, glob=False, via="h"):
        """Orthogonal wire between two (ref, pin) pins; optional label on the first segment."""
        pa = self.pin_positions(self.symbol(a[0]))[a[1]][0]
        pb = self.pin_positions(self.symbol(b[0]))[b[1]][0]
        mid = (pb[0], pa[1]) if via == "h" else (pa[0], pb[1])
        self.add_wire(pa, mid)
        self.add_wire(mid, pb)
        if label:
            seg_end = mid if key(mid) != key(pa) else pb
            lx = (
                pa[0] + (seg_end[0] - pa[0]) / 2
                if abs(seg_end[0] - pa[0]) > 0.01
                else pa[0]
            )
            ly = (
                pa[1] + (seg_end[1] - pa[1]) / 2
                if abs(seg_end[1] - pa[1]) > 0.01
                else pa[1]
            )
            lx, ly = round(lx / 1.27) * 1.27, round(ly / 1.27) * 1.27
            if glob:
                self.add_label(label, (lx, ly), (1, 0), glob=True)
            else:
                self.t.append(
                    [
                        Sym("label"),
                        label,
                        [Sym("at"), r2(lx), r2(ly), 0],
                        [
                            Sym("effects"),
                            font(),
                            [Sym("justify"), Sym("left"), Sym("bottom")],
                        ],
                        [Sym("uuid"), uid()],
                    ]
                )

    def save(self):
        open(self.path, "w", encoding="utf8", newline="\n").write(
            sexpr.dump(self.t) + "\n"
        )


def body_bbox(symdef):
    """Screen-frame bbox of the symbol body graphics (pins excluded)."""
    xs, ys = [], []
    for sub in findall(symdef, "symbol"):
        for g in sub:
            if not isinstance(g, list):
                continue
            if g[0] == "rectangle":
                for k in ("start", "end"):
                    v = find(g, k)
                    xs.append(float(v[1]))
                    ys.append(-float(v[2]))
            elif g[0] in ("polyline", "bezier"):
                for v in findall(find(g, "pts"), "xy"):
                    xs.append(float(v[1]))
                    ys.append(-float(v[2]))
            elif g[0] == "circle":
                c, r = find(g, "center"), float(find(g, "radius")[1])
                xs += [float(c[1]) - r, float(c[1]) + r]
                ys += [-float(c[2]) - r, -float(c[2]) + r]
            elif g[0] == "arc":
                for k in ("start", "mid", "end"):
                    v = find(g, k)
                    xs.append(float(v[1]))
                    ys.append(-float(v[2]))
    if not xs:
        return (-1.27, -1.27, 1.27, 1.27)
    return (min(xs), min(ys), max(xs), max(ys))


def on_segment(pt, a, b):
    (x, y), (ax, ay), (bx, by) = pt, a, b
    if key(a) == pt or key(b) == pt:
        return False
    if abs(ax - bx) < 0.01 and abs(x - ax) < 0.01:
        return min(ay, by) < y < max(ay, by)
    if abs(ay - by) < 0.01 and abs(y - ay) < 0.01:
        return min(ax, bx) < x < max(ax, bx)
    return False


# ---------------------------------------------------------------- symbol builder
def box_symbol(
    name,
    left=(),
    right=(),
    top=(),
    bottom=(),
    ref="U",
    width=None,
    pin_len=2.54,
    extra_text=None,
    hidden_stack=None,
):
    """Rectangle symbol. Each side: list of (num, name) top-to-bottom / left-to-right.
    Use (None, None) for a gap. hidden_stack: {num: num_of_visible_pin} stacked pins."""
    hidden_stack = hidden_stack or {}
    pitch = 2.54
    nl, nr = len(left), len(right)
    rows = max(nl, nr, 1)
    h = (rows + 1) * pitch
    maxname = max([len(n or "") for _, n in list(left) + list(right)] + [2])
    if width is None:
        width = max(
            2 * maxname * 1.0 + 6, (max(len(top), len(bottom)) + 1) * pitch, 10.16
        )
        width = math.ceil(width / (2 * pitch)) * 2 * pitch
    hw, hh = width / 2, math.ceil(h / 2 / pitch) * pitch
    pins = []

    def pin(num, nm, x, y, a):
        pins.append(
            [
                Sym("pin"),
                Sym("passive"),
                Sym("line"),
                [Sym("at"), r2(x), r2(y), a],
                [Sym("length"), pin_len],
            ]
            + ([[Sym("hide"), Sym("yes")]] if num in hidden_stack else [])
            + [
                [Sym("name"), nm, [Sym("effects"), font()]],
                [Sym("number"), num, [Sym("effects"), font()]],
            ]
        )

    top_y = hh - pitch
    for i, (num, nm) in enumerate(left):
        if num:
            pin(num, nm, -hw - pin_len, top_y - i * pitch, 0)
    for i, (num, nm) in enumerate(right):
        if num:
            pin(num, nm, hw + pin_len, top_y - i * pitch, 180)
    for i, (num, nm) in enumerate(top):
        if num:
            pin(num, nm, -((len(top) - 1) * pitch) / 2 + i * pitch, hh + pin_len, 270)
    for i, (num, nm) in enumerate(bottom):
        if num:
            pin(
                num, nm, -((len(bottom) - 1) * pitch) / 2 + i * pitch, -hh - pin_len, 90
            )
    # stacked hidden pins: copies of the visible partner at the same spot
    for hnum, vnum in hidden_stack.items():
        vis = [q for q in pins if q[-1][1] == vnum][0]
        cp = sexpr.parse(sexpr.dump(vis))
        cp[-1][1] = hnum
        cp.insert(5, [Sym("hide"), Sym("yes")])
        pins.append(cp)

    def prop(n, v, y, hide=False):
        p = [Sym("property"), n, v, [Sym("at"), 0, r2(y), 0]]
        if hide:
            p.append([Sym("hide"), Sym("yes")])
        p.append([Sym("effects"), font()])
        return p

    body = [
        Sym("symbol"),
        name + "_0_1",
        [
            Sym("rectangle"),
            [Sym("start"), r2(-hw), r2(hh)],
            [Sym("end"), r2(hw), r2(-hh)],
            [Sym("stroke"), [Sym("width"), 0.254], [Sym("type"), Sym("default")]],
            [Sym("fill"), [Sym("type"), Sym("background")]],
        ],
    ]
    if extra_text:
        body.append(
            [Sym("text"), extra_text, [Sym("at"), 0, 0, 0], [Sym("effects"), font()]]
        )
    return [
        Sym("symbol"),
        name,
        [Sym("pin_names"), [Sym("offset"), 1.016]],
        [Sym("exclude_from_sim"), Sym("no")],
        [Sym("in_bom"), Sym("yes")],
        [Sym("on_board"), Sym("yes")],
        prop("Reference", ref, hh + 1.27),
        prop("Value", name, -hh - 1.27),
        prop("Footprint", "", 0, True),
        prop("Datasheet", "", 0, True),
        prop("Description", "", 0, True),
        body,
        [Sym("symbol"), name + "_1_1"] + pins,
    ]
