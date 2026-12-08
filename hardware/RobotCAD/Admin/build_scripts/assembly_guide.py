"""Step-by-step assembly guide for RV-100: one exploded image per step, plus the guide as Markdown and PDF.

    python assembly_guide.py              # every step, into Drawings/Assembly_Guide
    python assembly_guide.py 5 13         # only steps 5 and 13 (the documents are rewritten too)

Each image shows the parts fitted in earlier steps in grey and the parts of this step in colour, pulled out
along the way they go in, with an arrow back to where they sit. The text for every step lives in STEPS below,
so the images, the Markdown, the PDF and the video (assembly_video.py) always agree.

Geometry is the per-component STLs from export_fov_stl.py, so rerun that first after a CAD change.
Run it with the Admin\\.venv Python (requirements.txt), or through rebuild.py.
"""
import argparse
import glob
import math
import os
import sys
import textwrap

import numpy as np
import pyvista as pv
import trimesh
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from export_urdf import ROOT, STL_DIR, SW_TO_ROS, parse_name  # noqa: E402

OUT = os.path.join(ROOT, "Drawings", "Assembly_Guide")
GREY = "#c3c8cf"
ARROW = "#ea580c"
W, H = 2400, 1500          # page size (px)
VIEW_W = 1560              # left part of the page holds the render, the right part the text

COLOUR = {
    "RV-301": "#e9e6df", "RV-302": "#d9d5cc", "RV-303": "#e9e6df", "RV-304": "#e9e6df", "RV-305": "#2b2b2e",
    "RV-306": "#e9e6df", "RV-307": "#e9e6df", "RV-308": "#e9e6df", "RV-309": "#d9d5cc", "RV-310": "#e9e6df",
    "RV-311": "#e9e6df", "RV-312": "#e9e6df", "RV-313": "#e9e6df", "RV-314": "#e9e6df", "RV-315": "#e9e6df",
    "RV-316": "#3a3f47", "RV-317": "#e9e6df",
    "RV-410": "#9aa3ad", "RV-420": "#9aa3ad", "RV-430": "#56606c", "RV-431": "#b8bec6", "RV-432": "#b8bec6",
    "RV-433": "#b8bec6", "RV-434": "#b8bec6", "RV-435": "#d8a53f",
    "RV-501": "#4a4f57", "RV-502": "#aab0b8", "RV-503": "#1f1f22", "RV-504": "#2d2f33", "RV-511": "#33363b",
    "RV-512": "#202124", "RV-513": "#1d4ed8", "RV-514": "#55595f", "RV-521": "#1f8a4c", "RV-522": "#1e4fa3",
    "RV-531": "#c0392b", "RV-532": "#8b5cf6", "RV-541": "#f08c2e", "RV-551": "#d62828", "RV-552": "#111214",
    "RV-553": "#111214", "RV-554": "#7a7f87",
}
METAL = {"RV-410", "RV-420", "RV-430", "RV-431", "RV-432", "RV-433", "RV-434", "RV-435", "RV-502"}


def hex_rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def cam_at(focal, dist, elev, az):
    e, a = math.radians(elev), math.radians(az)
    f = np.asarray(focal, float)
    return f + dist * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)]), f


def font(size, bold=False):
    for name in (("segoeuib.ttf" if bold else "segoeui.ttf"), ("arialbd.ttf" if bold else "arial.ttf")):
        try:
            return ImageFont.truetype(os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", name), size)
        except OSError:
            pass
    return ImageFont.load_default()


def load_parts():
    """Every RV-100 component STL, in metres and ROS axes (x fwd, y left, z up)."""
    parts = []
    for path in sorted(glob.glob(os.path.join(STL_DIR, "RV-100 - *.STL"))):
        pn, module = parse_name(path)
        if pn not in COLOUR:
            print("no colour for", pn, "- skipped")
            continue
        tm = trimesh.load(path, force="mesh")
        tm.apply_transform(SW_TO_ROS)
        parts.append(dict(pn=pn, module=module.split("_")[0], tm=tm, mesh=pv.wrap(tm),
                          centre=tm.bounds.mean(axis=0), rgb=hex_rgb(COLOUR[pn])))
    return parts


def sel(*keys, side=None, end=None):
    """Part filter: keys are part numbers (RV-3xx) or module numbers (RV-1xx). side +1/-1 picks one y half,
    end +1/-1 one x half."""
    def f(p):
        if p["pn"] not in keys and p["module"] not in keys:
            return False
        if side is not None and np.sign(p["centre"][1]) != side:
            return False
        return end is None or np.sign(p["centre"][0]) == end
    return f


def any_of(*fs):
    return lambda p: any(f(p) for f in fs)


def outward_y(d):
    return lambda p: (0, d * np.sign(p["centre"][1]), 0)


def outward_x(d):
    return lambda p: (d * np.sign(p["centre"][0]), 0, 0)


# Each step: title, what is new (filter), how far each new part is pulled out (m, robot frame: x fwd, y left,
# z up), camera (azimuth, elevation, focal point m, distance m; the view is then fitted to the parts), the parts
# and hardware, and the notes. Steps with bench=True show only their own parts.
STEPS = [
    dict(title="Frame",
         new=sel("RV-410"), off=lambda p: (0, 0, 0), cam=(35, 28, (0, 0, 0.10), 1.25),
         parts=["RV-410 chassis frame, 2020 extrusion"],
         hw=["HW-04 corner bracket + M4 T-nut set, 24"],
         notes=["Square the frame on a flat table before the last brackets are tightened: the deck, pan and "
                "skins all take their position from it.",
                "Load the slot-6 T-nuts now. About 100 go in later (pan, deck, skins, guides, caster blocks, "
                "brackets). Use drop-in or roll-in T-nuts, or slide spares into each slot before closing the rings.",
                "The two MidCross members at the front and rear ends carry the casters, the drawer guides, the "
                "cliff cradles and the bumper switch brackets. Check they sit at the right height (top of the "
                "drawer guide flange at 93 mm above the floor)."]),
    dict(title="Floor pan",
         new=sel("RV-431"), off=lambda p: (0, 0, -0.10), cam=(35, 10, (0, 0, 0.08), 1.25),
         parts=["RV-431 floor pan, 1.5 mm 5052"],
         hw=["HW-05 M4 x 8 SHCS + T-nut, into the bottom ring"],
         notes=["Fit from below with the frame on its back or on blocks. The two round holes are the caster "
                "sweep holes: they go front and rear on the centre line.",
                "The compute tray, driver mount and power enclosure bolt through the pan (step 3). The pan model has no "
                "holes for them yet: drill them with the trays as a template, or add them to RV-431 first."]),
    dict(title="Electronics bay",
         new=any_of(sel("RV-150", "RV-155", "RV-160", "RV-532")), off=lambda p: (0, 0, 0.16),
         cam=(30, 50, (0.0, 0.0, 0.06), 1.05),
         parts=["RV-150 compute bay: RV-311 tray, RV-521 Raspberry Pi 5, RV-522 ESP32 board",
                "RV-160 driver bay: RV-312 mount, RV-531 DFR0601 motor driver",
                "RV-155 power bay: RV-321 enclosure base, RV-532 power PCB (by the electrical team), RV-322 snap lid"],
         hw=["HW-01 M2.5 inserts (Pi, 4) and HW-03 M4 inserts (ESP32 board, 4), melted in before this step",
             "HW-02 M3 inserts in the driver mount, 4, and in the power enclosure standoffs, 4",
             "HW-27 M4 x 10 button head + nyloc, power enclosure base through the pan, 4",
             "M4 screws through the pan into the trays (4 compute, 2 driver): not yet in the BOM"],
         notes=["Everything in the bay sits on the floor pan, under the battery drawer. Wire it all now, while "
                "the top is open: motor leads, encoder cables, control lines, battery supply, and the leads that "
                "will go up to the deck (E-stop, LiDAR, tower).",
                "Leave a service loop on every lead that goes to the deck, so the deck can be lifted and set beside "
                "the robot without unplugging (see Service).",
                "The Pi's ports face left (+y) and the ESP32's USB-C faces right (-y)."]),
    dict(title="Casters",
         new=sel("RV-120", "RV-125"),
         off=lambda p: (0, 0, -0.13) if p["pn"] == "RV-504" else (0, 0, 0.13),
         cam=(30, 12, (0.0, 0.0, 0.08), 1.3),
         parts=["RV-120 sprung front caster: RV-308 housing, RV-309 carriage, 2 RV-554 springs, RV-504 caster",
                "RV-125 rigid rear caster: RV-310 riser, RV-504 caster"],
         hw=["HW-09 M4 x 10 SHCS, housing and riser to the MidCross members",
             "HW-10 M4 x 20 shoulder bolts, 2 (front carriage guide pins)",
             "M8 nyloc nut on the front caster stud; M8 nut dropped into the rear riser's hex pocket"],
         notes=["Front: build the housing, carriage and springs first, bolt the housing to the front MidCross from "
                "inside the frame, then push the caster up through the pan hole and the carriage and fit the "
                "nyloc on top. Check the carriage slides the full 10 mm without binding.",
                "Rear: drop the M8 nut into the riser's pocket, bolt the riser to the rear MidCross, then screw "
                "the caster in from below by turning it.",
                "The front caster's nut is only reachable from inside, so it has to go in before the deck. "
                "The rear caster can be changed from below at any time."]),
    dict(title="Drive module on the bench",
         bench=True, new=sel("RV-110", side=1),
         off=lambda p: (0, {"RV-501": -0.10, "RV-434": 0.0, "RV-502": 0.07, "RV-503": 0.17}[p["pn"]], 0),
         cam=(24, 16, (0.0, 0.19, 0.075), 0.95),
         parts=["RV-501 gearmotor, RV-434 motor bracket, RV-502 Sonic Hub (RV-503 wheel shown for reference, "
                "it goes on last)"],
         hw=["HW-07 M3 x 6 SHCS, 6"],
         notes=["Motor into the bracket from the inside, 6 x M3 on the gearbox face.",
                "Hub onto the 6 mm D-shaft and clamp it. Leave a small gap to the bracket so the hub does not rub.",
                "Build two. They are identical; the right one is the left one turned round.",
                "The bracket's face plate sits inside the wheel's 76 mm recess, so the M3 screws can only be "
                "reached with the wheel off."]),
    dict(title="Drive modules",
         new=lambda p: sel("RV-110")(p) and p["pn"] != "RV-503", off=outward_y(0.20),
         cam=(28, 22, (0.0, 0.0, 0.08), 1.35),
         parts=["RV-110 drive module without its wheel, 2"],
         hw=["HW-05 M4 x 8 + T-nut, bracket leg to the bottom side rail"],
         notes=["Slide each module in from the side, motor first, and bolt the bracket leg to the bottom side "
                "rail. The wheels go on after the side skins.",
                "Route the motor and encoder leads into the bay toward the driver and the ESP32."]),
    dict(title="Drawer guides",
         new=sel("RV-433"), off=lambda p: (0, 0, 0.12), cam=(-40, 34, (0.0, 0.0, 0.10), 1.25),
         parts=["RV-433 drawer guide, 2 (left and right are the same part)"],
         hw=["HW-05 M4 x 8 + T-nut, into the front and rear MidCross members"],
         notes=["The guides span from the front MidCross to the rear one and carry the drawer from below.",
                "Check the drawer tray slides the full length by hand before the skins go on."]),
    dict(title="Battery drawer",
         new=sel("RV-130"), off=lambda p: (-0.32, 0, 0), cam=(-140, 24, (-0.08, 0.0, 0.10), 1.45),
         parts=["RV-130 battery drawer: RV-432 tray, RV-541 3S2P 5200 mAh battery pack, RV-316 drawer face "
                "with its snap latch, RV-320 XT60 cap holding the RV-542 female XT60"],
         hw=["HW-23 hook-and-loop strap and foam blocks (the pack is much shorter than the tray)",
             "HW-15 2x M3 x 8 + nut for the RV-320 cap through the tray floor"],
         notes=["Strap the pack into the tray with the foam blocks so it cannot slide.",
                "The drawer slides in from the rear along the guides; the XT60 is meant to plug itself in when "
                "the drawer is pushed home.",
                "Until the latch exists nothing holds the drawer shut. Tape it for now during testing.",
                "Leave the drawer out for the rest of the build if it helps: it is easier to work in the bay."]),
    dict(title="Skins",
         new=sel("RV-313", "RV-314", "RV-315"),
         off=lambda p: (0.16 * np.sign(p["centre"][0]), 0, 0) if p["pn"] in ("RV-314", "RV-315")
         else (0, 0.16 * np.sign(p["centre"][1]), 0),
         cam=(35, 22, (0.0, 0.0, 0.10), 1.6),
         parts=["RV-313 side skin, 2", "RV-314 front skin", "RV-315 rear skin"],
         hw=["HW-05 M4 x 8 + T-nut"],
         notes=["Side skins go on before the wheels: each wheel sits 4.5 mm outside its skin, so with the wheel "
                "on, the side skin cannot come off or go on. The open notch slides over the motor, bracket and hub.",
                "The front and rear skins are only lightly held here: the cliff cradles, bumper switch brackets "
                "and charge pad bracket in the next steps bolt through them and clamp them to the MidCross."]),
    dict(title="Wheels",
         new=sel("RV-503"), off=outward_y(0.14), cam=(28, 18, (0.0, 0.0, 0.08), 1.35),
         parts=["RV-503 wheel, 2"],
         hw=["HW-08 M4 x 8 SHCS, 4 per wheel (wheel to hub)"],
         notes=["The wheel's recess goes over the bracket face plate. Spin each wheel by hand: it must clear "
                "the skin notch all the way round."]),
    dict(title="Cliff sensors",
         new=sel("RV-180"), off=outward_x(0.10), cam=(38, 16, (0.05, 0.0, 0.08), 1.35),
         parts=["RV-180 cliff sensor module, 4: RV-307 cradle, RV-513 VL53L4CD board"],
         hw=["HW-19 M4 x 12 + T-nut, 2 per cradle through the end skin into the MidCross",
             "HW-12 M2.5 x 6 self-tapping, 2 per board"],
         notes=["Screw the board onto its cradle first, with the board as a drill template.",
                "Feed the STEMMA cable through the skin hole below the MidCross before bolting the cradle.",
                "Each cradle holds the sensor at 50 deg down. Corners are interchangeable."]),
    dict(title="Bumper switches",
         new=sel("RV-182"), off=outward_x(0.10), cam=(30, 20, (0.18, 0.0, 0.08), 0.85),
         parts=["RV-182 bumper switch module, 2: RV-317 bracket, RV-553 Omron D2F switch"],
         hw=["HW-20 M4 x 8 + T-nut, 1 per bracket through the front skin",
             "HW-13 M2 x 10 + washer + nut, 2 per switch"],
         notes=["Leave the M2 screws loose. The click point is set in the next step, with the bumper on.",
                "Feed the switch leads through the skin hole next to each bracket."]),
    dict(title="Bumper and charge pads",
         new=sel("RV-305", "RV-185"),
         off=lambda p: (0.20, 0, 0) if p["pn"] == "RV-305" else (0.10, 0, 0),
         cam=(42, 14, (0.12, 0.0, 0.07), 1.2),
         parts=["RV-305 bumper (TPU)", "RV-185 charge pads: RV-306 bracket, 2 RV-435 brass pads"],
         hw=["HW-21 shoulder bolt d5 + light return spring, 2 (bumper float, 4 mm travel)",
             "HW-24 M3 x 6 low-head button screws, 2 per pad; HW-14 30 x 10 x 5 bar magnet glued in the bracket",
             "HW-25 M4 x 12 + T-nut, 2 (pad bracket through the front skin into the MidCross)",
             "HW-26 18 AWG red and black leads soldered to the pad backs"],
         notes=["Charge pads first: solder the leads, screw the pads to the bracket, glue the magnet behind the pad "
                "gap, then bolt the bracket through the front skin and feed the leads to the power board.",
                "Bumper: fit the two guide pins and springs, then slide each switch along its slots until it just "
                "clicks with the bumper pushed in 2 to 3 mm. Tighten the M2 screws.",
                "The bumper covers the front cliff sensors and the charge pad bracket (both look through its "
                "openings). It has to come off to service them."]),
    dict(title="Head on the bench",
         bench=True, new=any_of(sel("RV-301", "RV-302", "RV-303", "RV-511", "RV-514", "RV-552")),
         off=lambda p: {"RV-301": (0, 0, 0), "RV-302": (0.06, 0, 0), "RV-303": (0.10, 0, 0),
                        "RV-511": (0.14, 0, 0), "RV-514": (0.14, 0, -0.04), "RV-552": (-0.10, 0, 0.06)}[p["pn"]],
         cam=(40, 16, (0.0, 0.0, 0.46), 0.95),
         parts=["RV-301 head shell, RV-302 bezel, RV-303 5 deg wedge, RV-511 OAK-D Pro W, RV-514 Y-adapter, "
                "RV-552 touch display"],
         hw=["VESA M4 x 2, OAK to wedge", "M3 into the bezel inserts, 2 (wedge)"],
         notes=["OAK onto the wedge, wedge onto the bezel, Y-adapter into the OAK's USB-C.",
                "Fit the display into the head and connect its cable before the bezel closes the front.",
                "The display's hole pattern is approximate in the model: check it against the official drawing "
                "before printing the head."]),
    dict(title="Deck lid on the bench",
         bench=True, new=any_of(sel("RV-430", "RV-551", "RV-140", "RV-170")),
         off=lambda p: (0, 0, 0) if p["pn"] == "RV-430" else
         (0, 0, 0.09) if p["pn"] == "RV-551" else
         (0, 0, 0.10) if p["module"] == "RV-170" else
         (0, 0, 0.12),
         cam=(35, 20, (-0.03, 0.0, 0.33), 1.55),
         parts=["RV-430 deck plate", "RV-140 sensor tower: RV-420 posts, RV-301 head, RV-302 bezel, RV-303 wedge, "
                "RV-511 OAK-D Pro W, RV-514 Y-adapter, RV-552 display",
                "RV-170 LiDAR module: RV-304 pedestal, RV-512 LiDAR", "RV-551 E-stop", "HW-16 grommets, 3"],
         hw=["HW-06 M5 x 12 SHCS, 2 (head onto the post bores)",
             "HW-05 M4 x 8, tower and LiDAR pedestal into the deck grid (4 for the pedestal)",
             "HW-01 M2.5 inserts in the pedestal, 3 (LiDAR)",
             "HW-02 M3 inserts in the bezel, 2 (OAK wedge)"],
         notes=["Build the whole top as one unit: grommets, E-stop through its 22.3 mm cutout, LiDAR on its "
                "pedestal, then the tower with the head from the previous step.",
                "Run the tower, LiDAR and E-stop cables down through the deck ports and label them.",
                "This unit is the lid: it is what comes off to reach the electronics bay."]),
    dict(title="Close the lid",
         new=any_of(sel("RV-430", "RV-551", "RV-140", "RV-170")), off=lambda p: (0, 0, 0.22),
         cam=(35, 20, (0.0, 0.0, 0.25), 2.0),
         parts=["The deck lid, built on the bench"],
         hw=["HW-05 M4 x 8 + T-nut, deck into the top ring"],
         notes=["Hold the lid above the chassis, plug the tower, LiDAR and E-stop leads into the bay, then lower "
                "it onto the top ring and bolt it down.",
                "Push the drawer home, check the XT60 mates, press and release the E-stop, and check that each "
                "bumper switch clicks."]),
]

SERVICE = [  # job, what comes off in order, titles of the steps that show it
    ("Swap the battery", "Pull the drawer. No tools.", ["Battery drawer"]),
    ("Pi, ESP32, motor driver, power PCB", "Drawer out, unbolt the deck, lift the lid and set it beside the robot "
     "(service loops), or unplug the tower, LiDAR and E-stop leads.", ["Close the lid", "Electronics bay"]),
    ("Front caster or its springs", "Lid off (the M8 nyloc is inside, above the carriage), then the caster drops "
     "out through the pan.", ["Close the lid", "Casters"]),
    ("Rear caster", "Unscrew it from below. Nothing else.", ["Casters"]),
    ("Wheel or hub", "4 x M4 from outside.", ["Wheels"]),
    ("Motor or motor bracket", "Wheel off, hub off, then the 6 x M3 and the bracket leg.",
     ["Wheels", "Drive module on the bench"]),
    ("Side skin", "Wheel off on that side first.", ["Wheels", "Skins"]),
    ("Rear cliff sensor", "2 x M4 from outside.", ["Cliff sensors"]),
    ("Front cliff sensor or bumper switch", "Bumper off (2 shoulder bolts), then the cradle or bracket.",
     ["Bumper and charge pads", "Cliff sensors", "Bumper switches"]),
    ("Front or rear skin", "Cliff cradles first (they clamp the skin); for the front also the bumper, both "
     "switch brackets and the charge pad bracket.", ["Bumper and charge pads", "Bumper switches", "Cliff sensors"]),
    ("Charge pads", "Bumper off, then 2 x M4 through the front skin; each pad is 2 x M3.", ["Bumper and charge pads"]),
    ("Camera, Y-adapter or display", "Lid can stay on. Head bezel off.", ["Head on the bench"]),
    ("LiDAR or E-stop", "From the top. The E-stop nut is under the deck: lid off.", ["Deck lid on the bench"]),
]


def step_refs(titles):
    nums = {s["title"]: n for n, s in enumerate(STEPS, 1)}
    return ", ".join(str(nums[t]) for t in titles)


GAPS = [
    "The electronics bay sits under the battery drawer, so the most-worked-on parts need the drawer out and the "
    "lid off. Long service loops on the deck leads make that a two-minute job.",
    "Fasteners are not modelled. The HW counts in the BOM are estimates, and several are missing: the M2.5, M3 "
    "and M4 screws into the inserts, the tray screws through the pan, the LiDAR screws.",
    "The floor pan has no holes for the compute tray or driver mount.",
    "Approximate interfaces to measure before printing: display hole pattern (RV-552), ToF board holes (RV-513), "
    "LiDAR hole positions (RV-512), ESP32 board holes (RV-522).",
]


def layout(parts, step, upto):
    """Parts to draw for a step: (part, offset or None for grey)."""
    s = STEPS[step]
    new = [p for p in parts if s["new"](p)]
    if s.get("bench"):
        return [(p, np.asarray(s["off"](p), float)) for p in new]
    done = set()
    for k in range(upto):
        if not STEPS[k].get("bench"):
            done |= {id(p) for p in parts if STEPS[k]["new"](p)}
    new = [p for p in new if id(p) not in done]
    old = [p for p in parts if id(p) in done]
    return [(p, None) for p in old] + [(p, np.asarray(s["off"](p), float)) for p in new]


def add_arrow(pl, start, end):
    v = np.subtract(end, start)
    L = np.linalg.norm(v)
    if L < 0.02:
        return
    d = v / L
    a, b = np.asarray(start) + d * 0.012, np.asarray(end) - d * 0.012
    pl.add_mesh(pv.Line(a, b - d * 0.022).tube(radius=0.0022), color=ARROW, ambient=0.5)
    pl.add_mesh(pv.Cone(center=b - d * 0.011, direction=d, height=0.022, radius=0.0075, resolution=24),
                color=ARROW, ambient=0.5)


def render(parts, step, upto):
    s = STEPS[step]
    items = layout(parts, step, upto)
    pl = pv.Plotter(off_screen=True, window_size=(2200, 2000))
    pl.set_background("white")
    pl.enable_lightkit()
    groups = {}
    for p, off in items:
        if off is None:
            pl.add_mesh(p["mesh"], color=GREY, smooth_shading=True, split_sharp_edges=True, feature_angle=35,
                        ambient=0.30, diffuse=0.65, specular=0.05)
            continue
        metal = p["pn"] in METAL
        pl.add_mesh(p["mesh"].translate(off, inplace=False), color=p["rgb"], smooth_shading=True,
                    split_sharp_edges=True, feature_angle=35, ambient=0.18, diffuse=0.78,
                    specular=0.45 if metal else 0.18, specular_power=30 if metal else 12)
        pl.add_mesh(p["mesh"].translate(off, inplace=False).extract_feature_edges(40), color="#374151",
                    line_width=1.2)
        if np.linalg.norm(off) > 0:                     # parts of one module that move together
            groups.setdefault((p["module"] or p["pn"], tuple(np.round(off, 3))), []).append(p)
    for (_, off), ps in groups.items():                 # one arrow per cluster (keeps L/R and F/R copies apart)
        clusters = []
        for p in ps:
            for cl in clusters:
                if np.linalg.norm(np.mean([q["centre"] for q in cl], axis=0) - p["centre"]) < 0.08:
                    cl.append(p)
                    break
            else:
                clusters.append([p])
        for cl in clusters:
            c = np.mean([q["centre"] for q in cl], axis=0)
            add_arrow(pl, c + np.array(off), c)
    az, el, foc, dist = s["cam"]
    pos, foc = cam_at(foc, dist, el, az)
    pl.camera.position, pl.camera.focal_point, pl.camera.up = pos, foc, (0, 0, 1)
    pl.camera.view_angle = 26
    pl.reset_camera()                                   # keep the direction, fit everything in view
    pl.enable_anti_aliasing("ssaa")
    img = Image.fromarray(pl.screenshot(None, return_img=True)).convert("RGB")
    pl.close()
    bbox = Image.eval(img.convert("L"), lambda v: 255 if v < 248 else 0).getbbox()
    if bbox:
        img = img.crop(bbox)
    bw, bh = VIEW_W - 120, H - 300 - 110               # box under the title, above the footer
    k = min(bw / img.width, bh / img.height)
    return img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS)


def page(img, n, s):
    """The render on the left, step number, parts, hardware and notes on the right."""
    sheet = Image.new("RGB", (W, H), "white")
    bw, bh = VIEW_W - 120, H - 300 - 110
    sheet.paste(img, (60 + (bw - img.width) // 2, 300 + (bh - img.height) // 2))
    d = ImageDraw.Draw(sheet)
    x0, x1 = VIEW_W + 30, W - 60
    d.line([(VIEW_W, 60), (VIEW_W, H - 60)], fill="#e5e7eb", width=3)
    d.text((60, 50), f"{n}", font=font(150, True), fill=ARROW)
    d.text((60, 220), s["title"], font=font(52, True), fill="#111827")
    if s.get("bench"):
        d.text((60, 290), "on the bench", font=font(36), fill="#6b7280")
    y = 60
    fh, fb = font(34, True), font(29)
    chars = int((x1 - x0) / 15.5)

    def block(head, lines, bullet="\u2022 "):
        nonlocal y
        d.text((x0, y), head, font=fh, fill="#111827")
        y += 52
        for line in lines:
            for i, w in enumerate(textwrap.wrap(line, chars - 2)):
                d.text((x0, y), (bullet if i == 0 else "   ") + w, font=fb, fill="#374151")
                y += 40
            y += 10
        y += 24

    block("Parts", s["parts"])
    block("Hardware", s["hw"])
    block("Notes", s["notes"])
    assert y < H - 90, f"step {n} text overflows ({y} px)"
    d.text((60, H - 70), "RV-100 RoamView assembly guide", font=font(26), fill="#9ca3af")
    d.text((W - 260, H - 70), f"step {n} of {len(STEPS)}", font=font(26), fill="#9ca3af")
    return sheet


def markdown(path, files):
    L = ["# RV-100 assembly guide", "",
         "How the RoamView robot goes together, step by step, and how to take it apart for service. "
         "Generated by `Admin/build_scripts/assembly_guide.py` from the CAD meshes; edit the text in that "
         "script and rerun it rather than editing this file. `RV-100_assembly.mp4` shows the same steps "
         "animated (`assembly_video.py`).", "",
         "In each image the parts fitted in earlier steps are grey. The parts of the step are in colour, "
         "pulled out along the way they go in, with an orange arrow to where they sit. Coordinates follow the "
         "robot: x forward, y left, z up. Part numbers match the BOM (`Drawings/RV-100_BOM.csv`).", "",
         "## Before you start", "",
         "Melt the heat-set inserts into the printed parts first (HW-01 M2.5: Pi tray and LiDAR pedestal; "
         "HW-02 M3: driver mount and bezel; HW-03 M4: compute tray, rear caster riser). "
         "Drop the M8 nut into the rear caster riser and solder the XT60 plug onto the battery leads.", "",
         "Tools: 2, 2.5, 3 and 4 mm hex keys, 13 mm spanner (M8 nyloc), soldering iron with insert tips, "
         "small Phillips driver.", "", "## Assembly", ""]
    for n, (s, f) in enumerate(zip(STEPS, files), 1):
        L += [f"### {n}. {s['title']}" + (" (on the bench)" if s.get("bench") else ""), "",
              f"![Step {n}]({f})", "", "Parts:", ""] + [f"- {x}" for x in s["parts"]] + \
             ["", "Hardware:", ""] + [f"- {x}" for x in s["hw"]] + ["", "Notes:", ""] + \
             [f"- {x}" for x in s["notes"]] + [""]
    L += ["## Disassembly and service", "",
          "Taking the robot apart is the build in reverse: lid, bumper, charge pads, cliff and switch modules, "
          "wheels, skins, drawer, guides, drive modules, casters, bay, pan. Most jobs need much less:", "",
          "| Job | What comes off | Steps |", "|---|---|---|"]
    L += [f"| {a} | {b} | {step_refs(c)} |" for a, b, c in SERVICE]
    L += ["", "## Open points", ""] + [f"- {g}" for g in GAPS] + [""]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    print("wrote", os.path.basename(path))


def service_page():
    sheet = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(sheet)
    d.text((60, 50), "Disassembly and service", font=font(64, True), fill="#111827")
    d.text((60, 150), "Taking the robot apart is the build in reverse. Most jobs need much less:", font=font(32),
           fill="#4b5563")
    y = 220
    fb, fbb = font(26), font(26, True)
    for job, what, steps in SERVICE:
        lines = textwrap.wrap(what, 95)
        d.text((60, y), job, font=fbb, fill="#111827")
        for i, w in enumerate(lines):
            d.text((680, y + 36 * i), w, font=fb, fill="#374151")
        d.text((W - 300, y), ("steps " if len(steps) > 1 else "step ") + step_refs(steps), font=fb, fill=ARROW)
        y += 36 * max(1, len(lines)) + 14
    y += 24
    d.text((60, y), "Open points", font=font(38, True), fill="#111827")
    y += 58
    for g in GAPS:
        for i, w in enumerate(textwrap.wrap(g, 150)):
            d.text((60, y), ("\u2022 " if i == 0 else "   ") + w, font=fb, fill="#374151")
            y += 36
        y += 8
    assert y < H - 20, f"service page overflows ({y} px)"
    return sheet


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("steps", nargs="*", type=int, help="step numbers to render (default all)")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    parts = load_parts()
    files, pages = [], []
    for i, s in enumerate(STEPS):
        n = i + 1
        f = f"RV-100_step{n:02d}_{s['title'].replace(' ', '_')}.png"
        files.append(f)
        path = os.path.join(a.out, f)
        if not a.steps or n in a.steps:
            pg = page(render(parts, i, i), n, s)
            pg.save(path)
            print("wrote", f)
        if os.path.exists(path):
            pages.append(Image.open(path).convert("RGB"))
    markdown(os.path.join(a.out, "RV-100_Assembly_Guide.md"), files)
    pages.append(service_page())
    pdf = os.path.join(a.out, "RV-100_Assembly_Guide.pdf")
    pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=200)
    print("wrote", os.path.basename(pdf), len(pages), "pages")


if __name__ == "__main__":
    main()
