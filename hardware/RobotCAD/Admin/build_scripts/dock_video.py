"""RoamView charging dock (RV-600): presentation video of how docking works (cairo -> ffmpeg).

All geometry comes from RV_globals.txt and build_600_dock.py, and the contact mechanics (carrier travel, pin stroke,
contact force) from dock_tolerance.py, so the animation shows the design as built in CAD. Needs pycairo and Pillow (the
ffmpeg comes with imageio-ffmpeg); run it with the Admin\\.venv Python, or through rebuild.py:

    python dock_video.py                      # all scenes -> Simulation/Docking/RV-600_Docking_Presentation.mp4
    python dock_video.py s5 4.0 still.png     # one still: scene, time (s), output
"""
import math
import os
import subprocess
import sys
import tempfile

import cairo

sys.path.insert(0, os.path.dirname(__file__))
import build_600_dock as D  # noqa: E402
from rvbuild.video import Chunk, encoder_args, encoder_name, ffmpeg_exe  # noqa: E402
import dock_tolerance as TOL  # noqa: E402

G, X = D.G, D.X()
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "Simulation", "Docking")
RENDERS = os.path.join(os.path.dirname(ROOT), "Docking")
W, H, FPS = 1920, 1080, 30
FONT, MONO = "Segoe UI", "Consolas"

# ---------------------------------------------------------------- design numbers
ZC, DZ = G["CONTACT_Z"], G["CONTACT_DZ"]
POLES = (ZC + DZ, ZC - DZ)                      # + over -
PAD_X = G["CONTACT_X"]                          # pad face, docked
BRK_X0 = G["RAIL_X"] + G["PROFILE"] / 2 + G["SKIN_T"]
BUMP_X0 = G["BODY_L"] / 2 + G["BUMPER_GAP"]
BUMP_X1 = BUMP_X0 + G["BUMPER_T"]
SENSOR_X = X["house"] + 1.5
ON_GAP, OFF_GAP = 18.0, 19.0                    # magnet sensor thresholds (mm), from dock_tolerance
LENS = (G["LENS_X"], G["LENS_Z"])
TAG_S, TAG_Z = G["DOCK_TAG_SIZE"], G["DOCK_TAG_Z"]
F_MONO = 640 / math.tan(math.radians(63.5))     # OAK-D Pro W mono focal length, px (1280 px over 127 deg)


def mag_gap(dx):
    return SENSOR_X - (PAD_X - G["PAD_T"] + dx)


def contact(dx, dy=0.0, yaw=0.0):
    """Carrier face, pin compression and pole force for a robot advance dx (mm) from the nominal docked pose."""
    st = TOL.pole_state(dx, dy, yaw)
    if st is None:
        return dict(car=X["car_free"], s=0.0, comp=0.0, f=0.0, touch=False)
    return dict(st, touch=True)


# ---------------------------------------------------------------- colours
def hx(s, a=1.0):
    s = s.lstrip("#")
    return (int(s[0:2], 16) / 255, int(s[2:4], 16) / 255, int(s[4:6], 16) / 255, a)


C = dict(bg=hx("F4F3EF"), ink=hx("1C2230"), mute=hx("5D6573"), faint=hx("A7ACB4"), grid=hx("E4E2DC"),
         body=hx("C3CCD6"), body_dk=hx("56657A"), tyre=hx("2E3239"), hub=hx("8E969F"), skin=hx("3B4757"),
         petg=hx("E9E6DF"), petg_dk=hx("38404A"), carrier=hx("D95C1E"), brass=hx("D8A53F"), brass_dk=hx("8C6A12"),
         pin=hx("C9A12F"), pcb=hx("1F7A3A"), alu=hx("B5BCC3"), alu_dk=hx("7C858E"), magnet=hx("8A4FC2"),
         live=hx("E0482B"), data=hx("2A6FD6"), ok=hx("2E9E57"), amber=hx("F0A01E"), bumper=hx("D4571A"),
         tag=hx("111111"), white=hx("FFFFFF"), floor=hx("D9D6CE"), wall=hx("E9E6DF"), rack=hx("C8CDD3"),
         scan=hx("E0482B", 0.75), panel=hx("FFFFFF", 0.95), estop=hx("D7372B"))


# ---------------------------------------------------------------- timing
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def seg(t, t0, t1):
    return clamp((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)


def lerp(a, b, u):
    return a + (b - a) * u


# ---------------------------------------------------------------- drawing helpers
def setc(cr, col, a=1.0):
    cr.set_source_rgba(col[0], col[1], col[2], col[3] * a)


def font(cr, size, bold=False, mono=False):
    cr.select_font_face(MONO if mono else FONT, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)


def text(cr, x, y, s, size=20, col=C["ink"], bold=False, mono=False, align="l", a=1.0):
    font(cr, size, bold, mono)
    ext = cr.text_extents(s)
    if align == "c":
        x -= ext.x_advance / 2
    elif align == "r":
        x -= ext.x_advance
    setc(cr, col, a)
    cr.move_to(x, y)
    cr.show_text(s)
    return ext.x_advance


def tw(cr, s, size, bold=False, mono=False):
    font(cr, size, bold, mono)
    return cr.text_extents(s).x_advance


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def fill_stroke(cr, fill, stroke, lw, a, dash):
    if fill is not None:
        setc(cr, fill, a)
        cr.fill_preserve() if stroke is not None else cr.fill()
    if stroke is not None:
        setc(cr, stroke, a)
        cr.set_line_width(lw)
        cr.set_dash(dash or [])
        cr.stroke()
        cr.set_dash([])
    cr.new_path()


def box(cr, x, y, w, h, fill, stroke=None, lw=1.5, r=8, a=1.0, dash=None):
    rrect(cr, x, y, w, h, r)
    fill_stroke(cr, fill, stroke, lw, a, dash)


def line(cr, pts, col, lw=2, a=1.0, dash=None):
    setc(cr, col, a)
    cr.set_line_width(lw)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_dash(dash or [])
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.stroke()
    cr.set_dash([])


def poly(cr, pts, fill=None, stroke=None, lw=1.5, a=1.0, dash=None):
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.close_path()
    fill_stroke(cr, fill, stroke, lw, a, dash)


def circle(cr, x, y, r, fill=None, stroke=None, lw=1.5, a=1.0):
    cr.new_sub_path()
    cr.arc(x, y, r, 0, 2 * math.pi)
    fill_stroke(cr, fill, stroke, lw, a, None)


def arrow(cr, p0, p1, col, lw=2.5, a=1.0, head=12, dash=None):
    line(cr, [p0, p1], col, lw, a, dash)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    poly(cr, [p1, (p1[0] - head * math.cos(ang - 0.4), p1[1] - head * math.sin(ang - 0.4)),
              (p1[0] - head * math.cos(ang + 0.4), p1[1] - head * math.sin(ang + 0.4))], fill=col, a=a)


def zigzag(cr, p0, p1, w, col, lw=2, coils=7, a=1.0):
    (x0, y0), (x1, y1) = p0, p1
    n = coils * 2
    pts = [p0]
    for i in range(1, n):
        u = i / n
        pts.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + (w / 2 if i % 2 else -w / 2)))
    pts.append(p1)
    line(cr, pts, col, lw, a)


TAG = ["11111111", "10010011", "11011001", "10100101", "11001011", "10110001", "10011101", "11111111"]


def apriltag(cr, x, y, s, a=1.0):
    q = s / 8
    box(cr, x - q, y - q, s + 2 * q, s + 2 * q, C["white"], None, r=0, a=a)
    for i, row in enumerate(TAG):
        for j, ch in enumerate(row):
            if ch == "1":
                setc(cr, C["tag"], a)
                cr.rectangle(x + j * q, y + i * q, q + 0.4, q + 0.4)
                cr.fill()


KIND = {"robot": C["body_dk"], "dock": C["carrier"], "sw": C["data"], "live": C["live"]}


def label(cr, anchor, at, title, sub=None, kind="robot", a=1.0, size=19, align="l"):
    if a <= 0:
        return
    col = KIND[kind]
    bw = max(tw(cr, title, size, bold=True), tw(cr, sub, size - 4) if sub else 0) + 26
    bh = 30 if not sub else 52
    bx = at[0] - (bw if align == "r" else 0)
    by = at[1]
    ex, ey = clamp(anchor[0], bx, bx + bw), clamp(anchor[1], by, by + bh)
    line(cr, [anchor, (ex, ey)], col, 1.6, a)
    circle(cr, anchor[0], anchor[1], 4.5, fill=col, a=a)
    circle(cr, anchor[0], anchor[1], 4.5, stroke=C["white"], lw=1.5, a=a)
    box(cr, bx, by, bw, bh, C["panel"], col, 1.6, r=7, a=a)
    setc(cr, col, a)
    cr.rectangle(bx, by + 6, 4, bh - 12)
    cr.fill()
    text(cr, bx + 14, by + 21, title, size, C["ink"], bold=True, a=a)
    if sub:
        text(cr, bx + 14, by + 43, sub, size - 4, C["mute"], a=a)


def header(cr, num, title, sub, a=1.0):
    x = 56
    if num:
        box(cr, 56, 38, 54, 54, C["ink"], None, r=12, a=a)
        text(cr, 83, 76, str(num), 30, C["white"], bold=True, align="c", a=a)
        x = 128
    text(cr, x, 74, title, 40, C["ink"], bold=True, a=a)
    if sub:
        text(cr, x, 110, sub, 22, C["mute"], a=a)


def footer(cr, s="RoamView RV-600 charging dock. Geometry from RV_globals.txt and build_600_dock.py; contact mechanics "
                  "from dock_tolerance.py (Dec 2026)."):
    text(cr, 56, H - 26, s, 15, C["faint"])


def legend(cr, x, y, a=1.0):
    cx = x
    for k, s in (("robot", "On the robot"), ("dock", "On the dock"), ("sw", "Software / sensing"),
                 ("live", "Live 12.6 V")):
        box(cr, cx, y - 14, 18, 18, KIND[k], None, r=4, a=a)
        cx += 26 + text(cr, cx + 26, y, s, 17, C["mute"], a=a) + 26


def caption(cr, s, a=1.0, y=H - 92):
    if a <= 0 or not s:
        return
    w = tw(cr, s, 26, bold=True) + 56
    box(cr, (W - w) / 2, y - 38, w, 56, C["ink"], None, r=14, a=0.92 * a)
    text(cr, W / 2, y - 1, s, 26, C["white"], bold=True, align="c", a=a)


def readout(cr, x, y, w, rows, title="Status", a=1.0):
    h = 56 + 34 * len(rows)
    box(cr, x, y, w, h, C["ink"], None, r=14, a=0.93 * a)
    text(cr, x + 22, y + 36, title.upper(), 16, C["faint"], bold=True, a=a)
    for i, (k, v, col) in enumerate(rows):
        yy = y + 72 + 34 * i
        text(cr, x + 22, yy, k, 18, C["faint"], mono=True, a=a)
        text(cr, x + w - 22, yy, v, 18, col or C["white"], mono=True, bold=True, align="r", a=a)


def steps_panel(cr, x, y, w, steps, active, a=1.0, title="Sequence"):
    h = 60 + 46 * len(steps)
    box(cr, x, y, w, h, C["white"], C["grid"], 1.5, r=14, a=a)
    text(cr, x + 22, y + 36, title.upper(), 16, C["faint"], bold=True, a=a)
    for i, s in enumerate(steps):
        yy = y + 76 + 46 * i
        done, now = i < active, i == active
        col = C["ok"] if done else (C["data"] if now else C["faint"])
        circle(cr, x + 34, yy - 7, 12, fill=col if (done or now) else None, stroke=col, lw=2, a=a)
        text(cr, x + 34, yy - 1, str(i + 1), 15, C["white"] if (done or now) else col, bold=True, align="c", a=a)
        text(cr, x + 58, yy, s, 19, C["ink"] if (done or now) else C["mute"], bold=now, a=a)


class View:
    """world mm (x right, z up) -> px."""

    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s

    def p(self, x, z):
        return (self.ox + self.s * x, self.oy - self.s * z)

    def rect(self, cr, x0, z0, x1, z1, fill=None, stroke=None, lw=1.2, a=1.0, dash=None):
        poly(cr, [self.p(x0, z0), self.p(x1, z0), self.p(x1, z1), self.p(x0, z1)], fill, stroke, lw, a, dash)

    def circle(self, cr, x, z, r, fill=None, stroke=None, lw=1.2, a=1.0):
        circle(cr, *self.p(x, z), r * self.s, fill, stroke, lw, a)


def bg(cr):
    setc(cr, C["bg"])
    cr.paint()


# ---------------------------------------------------------------- side view: robot and dock (centreline section)
def draw_robot_side(cr, V, dx=0.0, a=1.0, live=False, bump_push=0.0, nose_only=False):
    """Robot at advance dx from the nominal docked pose. bump_push = bumper pushed back (mm, <= BUMPER_GAP)."""
    def R(x0, z0, x1, z1, fill, stroke=C["body_dk"], lw=1.2, al=1.0, dash=None):
        V.rect(cr, x0 + dx, z0, x1 + dx, z1, fill, stroke, lw, a * al, dash)
    if not nose_only:
        for sx in (1, -1):                                         # casters (trailing behind the swivel)
            wx = sx * G["CASTER_X"] - G["CASTER_TRAIL"]
            V.circle(cr, wx + dx, G["CASTER_D"] / 2, G["CASTER_D"] / 2, fill=C["tyre"], a=a)
            V.circle(cr, wx + dx, G["CASTER_D"] / 2, 8, fill=C["hub"], a=a)
        R(-210, 35, 210, 180, C["body"])
        V.circle(cr, dx, G["AXLE_Z"], G["WHEEL_D"] / 2, fill=C["tyre"], a=a)
        V.circle(cr, dx, G["AXLE_Z"], 40, fill=C["hub"], a=a)
        R(-210, 176, 210, 180, C["body_dk"])
        R(-50, 180, -30, 400, hx("C3C8CE"))                          # tower post
        R(100, 180, 120, 233, hx("C3C8CE"))                          # lidar pedestal
        R(91, 233, 129, 262, C["skin"], None)                        # lidar
        R(-114, 180, -86, 217, C["estop"], None)
        poly(cr, [V.p(-110 + dx, 400), V.p(12 + dx, 400), V.p(12 + dx, 525), V.p(-20 + dx, 525),
                  V.p(-110 + dx, 460)], C["body"], C["body_dk"], 1.2, a)
        R(20, 436, 46, 465, C["skin"], None)                         # OAK
        V.circle(cr, LENS[0] + dx, LENS[1], 4, fill=hx("6FA8DC"), a=a)
    else:
        R(150, 35, 208, 180, C["body"])
        R(188, 71.5, 208, 91.5, C["alu"], C["alu_dk"])               # MidCross 2020 (section)
        R(188, 36.5, 208, 56.5, C["alu"], C["alu_dk"])               # bottom ring
    R(208, 36.5, 210, 178, C["skin"], None)                          # front skin
    # bumper: on the centreline the section only cuts its strips above and below the pad window
    bx = -bump_push
    for z0, z1 in ((40, 45), (125, 130)):
        R(BUMP_X0 + bx, z0, BUMP_X1 + bx, z1, C["bumper"], None)
    R(BUMP_X0 + bx, 45, BUMP_X1 + bx, 125, C["bumper"], None, al=0.25)   # bumper beyond the section
    # pad bracket, pads, magnet
    R(BRK_X0, ZC - 38, PAD_X - G["PAD_T"], ZC + 38, C["petg"], C["body_dk"])
    for z in POLES:
        R(PAD_X - G["PAD_T"], z - G["PAD_H"] / 2, PAD_X, z + G["PAD_H"] / 2, C["live"] if live else C["brass"],
          C["brass_dk"], 0.8)
    R(PAD_X - G["PAD_T"] - 5.2, ZC - 5, PAD_X - G["PAD_T"], ZC + 5, C["magnet"], None)
    # pad wires to the bay
    col = C["live"] if live else C["body_dk"]
    for z in POLES:
        line(cr, [V.p(BRK_X0 + 8 + dx, z - 6), V.p(BRK_X0 + 2 + dx, z - 6), V.p(BRK_X0 + 2 + dx, 66.5),
                  V.p(BRK_X0 - 30 + dx, 66.5)], col, max(1.0, 0.25 * V.s), a, dash=[5, 3])


def draw_dock_side(cr, V, dx_robot=0.0, live=False, a=1.0, sensor_on=False, poles=None, upright=True):
    def R(x0, z0, x1, z1, fill, stroke=C["alu_dk"], lw=1.2, al=1.0, dash=None):
        V.rect(cr, x0, z0, x1, z1, fill, stroke, lw, a * al, dash)
    h, cv = X["house"], X["cover"]
    R(h, 0, D.PLATE_X1, D.PLATE_T, C["alu"])
    if upright:
        R(X["upright"], D.PLATE_T, X["upright"] + D.UP_T, D.UP_TOP, C["alu"])
        R(X["upright"], D.PLATE_T, X["upright"] + D.UP_FLANGE, D.PLATE_T + D.UP_T, C["alu"])
        R(X["tag"], TAG_Z - TAG_S / 2, X["upright"], TAG_Z + TAG_S / 2, C["tag"], None)
    # housing section: walls solid, chambers / bay / sensor pocket hollow
    top = D.PLATE_T + D.HOUS_H
    R(h, D.PLATE_T, cv, top, C["petg_dk"], None, al=0.9)
    for z in POLES:
        R(h, z - D.CAR_H / 2 - D.CLR, h + D.LIP, z + D.CAR_H / 2 + D.CLR, hx("D7DADF"), None)
        R(h + D.LIP, z - D.FLG_H / 2 - D.CLR, cv, z + D.FLG_H / 2 + D.CLR, hx("D7DADF"), None)
    R(h + D.LIP, D.PLATE_T + 3, cv, D.PLATE_T + D.BAY_Z1, hx("E4E7EA"), None)
    R(SENSOR_X, ZC - 2.5, cv, ZC + 2.5, hx("D7DADF"), None)
    R(SENSOR_X, ZC - 2.5, SENSOR_X + 6, ZC + 2.5, C["ok"] if sensor_on else C["data"], None)     # sensor
    R(h + D.LIP + 8, D.PLATE_T + 8, h + D.LIP + 40, D.PLATE_T + 11, C["pcb"], None)               # dock board
    V.circle(cr, h + 1, D.PLATE_T + 25, 2.6, fill=C["ok"], a=a)                                    # power LED
    R(cv, D.PLATE_T, cv + 3, top, C["petg_dk"], None)
    # poles: carrier, PCB, pins, spring
    poles = poles or [contact(dx_robot)] * 2
    for z, st in zip(POLES, poles):
        c = st["car"]
        R(c, z - D.CAR_H / 2, c + D.CAR_L1, z + D.CAR_H / 2, C["carrier"], hx("8C3A10"))
        R(c + D.CAR_L1, z - D.FLG_H / 2, c + D.CAR_L1 + D.FLG_L, z + D.FLG_H / 2, C["carrier"], hx("8C3A10"))
        R(c, z - D.PCB_H / 2, c + D.PCB_T, z + D.PCB_H / 2, C["pcb"], None)
        L = D.PIN_FREE - st["s"]
        for pz in (z + D.PIN_DZ, z - D.PIN_DZ):
            ball = C["live"] if live else C["pin"]
            V.circle(cr, c - L + D.PIN_D / 2, pz, D.PIN_D / 2, fill=ball, stroke=hx("8C6A12"), lw=0.8, a=a)
            R(c - 0.76, pz - D.PIN_LAND / 2, c, pz + D.PIN_LAND / 2, C["pin"], hx("8C6A12"), 0.8)       # flange
            R(c - D.PIN_MIN, pz - D.PIN_BARREL / 2, c - 0.76, pz + D.PIN_BARREL / 2, C["pin"], hx("8C6A12"), 0.8)
        zigzag(cr, V.p(c + D.CAR_L1 + D.FLG_L, z), V.p(cv, z), 9 * V.s, hx("8E969F"), max(1.2, 0.3 * V.s), 7, a)
        col = C["live"] if live else C["body_dk"]
        line(cr, [V.p(c + D.CAR_L1 + D.FLG_L, z + 1.5), V.p(cv - 2, z + 1.5), V.p(cv - 2, 40)], col,
             max(1.0, 0.22 * V.s), a, dash=[5, 3])


def draw_floor(cr, V, x0, x1):
    poly(cr, [V.p(x0, 0), V.p(x1, 0), V.p(x1, -40), V.p(x0, -40)], fill=C["floor"])
    line(cr, [V.p(x0, 0), V.p(x1, 0)], C["mute"], 2)


# ---------------------------------------------------------------- top view
class TopView:
    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s

    def p(self, x, y):
        return (self.ox + self.s * x, self.oy - self.s * y)


def rot(x, y, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return x * c - y * s, x * s + y * c


def draw_robot_top(cr, T, x, y, yaw, a=1.0, fov=0.0, fov_len=1200, live=False):
    def P(px, py):
        rx, ry = rot(px, py, yaw)
        return T.p(x + rx, y + ry)

    def RECT(x0, y0, x1, y1, fill, stroke=C["body_dk"], lw=1.2, dash=None):
        poly(cr, [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], fill, stroke, lw, a, dash)
    if fov > 0:
        pts = [P(LENS[0], 0)] + [P(LENS[0] + fov_len * math.cos(math.radians(-63.5 + 127 * k / 40)),
                                    fov_len * math.sin(math.radians(-63.5 + 127 * k / 40))) for k in range(41)]
        poly(cr, pts, fill=hx("6FA8DC", 0.15), stroke=hx("6FA8DC", 0.6), lw=1.2, a=fov * a)
    RECT(-210, -170, 210, 170, C["body"])
    RECT(BUMP_X0, -162, BUMP_X1, 162, C["bumper"], None)
    RECT(BRK_X0, -33, PAD_X, 33, C["live"] if live else C["brass"], C["brass_dk"])
    for sy in (1, -1):
        RECT(-72, sy * 182.5 - 26, 72, sy * 182.5 + 26, C["tyre"], None)
    RECT(-110, -105, 12, 105, hx("CCD5DF"))
    RECT(20, -48.5, 46, 48.5, C["skin"], None)
    circle(cr, *P(110, 0), 19 * T.s, fill=C["skin"], a=a)
    arrow(cr, P(-60, 0), P(160, 0), C["body_dk"], 2.4, a, head=10)


def draw_dock_top(cr, T, a=1.0, live=False):
    def R(x0, y0, x1, y1, fill, stroke=C["alu_dk"], lw=1.2):
        poly(cr, [T.p(x0, y0), T.p(x1, y0), T.p(x1, y1), T.p(x0, y1)], fill, stroke, lw, a)
    R(X["house"], -D.PLATE_W2, D.PLATE_X1, D.PLATE_W2, C["alu"])
    R(X["upright"], -D.UP_W2, X["upright"] + D.UP_FLANGE, D.UP_W2, hx("A9B0B8"))
    R(X["house"], -D.HOUS_W2, X["cover"] + 3, D.HOUS_W2, C["petg_dk"])
    R(X["car_nom"], -D.CAR_W / 2, X["house"], D.CAR_W / 2, C["live"] if live else C["carrier"])
    line(cr, [T.p(X["tag"], -TAG_S / 2), T.p(X["tag"], TAG_S / 2)], C["tag"], max(3, 4 * T.s), a)


# ================================================================ scenes
def s0(cr, t):
    """Title with the CAD render."""
    bg(cr)
    a = ease(seg(t, 0.2, 1.2))
    img = cad_image("RV-190_docked.png")
    if img:
        sc = 1.75 + 0.08 * seg(t, 0, 7)
        cr.save()
        cr.translate(1250, 560)
        cr.scale(sc, sc)
        cr.set_source_surface(img, -img.get_width() / 2, -img.get_height() / 2)
        cr.paint_with_alpha(a)
        cr.restore()
    text(cr, 96, 330, "RoamView", 40, C["mute"], bold=True, a=a)
    text(cr, 96, 410, "Charging dock RV-600", 72, C["ink"], bold=True, a=a)
    b = ease(seg(t, 1.0, 2.0))
    for i, s in enumerate(["Front-facing contacts, + over -, through the bumper",
                           "Two sprung pole carriers with rolling-ball pins",
                           "Power switched on only when the robot's magnet is seen",
                           "Mascot 3546 charger: 12.6 V, 2.2 A, about 3 h"]):
        c = ease(seg(t, 1.0 + 0.35 * i, 1.6 + 0.35 * i))
        box(cr, 96, 470 + 62 * i, 10, 34, C["carrier"], None, r=3, a=c)
        text(cr, 124, 496 + 62 * i, s, 28, C["ink"], a=c)
    text(cr, 96, 790, "How the robot approaches, meets the contacts and starts to charge", 24, C["mute"], a=b)
    footer(cr)


def s1(cr, t):
    """All parts, side section on the centreline, docked."""
    bg(cr)
    V = View(700, 960, 1.35)
    draw_floor(cr, V, -360, 880)
    draw_dock_side(cr, V, 0.0)
    draw_robot_side(cr, V, 0.0)
    line(cr, [V.p(*LENS), V.p(X["tag"], TAG_Z)], C["data"], 2, 0.8 * ease(seg(t, 4.4, 5.0)), dash=[8, 6])
    # charger and wall outlet
    V.rect(cr, 420, 0, 510, 45, hx("2F3540"), None)
    line(cr, [V.p(420, 20), V.p(X["cover"] + 3, 20)], C["mute"], 2)
    line(cr, [V.p(510, 30), V.p(560, 30), V.p(560, 300)], C["mute"], 2)
    V.rect(cr, 548, 300, 572, 340, C["white"], C["alu_dk"], 1.2)
    header(cr, None, "The docking system, docked", "Section on the robot's centreline. Robot and dock to the same scale, "
           "dimensions in mm from RV_globals.txt.", a=ease(seg(t, 0, 0.8)))
    L = [(0.8, LENS, (60, 200), "OAK-D Pro W", "reads the AprilTag pose", "robot"),
         (1.2, (110, 250), (60, 290), "LiDAR", "localizes to the staging pose", "robot"),
         (1.6, (BRK_X0 + 8, ZC + 30), (60, 380), "RV-306 pad bracket", "bolted to the frame, through the bumper", "robot"),
         (2.0, (PAD_X, POLES[0] + 10), (60, 470), "RV-435 brass pads", "+ on top, - below, 66 x 34 mm", "robot"),
         (2.4, (PAD_X - 3, ZC), (60, 560), "Bar magnet 30 x 10 x 5", "tells the dock the robot is there", "robot"),
         (2.8, (BUMP_X1, 127), (60, 650), "Bumper + bump switches", "the over-travel stop", "robot"),
         (3.4, (X["car_nom"] + 18, POLES[0] + 14), (1030, 360), "RV-603 sprung carriers",
          f"{G['DOCK_TRAVEL']:g} mm travel, one per pole",
          "dock"),
         (3.8, (X["car_nom"] - 4, POLES[1] - 6), (1030, 450), "Mill-Max 0845 pins", "2 per pole, rolling ball tip", "dock"),
         (4.2, (SENSOR_X + 3, ZC), (1030, 540), "Magnet sensor", "gates the contact power", "sw"),
         (4.6, (X["tag"], TAG_Z + 40), (1030, 160), "AprilTag 36h11, 150 mm", "400 mm up on the RV-604 upright", "dock"),
         (5.0, (X["house"] + 30, 20), (1030, 630), "RV-602 housing", "electronics bay, LEDs, bumper stop", "dock"),
         (5.4, (330, 2), (1030, 720), "RV-601 base plate", "screwed or taped to the floor", "dock"),
         (5.8, (465, 45), (1350, 820), "Mascot 3546 charger", "12.6 V 2.2 A CC/CV, UL", "dock")]
    for t0, aw, at, ti, sub, kind in L:
        if at[0] > 1000:
            at = (at[0] + 110, at[1])
        label(cr, V.p(*aw), at, ti, sub, kind, ease(seg(t, t0, t0 + 0.5)))
    legend(cr, 1180, 150, a=ease(seg(t, 0.3, 1.0)))
    footer(cr)


_IMG = {}


def cad_image(name):
    """SolidWorks render from hardware/Docking, cropped to its content (cached as a cairo surface)."""
    if name in _IMG:
        return _IMG[name]
    path = os.path.join(RENDERS, name)
    if not os.path.exists(path):
        _IMG[name] = None
        return None
    from PIL import Image, ImageChops
    im = Image.open(path).convert("RGB")
    bgc = Image.new("RGB", im.size, im.getpixel((5, 5)))
    diff = ImageChops.difference(im, bgc).convert("L").point(lambda v: 255 if v > 40 else 0)
    bb = diff.getbbox() or (0, 0, *im.size)
    im = im.crop((max(0, bb[0] - 20), max(0, bb[1] - 20), min(im.width, bb[2] + 20), min(im.height, bb[3] + 20)))
    tmp = os.path.join(tempfile.gettempdir(), "rv_dock_" + name)
    im.save(tmp)
    _IMG[name] = cairo.ImageSurface.create_from_png(tmp)
    return _IMG[name]


def s2(cr, t):
    """The CAD, as built."""
    bg(cr)
    header(cr, None, "Built in SolidWorks", "RV-600 dock and RV-190 docking check, generated by build_600_dock.py "
           "and build_100_assemblies.py", a=ease(seg(t, 0, 0.8)))
    for i, (name, cx, cy, hmax, cap_, t0) in enumerate([
            ("RV-600_robot_side.png", 500, 590, 760, "The dock from the robot's side", 0.3),
            ("RV-190_side.png", 1380, 560, 560, "Robot docked (side)", 1.4)]):
        img = cad_image(name)
        if not img:
            continue
        a = ease(seg(t, t0, t0 + 0.8))
        sc = min(hmax / img.get_height(), 820 / img.get_width()) * (1 + 0.04 * seg(t, t0, 8))
        cr.save()
        cr.translate(cx, cy)
        cr.scale(sc, sc)
        cr.set_source_surface(img, -img.get_width() / 2, -img.get_height() / 2)
        cr.paint_with_alpha(a)
        cr.restore()
        text(cr, cx, 1000, cap_, 22, C["mute"], bold=True, align="c", a=a)
    footer(cr)


RACKS = [(-3000, 900, -1200, 1080), (-3000, -1080, -1800, -880), (-2500, -400, -1900, 200), (-900, 700, -100, 1080),
         (-700, -1080, 100, -820)]
ROOM = (-3300, -1150, 470, 1150)
PATH = [(-2950, 600), (-1700, 600), (-1700, 40), (-700, 40)]


def bez(t, P):
    u = 1 - t
    return tuple(u ** 3 * P[0][i] + 3 * u * u * t * P[1][i] + 3 * u * t * t * P[2][i] + t ** 3 * P[3][i]
                 for i in (0, 1))


def raycast(ox, oy, ang, boxes, maxr=6000):
    dx, dy = math.cos(ang), math.sin(ang)
    best = maxr
    for x0, y0, x1, y1 in boxes:
        tmin, tmax = -1e9, 1e9
        for o, dd, lo, hi in ((ox, dx, x0, x1), (oy, dy, y0, y1)):
            if abs(dd) < 1e-9:
                if o < lo or o > hi:
                    tmin, tmax = 1, 0
                continue
            t1, t2 = (lo - o) / dd, (hi - o) / dd
            tmin, tmax = max(tmin, min(t1, t2)), min(tmax, max(t1, t2))
        if tmax >= tmin and tmax > 0:
            best = min(best, tmin if tmin > 0 else tmax)
    return best


def s3(cr, t):
    """Return to the dock: Nav2 to the staging pose."""
    bg(cr)
    T = TopView(1330, 600, 0.36)
    x0, y0, x1, y1 = ROOM
    poly(cr, [T.p(x0, y0), T.p(x1, y0), T.p(x1, y1), T.p(x0, y1)], fill=C["wall"], stroke=C["alu_dk"], lw=3)
    for b in RACKS:
        poly(cr, [T.p(b[0], b[1]), T.p(b[2], b[1]), T.p(b[2], b[3]), T.p(b[0], b[3])], fill=C["rack"],
             stroke=C["alu_dk"], lw=1)
    draw_dock_top(cr, T)
    line(cr, [T.p(*bez(k / 60, PATH)) for k in range(61)], C["data"], 3, 0.85, dash=[10, 7])
    u = ease(seg(t, 0.8, 6.6))
    x, y = bez(u, PATH)
    nx, ny = bez(min(1, u + 0.01), PATH)
    yaw = math.atan2(ny - y, nx - x) if u < 0.99 else 0.0
    sp = T.p(-700, 0)
    circle(cr, sp[0], sp[1], 12, stroke=C["data"], lw=2.5)
    line(cr, [(sp[0] - 18, sp[1]), (sp[0] + 18, sp[1])], C["data"], 2)
    walls = RACKS + [(x0 - 50, y0 - 50, x0, y1 + 50), (x1, y0 - 50, x1 + 50, y1 + 50), (x0, y0 - 50, x1, y0),
                     (x0, y1, x1, y1 + 50), (X["upright"], -D.UP_W2, X["upright"] + 2, D.UP_W2)]
    lx, ly = x + 110 * math.cos(yaw), y + 110 * math.sin(yaw)
    for k in range(180):
        ang = yaw + math.radians(2 * k)
        r = raycast(lx, ly, ang, walls)
        if r < 5900:
            circle(cr, *T.p(lx + r * math.cos(ang), ly + r * math.sin(ang)), 2.2, fill=C["scan"])
    fov = ease(seg(t, 6.8, 7.6))
    draw_robot_top(cr, T, x, y, yaw, fov=fov, fov_len=1100)
    if fov > 0:
        line(cr, [T.p(x + LENS[0], y), T.p(X["tag"], 0)], C["live"], 2.5, fov, dash=[8, 5])
    header(cr, 1, "Return to the dock", "Battery low or mission over: Nav2 plans on the saved map (LiDAR, IMU, "
           "wheel odometry) and stops at a staging pose 0.7 m out.")
    label(cr, T.p(-1700, 330), (190, 560), "Nav2 path", "global planner, saved map", "sw", ease(seg(t, 1.0, 1.6)))
    label(cr, T.p(-2600, -700), (190, 860), "LiDAR scan", "STL-19P, 360 deg", "robot", ease(seg(t, 1.6, 2.2)))
    label(cr, sp, (720, 840), "Staging pose", "0.7 m in front of the docked pose", "sw", ease(seg(t, 2.2, 2.8)))
    label(cr, T.p(X["tag"], 60), (1450, 170), "RV-600 dock", "pose stored in the dock database", "dock",
          ease(seg(t, 2.8, 3.4)))
    if fov > 0:
        px = TAG_S * F_MONO / (700 + X["tag"] - LENS[0])
        caption(cr, f"Tag in view at {(700 + X['tag'] - LENS[0]) / 1000:.2f} m: the 150 mm tag is about {px:.0f} px "
                    f"wide", ease(seg(t, 7.6, 8.2)))
    else:
        caption(cr, "Nav2 drives to the staging pose", ease(seg(t, 0.3, 1.0)) * (1 - ease(seg(t, 6.0, 6.5))))
    footer(cr)


APPROACH = (0.6, 1.0, 2.5, 90.0, 694.0)        # start, accel time, decel time, cruise mm/s, distance mm


def approach_pos(t):
    """Trapezoidal speed profile (never above 0.1 m/s): distance covered (mm) and speed (mm/s)."""
    t0, ta, td, vm, dist = APPROACH
    tc = (dist - vm * (ta + td) / 2) / vm
    u = t - t0
    if u <= 0:
        return 0.0, 0.0
    if u < ta:
        return vm * u * u / (2 * ta), vm * u / ta
    if u < ta + tc:
        return vm * ta / 2 + vm * (u - ta), vm
    if u < ta + tc + td:
        w = u - ta - tc
        return vm * ta / 2 + vm * tc + vm * w - vm * w * w / (2 * td), vm * (1 - w / td)
    return dist, 0.0


def approach_end():
    t0, ta, td, vm, dist = APPROACH
    return t0 + ta + td + (dist - vm * (ta + td) / 2) / vm


def approach_state(t):
    d, v = approach_pos(t)
    s = d / APPROACH[4]
    xb = -700 + d                                # stops 6 mm short: the contact scene takes over from there
    y = 38.0 * (1 - s) ** 1.5
    yaw = math.radians(6.0) * (1 - s) ** 1.8
    return xb, y, yaw, v / 1000


def draw_cam_inset(cr, x, y, w, h, rng, bearing_deg, vert_deg, a=1.0):
    box(cr, x, y, w, h, hx("2B2F36"), None, r=10, a=a)
    cr.save()
    rrect(cr, x + 6, y + 6, w - 12, h - 12, 6)
    cr.clip()
    setc(cr, hx("8F949B"), a)
    cr.paint()
    ppd = w / 127.0
    cx, cy = x + w / 2, y + h / 2
    ang = lambda z: math.degrees(math.atan2(z - LENS[1], rng)) + G["OAK_TILT"]   # noqa: E731
    up_top, up_bot = cy - ang(D.UP_TOP) * ppd, cy - ang(0) * ppd
    half = math.degrees(math.atan2(D.UP_W2, rng)) * ppd
    setc(cr, hx("C9CED3"), a)
    cr.rectangle(cx - bearing_deg * ppd - half, up_top, 2 * half, up_bot - up_top)
    cr.fill()
    sz = math.degrees(math.atan2(TAG_S, rng)) * ppd
    tx, ty = cx - bearing_deg * ppd - sz / 2, cy - vert_deg * ppd - sz / 2
    apriltag(cr, tx, ty, sz, a)
    line(cr, [(tx - 4, ty - 4), (tx + sz + 4, ty - 4), (tx + sz + 4, ty + sz + 4), (tx - 4, ty + sz + 4),
              (tx - 4, ty - 4)], C["ok"], 2.2, a)
    cr.restore()
    text(cr, x + 14, y + 28, "OAK-D Pro W mono view (simulated)", 15, C["white"], bold=True, a=a)
    text(cr, x + w - 14, y + h - 14, f"tag ~{TAG_S * F_MONO / rng:.0f} px", 15, C["white"], mono=True, align="r", a=a)


def s4(cr, t):
    """Final approach on the tag."""
    bg(cr)
    T = TopView(1000, 600, 0.95)
    poly(cr, [T.p(-1050, -420), T.p(420, -420), T.p(420, 420), T.p(-1050, 420)], fill=C["wall"])
    xb, y, yaw, v = approach_state(t)
    draw_dock_top(cr, T)
    poly(cr, [T.p(-210, -170), T.p(BUMP_X1, -170), T.p(BUMP_X1, 170), T.p(-210, 170)], stroke=C["ok"], lw=2,
         dash=[8, 6], a=0.8)
    cr.save()
    p0, p1 = T.p(-1050, 420), T.p(420, -420)
    cr.rectangle(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1])
    cr.clip()
    draw_robot_top(cr, T, xb, y, yaw, fov=1.0, fov_len=800)
    cr.restore()
    draw_robot_top(cr, T, xb, y, yaw)
    lx, ly = xb + LENS[0] * math.cos(yaw), y + LENS[0] * math.sin(yaw)
    line(cr, [T.p(lx, ly), T.p(X["tag"], 0)], C["live"], 2.2, 0.9, dash=[8, 5])
    header(cr, 2, "Final approach on the tag", "The docking controller steers the nose onto the dock's centreline "
           "from the tag pose and creeps in at no more than 0.1 m/s.")
    rng = math.hypot(X["tag"] - lx, ly)
    bearing = math.degrees(math.atan2(-ly, X["tag"] - lx)) + math.degrees(yaw)
    vert = math.degrees(math.atan2(TAG_Z - LENS[1], rng)) + G["OAK_TILT"]
    draw_cam_inset(cr, 1440, 160, 430, 269, rng, -bearing, vert)
    nose_y = y + PAD_X * math.sin(yaw)
    readout(cr, 1440, 470, 430, [
        ("tag range", f"{rng / 1000:.2f} m", None),
        ("nose lateral", f"{nose_y:+.1f} mm", None),
        ("yaw error", f"{math.degrees(yaw):+.1f} deg", None),
        ("speed", f"{v:.2f} m/s", C["ok"] if v <= 0.1 else C["live"]),
        ("state", "contact next" if t > approach_end() else "approaching", C["amber"])], "Docking controller")
    label(cr, T.p(X["house"], 0), (1010, 880), "Pins on the centreline", "lateral error is a slide along the pad",
          "dock", ease(seg(t, 1.2, 1.8)))
    label(cr, T.p(BUMP_X1, -170), (300, 880), "Docked pose", "pad face meets the pins", "sw", ease(seg(t, 1.8, 2.4)))
    te = approach_end()
    caption(cr, "Creep in on the tag at 0.09 m/s, correcting offset and yaw", ease(seg(t, 0.2, 0.8)) *
            (1 - ease(seg(t, te - 0.4, te))))
    caption(cr, "About 6 mm out: the pins are about to touch", ease(seg(t, te + 0.1, te + 0.6)))
    footer(cr)


# ---- contact close-up ----------------------------------------------------------------
def contact_view():
    return View(40 - 7.4 * 185, 1000 + 7.4 * 36, 7.4)       # x 185..351 mm, z 36..153 mm


def draw_contact(cr, dx, live, sensor_on, bump_push=0.0):
    V = contact_view()
    cr.save()
    cr.rectangle(40, 150, 1230, 870)
    cr.clip()
    setc(cr, hx("FBFAF7"))
    cr.paint()
    draw_floor(cr, V, -100, 400)
    draw_dock_side(cr, V, dx, live, sensor_on=sensor_on, upright=False, poles=[contact(dx), contact(dx)])
    draw_robot_side(cr, V, dx, live=live, bump_push=bump_push, nose_only=True)
    # magnet field hint
    if sensor_on:
        for r in (6, 10, 14):
            circle(cr, *V.p(PAD_X - 1 + dx, ZC), r * V.s * 0.4, stroke=C["magnet"], lw=1.2, a=0.35)
    cr.restore()
    box(cr, 40, 150, 1230, 870, None, C["grid"], 2, r=0)
    return V


def contact_rows(dx, live, current, sensor_on):
    st = contact(dx)
    gap = mag_gap(dx)
    return [("robot vs docked", f"{dx:+5.1f} mm", None),
            ("pins touching", "yes" if st["touch"] else "no", C["ok"] if st["touch"] else C["faint"]),
            ("carrier travel", f"{st['comp']:4.1f} / {G['DOCK_TRAVEL']:g} mm", None),
            ("pin stroke", f"{st['s']:4.2f} / {D.PIN_FREE - D.PIN_MIN:.2f} mm", None),
            ("force per pin", f"{st['f'] / 2:4.2f} N", None),
            ("magnet gap", f"{gap:4.1f} mm", C["ok"] if sensor_on else None),
            ("dock sensor", "ON" if sensor_on else "off", C["ok"] if sensor_on else C["faint"]),
            ("contacts", "12.6 V LIVE" if live else "dead (0 V)", C["live"] if live else C["ok"]),
            ("charge current", f"{current:3.1f} A", C["live"] if current > 0 else C["faint"])]


DOCK_STOP = -1.2                                  # where the robot ends up: stopped on charge current
STEPS_IN = ["Pins touch the pads", "Pins compress, carriers start to move", "Magnet within 18 mm: sensor on",
            "0.5 s delay, then 12.6 V on the pins", "Robot sees charge current and stops"]


def s5_state(t):
    """Robot advance during the contact scene and the event times."""
    t_on = None
    dx = lerp(-7.5, DOCK_STOP, ease(seg(t, 0.5, 7.5)) ** 0.9)
    # sensor turns on when the gap reaches ON_GAP; find that time numerically
    for k in range(0, 800):
        tt = k * 0.01
        if mag_gap(lerp(-7.5, DOCK_STOP, ease(seg(tt, 0.5, 7.5)) ** 0.9)) <= ON_GAP:
            t_on = tt
            break
    return dx, t_on


def s5(cr, t):
    bg(cr)
    dx, t_on = s5_state(t)
    sensor_on = t_on is not None and t >= t_on
    live = sensor_on and t >= t_on + 0.5
    current = 2.2 * ease(seg(t, t_on + 0.5, t_on + 0.9)) if live else 0.0
    V = draw_contact(cr, dx, live, sensor_on)
    st = contact(dx)
    if not st["touch"]:
        act = 0
    elif not sensor_on:
        act = 1
    elif not live:
        act = 3
    else:
        act = 4
    header(cr, 3, "Contact and charge start", "Close-up of the nose at 7.4x. The bumper never touches the dock; "
           "the pads meet the pins through its window.")
    steps_panel(cr, 1300, 150, 580, STEPS_IN, act)
    readout(cr, 1300, 450, 580, contact_rows(dx, live, current, sensor_on), "Live values")
    a = ease(seg(t, 0.6, 1.2))
    label(cr, V.p(PAD_X + dx, POLES[0] + 14), (120, 180), "Brass pad (+)", None, "robot", a)
    label(cr, V.p(X["car_nom"] + 20, POLES[1] - 14), (760, 900), "Sprung carrier (-)", None, "dock", a)
    label(cr, V.p(SENSOR_X + 3, ZC), (900, 180), "Magnet sensor", None, "sw", a)
    label(cr, V.p(BUMP_X0 + 7 + dx, 127), (120, 270), "Bumper (stays clear)", None, "robot", a)
    caps = ["Ball tips touch the brass", "The pins load first, then the carriers slide back on their springs",
            "The dock sees the magnet behind the pads", "Power on only now: contacts were dead until here",
            f"Charging at 2.2 A. Stopped {abs(DOCK_STOP):.1f} mm short of nominal: anywhere in the window works"]
    caption(cr, caps[act], ease(seg(t, 0.4, 0.9)))
    footer(cr)


def s6(cr, t):
    """Tolerance: front view of the nose with the pins sweeping the worst-case lateral error."""
    bg(cr)
    V = View(640, 880, 3.3)                      # seen from the dock: robot +y appears on the right
    def R(y0, z0, y1, z1, fill, stroke=C["body_dk"], lw=1.2, a=1.0, dash=None):
        V.rect(cr, -y0, z0, -y1, z1, fill, stroke, lw, a, dash)  # seen from the dock: robot +y on the right
    R(-170, 35, 170, 180, C["body"])
    R(-162, 40, 162, 130, C["bumper"], None, a=0.85)
    R(-37, ZC - 40, 37, ZC + 40, hx("F4F3EF"), None)
    for sy in (1, -1):
        R(sy * 44, 66, sy * 66, 88, hx("8E969F"), None, a=0.8)
        R(sy * 81, 60, sy * 129, 100, hx("8E969F"), None, a=0.5)
    R(-32, ZC - 38, 32, ZC + 38, C["petg"])
    for z in POLES:
        R(-33, z - 17, 33, z + 17, C["brass"], C["brass_dk"])
        text(cr, *V.p(36, z - 4), "+" if z > ZC else "-", 30, C["ink"], bold=True)
    R(-15, ZC - 5, 15, ZC + 5, C["magnet"], None, a=0.55)
    # sweep: worst-case dy/yaw combinations
    u = math.sin(2 * math.pi * seg(t, 1.0, 9.0)) if t > 1.0 else 0.0
    dy = 10.0 * u
    yaw = 5.0 * u
    tpos = TOL.pad_hit(0, dy, yaw)[1]
    for z in POLES:
        for pz in (z + D.PIN_DZ, z - D.PIN_DZ):
            circle(cr, *V.p(-tpos, pz), D.PIN_D / 2 * V.s + 1, fill=C["tyre"], stroke=C["carrier"], lw=2.5)
    for e in (-TOL.PAD_FLAT, TOL.PAD_FLAT):
        line(cr, [V.p(e, ZC - 40), V.p(e, ZC + 40)], C["ok"], 1.6, 0.8, dash=[6, 4])
    header(cr, 4, "Sideways and heading error", "Seen from the dock. The pins sit on the dock's centreline; any "
           "error just moves them along the pads.")
    # top-view inset: yaw about the robot centre swings the nose
    ix, iy = 1320, 170
    box(cr, ix, iy, 560, 400, C["white"], C["grid"], 1.5, r=14)
    T = TopView(ix + 250, iy + 220, 0.55)
    draw_dock_top(cr, T)
    draw_robot_top(cr, T, 0, dy, math.radians(3 * yaw))
    line(cr, [T.p(-450, 0), T.p(380, 0)], C["carrier"], 2, 0.9, dash=[8, 5])
    text(cr, ix + 22, iy + 36, "TOP VIEW (yaw exaggerated 3x)", 16, C["faint"], bold=True)
    readout(cr, 1320, 610, 560, [
        ("lateral (centre)", f"{dy:+5.1f} mm", None),
        ("yaw (about centre)", f"{yaw:+5.1f} deg", None),
        ("pin on the pad", f"{tpos:+5.1f} mm", None),
        ("flat face of pad", f"+-{TOL.PAD_FLAT:.0f} mm", C["ok"]),
        ("worst-case margin", "1.1 mm", C["ok"])], "Requirement: +-10 mm, +-5 deg")
    label(cr, V.p(-tpos, POLES[0] + D.PIN_DZ), (980, 170), "Dock pins (4)", "on the dock's centreline", "dock",
          ease(seg(t, 0.6, 1.2)))
    label(cr, V.p(TOL.PAD_FLAT, ZC + 30), (980, 820), "End of the flat face", "the bend starts here", "robot",
          ease(seg(t, 1.0, 1.6)))
    caption(cr, "5 deg about the robot centre swings the nose ~20 mm: the pins still land on the pads",
            ease(seg(t, 1.5, 2.1)))
    footer(cr)


STEPS_OVER = ["Robot keeps driving (fault case)", "Bumper reaches the housing face",
              "Bumper pushed 2 mm: switch trips", "Pads meet the housing: rigid stop, motors off"]


def s7(cr, t):
    """Over-travel: the bumper is the hard stop."""
    bg(cr)
    rigid = G["DOCK_OVER"] + G["PAD_RECESS"]
    dx = lerp(DOCK_STOP, rigid, ease(seg(t, 0.6, 6.0)))
    bump = max(0.0, dx - G["DOCK_OVER"])                # bumper reaches the housing, then floats back
    live = True
    V = draw_contact(cr, dx, live, True, bump_push=bump)
    act = 0 if bump <= 0 else (1 if bump < 1.4 else (2 if bump < 1.98 else 3))
    header(cr, 5, "If the robot over-shoots", "The housing face sits 10 mm past the docked pose. The bumper meets "
           "it first; 2 mm later the switch trips and the pads meet the housing.")
    steps_panel(cr, 1300, 150, 580, STEPS_OVER, act)
    st = contact(dx)
    readout(cr, 1300, 420, 580, [("robot vs docked", f"{dx:+5.1f} mm", None),
                                 ("bumper pushed", f"{bump:3.1f} / {G['BUMPER_GAP']:g} mm",
                                  C["live"] if bump >= 2 else None),
                                 ("bump switch", "TRIPPED" if bump >= 2 else "open",
                                  C["live"] if bump >= 2 else C["faint"]),
                                 ("carrier travel", f"{st['comp']:4.1f} / {G['DOCK_TRAVEL']:g} mm", C["ok"]),
                                 ("pin stroke", f"{st['s']:4.2f} / {D.PIN_FREE - D.PIN_MIN:.2f} mm", C["ok"])],
            "Live values")
    if bump > 0:
        label(cr, V.p(BUMP_X1 + dx - bump, 128), (700, 180), "Bumper on the housing", None, "robot",
              ease(seg(bump, 0, 0.5)))
    caption(cr, ["Robot past the docked pose", "Bumper touches the dock", "Bump switch trips at 2 mm",
                 "Stopped 12 mm past nominal: carriers and pins still have travel left"][act], ease(seg(t, 0.4, 0.9)))
    footer(cr)


def cccv(h):
    """Illustrative 3S CC/CV charge at 2.2 A of the 5.2 Ah pack (hours -> A, V)."""
    t_cc = 2.05
    if h <= t_cc:
        return 2.2, 10.6 + (12.6 - 10.6) * (1 - math.exp(-h / 0.7)) / (1 - math.exp(-t_cc / 0.7))
    return 2.2 * math.exp(-(h - t_cc) / 0.38), 12.6


def s8(cr, t):
    bg(cr)
    header(cr, 6, "Charging", "Mascot 3546135000: 12.6 V, 2.2 A, constant current then constant voltage. "
           "The robot reports charge current to Nav2.")
    cx, cy, cw, ch = 90, 190, 1150, 700
    box(cr, cx, cy, cw, ch, C["white"], C["grid"], 1.5, r=14)
    px0, py0, pw, ph = cx + 90, cy + 70, cw - 200, ch - 170
    text(cr, cx + 30, cy + 44, "Charge of the 3S2P 5.2 Ah pack (illustrative)", 22, C["ink"], bold=True)
    hmax = 3.2
    Xh = lambda h: px0 + pw * h / hmax                       # noqa: E731
    YI = lambda i: py0 + ph - ph * i / 2.6                   # noqa: E731
    YV = lambda v: py0 + ph - ph * (v - 9.5) / 3.5           # noqa: E731
    for k in range(0, 3):
        line(cr, [(px0, YI(k)), (px0 + pw, YI(k))], C["grid"], 1)
        text(cr, px0 - 12, YI(k) + 6, f"{k} A", 16, C["live"], align="r")
    for v in (10, 11, 12, 13):
        text(cr, px0 + pw + 12, YV(v) + 6, f"{v} V", 16, C["data"])
    for hh in range(0, 4):
        text(cr, Xh(hh), py0 + ph + 28, f"{hh} h", 16, C["mute"], align="c")
    prog = ease(seg(t, 0.8, 7.0))
    n = max(2, int(220 * prog))
    pi_, pv = [], []
    for k in range(n):
        h = hmax * prog * k / (n - 1)
        i, v = cccv(h)
        pi_.append((Xh(h), YI(i)))
        pv.append((Xh(h), YV(v)))
    line(cr, pv, C["data"], 3)
    line(cr, pi_, C["live"], 3.5)
    if prog > 0.4:
        a = ease(seg(prog, 0.4, 0.5))
        text(cr, Xh(0.7), YI(2.2) - 14, "CC: 2.2 A", 18, C["live"], bold=True, a=a)
        text(cr, Xh(2.2), YV(12.6) - 14, "CV: 12.6 V", 18, C["data"], bold=True, a=a)
    if prog > 0.85:
        text(cr, Xh(2.55), YI(0.6), "taper, charger finishes", 17, C["mute"], a=ease(seg(prog, 0.85, 0.95)))
    readout(cr, 1300, 190, 560, [("pack", "3S2P, 5.2 Ah", None), ("charge current", "2.2 A (0.42 C)", C["live"]),
                                 ("full voltage", "12.6 V", C["data"]), ("time to full", "about 3 h", None),
                                 ("contact force", "~0.5 N per pin", None),
                                 ("pin rating", "10.4 A each", C["ok"])], "Charging")
    box(cr, 1300, 500, 560, 220, C["white"], C["grid"], 1.5, r=14)
    for i, s in enumerate(["Docked = charge current seen, not just pose.",
                           "On the dock the robot drops to low power:",
                           "a constant load can stop the charger",
                           "from ever finishing."]):
        text(cr, 1322, 548 + 40 * i, s, 20, C["ink"] if i == 0 else C["mute"], bold=i == 0)
    caption(cr, "About 3 hours from empty to full", ease(seg(t, 5.0, 5.6)))
    footer(cr)


STEPS_OUT = ["Undock: robot reverses at 0.05 m/s", "Magnet gap past 19 mm: sensor off",
             "Contacts dead while the pins still touch", "Carriers reach their stop, pins leave", "Back to the staging pose"]


def s9(cr, t):
    """Undock without sparks."""
    bg(cr)
    dx = lerp(DOCK_STOP, -16.0, ease(seg(t, 0.8, 8.0)))
    gap = mag_gap(dx)
    sensor_on = gap <= OFF_GAP
    live = sensor_on
    st = contact(dx)
    current = 2.2 if live else 0.0
    draw_contact(cr, dx, live, sensor_on)
    if sensor_on:
        act = 0
    elif st["touch"]:
        act = 1 if gap < OFF_GAP + 0.35 else 2
    elif dx > -14:
        act = 3
    else:
        act = 4
    header(cr, 7, "Undock without sparks", "Power goes off while the pins still sit on the pads, so the contacts "
           "never break under current.")
    steps_panel(cr, 1300, 150, 580, STEPS_OUT, act)
    readout(cr, 1300, 450, 580, contact_rows(dx, live, current, sensor_on), "Live values")
    caps = ["Undock request, or charge complete", "Magnet moving away: sensor switches off",
            "Contacts dead, pins still touching",
            "Pins leave the pads with no current", "Carriers back at their front stop, ready for next time"]
    caption(cr, caps[act], ease(seg(t, 0.4, 0.9)))
    footer(cr)


SUMMARY = [
    ("On the robot", "robot", [("RV-306 pad bracket", "PETG, 2x M4 into the MidCross, through the bumper"),
                               ("RV-435 pads x2", "1 mm C260 brass U, + over -, 66 x 34"),
                               ("HW-14 bar magnet", "30 x 10 x 5 N52 behind the pad gap"),
                               ("RV-305 bumper", "window for the bracket, bumper = hard stop")]),
    ("The dock", "dock", [("RV-601 base plate", "3 mm 5052, anchored to the floor"),
                          ("RV-602 housing / RV-605 cover", "PETG, chambers, sensor pocket, bay"),
                          ("RV-603 carriers x2", "PETG, 20 mm travel, ~0.08 N/mm springs"),
                          ("RV-611 pins x4", "Mill-Max 0845 Omniball, 10.4 A"),
                          ("RV-604 upright + 150 mm tag", "2 mm 5052, tag 400 mm up"),
                          ("Mascot 3546135000", "12.6 V 2.2 A CC/CV, UL")]),
    ("Checked", "sw", [("Tolerance sweep", "+-10 mm, +-5 deg: PASS, 1.1 mm margin"),
                       ("Fore-aft window", "8.2 to 11.8 mm; nothing bottoms at the stop"),
                       ("Interference", "dock vs robot nose: none"),
                       ("Tag sight line", "clear, 252 to 289 mm docked"),
                       ("Cliff sensors", "see a step up, never a drop")]),
]


def s10(cr, t):
    bg(cr)
    header(cr, None, "Summary", "RV-600 charging dock, mechanical design complete. Charging electronics follow.",
           a=ease(seg(t, 0, 0.6)))
    colx = [56, 664, 1272]
    for ci, (title, kind, items) in enumerate(SUMMARY):
        a = ease(seg(t, 0.4 + 0.5 * ci, 1.0 + 0.5 * ci))
        x = colx[ci]
        box(cr, x, 160, 592, 800, C["white"], C["grid"], 1.5, r=16, a=a)
        text(cr, x + 28, 212, title, 28, KIND[kind], bold=True, a=a)
        for i, (n, s) in enumerate(items):
            yy = 280 + i * 108
            box(cr, x + 28, yy - 22, 8, 56, KIND[kind], None, r=3, a=a)
            text(cr, x + 50, yy, n, 23, C["ink"], bold=True, a=a)
            text(cr, x + 50, yy + 30, s, 18, C["mute"], a=a)
    footer(cr, "Full write-up: hardware/Docking/RoamView_Docking_System.md. Dock BOM: Drawings/RV-600_BOM.csv.")


SCENES = [("s0", s0, 7.0), ("s1", s1, 10.0), ("s2", s2, 7.0), ("s3", s3, 10.0), ("s4", s4, 10.5), ("s5", s5, 12.0),
          ("s6", s6, 10.0), ("s7", s7, 9.0), ("s8", s8, 9.0), ("s9", s9, 10.0), ("s10", s10, 8.0)]
FADE = 0.4


def frame(cr, fn, t, dur):
    fn(cr, t)
    a = 1 - min(seg(t, 0, FADE), 1 - seg(t, dur - FADE, dur))
    if a > 0:
        setc(cr, C["bg"], a)
        cr.paint()


def render(out, chunk_arg=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r",
           str(FPS), "-i", "-", *encoder_args(), "-movflags", "+faststart", out]
    print("encoder:", encoder_name(), flush=True)
    chunk = Chunk.parse(chunk_arg, sum(int(round(dur * FPS)) for _, _, dur in SCENES))
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    g = -1
    for name, fn, dur in SCENES:
        for i in range(int(round(dur * FPS))):
            g += 1
            if not chunk.want(g):
                continue
            cr.save()
            frame(cr, fn, i / FPS, dur)
            cr.restore()
            surf.flush()
            p.stdin.write(bytes(surf.get_data()))
        print(f"  {name} done", flush=True)
    p.stdin.close()
    return p.wait()


def still(name, t, out):
    fn = {n: f for n, f, _ in SCENES}[name]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fn(cairo.Context(surf), t)
    surf.write_to_png(out)


if __name__ == "__main__":
    argv = sys.argv[1:]
    chunk_arg = out = None
    if "--chunk" in argv:                      # rebuild.py: --chunk I/K --out PATH
        chunk_arg = argv[argv.index("--chunk") + 1]
        out = argv[argv.index("--out") + 1]
        argv = []
    if len(argv) == 3:
        still(argv[0], float(argv[1]), argv[2])
    else:
        os.makedirs(OUT_DIR, exist_ok=True)
        out = out or (argv[0] if argv else os.path.join(OUT_DIR, "RV-600_Docking_Presentation.mp4"))
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        sys.exit(render(out, chunk_arg))
