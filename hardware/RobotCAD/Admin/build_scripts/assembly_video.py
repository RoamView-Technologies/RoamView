"""Animated assembly and disassembly of RV-100: the build step by step, the common service jobs, then a full teardown.

    python assembly_video.py                    # Drawings/Assembly_Guide/RV-100_assembly.mp4, 1080p 30 fps
    python assembly_video.py --test 12 40 77    # stills of those seconds only, to check framing
    python assembly_video.py --draft            # 960x540, 15 fps, fast preview

The build order, offsets and cameras come from STEPS in assembly_guide.py, so the video and the printed guide
always show the same thing. Parts fly in from where the guide draws them; sub-assemblies built "on the bench"
come together at their staging position first, then go in as one unit.

Geometry is the per-component STLs from export_fov_stl.py. Run it with the Admin\\.venv
Python (requirements.txt), or through rebuild.py.
"""
import argparse
import math
import os
import sys

import imageio.v2 as imageio
import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from assembly_guide import ARROW, METAL, OUT, STEPS, cam_at, font, load_parts, sel  # noqa: E402
from rvbuild.video import Chunk, encoder_name, movie_kwargs  # noqa: E402

SHORT = {   # one line under each step title
    "Frame": "2020 extrusion and 24 corner brackets. Load the T-nuts now.",
    "Floor pan": "From below, M4 into the bottom ring.",
    "Electronics bay": "Pi 5, ESP32, motor driver and power PCB sit on the pan. Wire them now.",
    "Casters": "Front: sprung housing from above, caster from below. Rear: screws in from below.",
    "Drive module on the bench": "Motor into its bracket with 6 x M3, hub onto the shaft.",
    "Drive modules": "In from the side, bracket leg onto the bottom rail. Wheels come later.",
    "Drawer guides": "Onto the front and rear MidCross members.",
    "Battery drawer": "Slides in from the rear. The XT60 plugs itself in.",
    "Skins": "Side skins go on before the wheels.",
    "Wheels": "4 x M4 per wheel onto the hub.",
    "Cliff sensors": "One per corner, 2 x M4 through the skin into the MidCross.",
    "Bumper switches": "Slotted brackets: the click point is set with the bumper on.",
    "Bumper and charge pads": "Charge pads through the front skin, then the bumper on two guide pins.",
    "Head on the bench": "Camera on its 5 deg wedge, bezel and display into the head.",
    "Deck lid on the bench": "E-stop, LiDAR and tower on the deck: one lid unit.",
    "Close the lid": "Plug the deck leads into the bay, lower the lid, bolt it down.",
}
MIRROR_Y = {"Drive module on the bench"}       # bench offsets drawn for the left side only: mirror for the right


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# --------------------------------------------------------------------------------------------- the timeline
class Seg:
    """One shot: camera move, then parts move, then a hold. moves: [(part index, from offset, to offset)]."""

    def __init__(self, section, title, sub, az, el, moves, num=None, frame="all", cam_t=0.8, move_t=1.9,
                 hold_t=0.8, show=(), hide=(), drift=1.5):
        self.section, self.title, self.sub, self.num = section, title, sub, num
        self.az, self.el, self.moves, self.frame = az, el, moves, frame
        self.cam_t, self.move_t, self.hold_t, self.drift = cam_t, move_t, hold_t, drift
        self.show, self.hide = set(show), set(hide)

    @property
    def dur(self):
        return self.cam_t + self.move_t + self.hold_t


def assembly_segments(parts):
    """Turn STEPS into shots. Each part gets the chain of bench offsets it passes through before it goes in."""
    n = len(parts)
    install = {}                                   # part -> index of the non-bench step that fits it
    for i, s in enumerate(STEPS):
        if not s.get("bench"):
            for k in range(n):
                if k not in install and s["new"](parts[k]):
                    install[k] = i

    def bench_off(i, p):
        o = np.asarray(STEPS[i]["off"](p), float)
        if STEPS[i]["title"] in MIRROR_Y:
            o[1] *= np.sign(p["centre"][1])
        return o

    chain = {}                                     # part -> [(step, offset)] in order, install step last
    for k, i in install.items():
        p = parts[k]
        benches, j = [], i - 1
        while j >= 0 and STEPS[j].get("bench"):
            pns = {q["pn"] for q in parts if STEPS[j]["new"](q)}
            if p["pn"] in pns:
                benches.insert(0, j)
            j -= 1
        chain[k] = [(b, bench_off(b, p)) for b in benches] + [(i, np.asarray(STEPS[i]["off"](p), float))]

    segs = []
    for i, s in enumerate(STEPS):
        moves, show = [], []
        for k, ch in chain.items():
            steps = [st for st, _ in ch]
            if i not in steps:
                continue
            pos = steps.index(i)
            start = sum((o for _, o in ch[pos:]), np.zeros(3))
            end = start - ch[pos][1]
            moves.append((k, start, end))
            if pos == 0:
                show.append(k)
        segs.append(Seg("Assembly", s["title"], SHORT[s["title"]], s["cam"][0], s["cam"][1], moves, num=i + 1,
                        show=show))
    return segs


def service_segments(parts):
    idx = lambda f: [k for k, p in enumerate(parts) if f(p)]            # noqa: E731
    drawer = idx(sel("RV-130"))
    lid = idx(sel("RV-430", "RV-551", "RV-140", "RV-170"))
    wheelL = idx(sel("RV-503", side=1))
    motorL = idx(lambda p: sel("RV-110", side=1)(p) and p["pn"] != "RV-503")
    bumper = idx(sel("RV-305"))
    front_mods = idx(any_front)
    caster_r = idx(lambda p: p["pn"] == "RV-504" and p["module"] == "RV-125")
    Z = np.zeros(3)

    def mv(ks, a, b):
        return [(k, np.asarray(a, float), np.asarray(b, float)) for k in ks]

    out_d, up, aside = (-0.30, 0, 0), (0, 0, 0.28), (0, 0.50, -0.178)
    S = "Service"
    return [
        Seg(S, "Swap the battery", "Pull the drawer out of the rear. No tools.", -140, 22, mv(drawer, Z, out_d)),
        Seg(S, "Swap the battery", "Push it home: the XT60 plugs itself in.", -140, 22, mv(drawer, out_d, Z),
            cam_t=0.2),
        Seg(S, "Reach the electronics", "Drawer out first.", 35, 28, mv(drawer, Z, out_d)),
        Seg(S, "Reach the electronics", "Unbolt the deck and lift the whole lid: tower, LiDAR and E-stop.", 35, 28,
            mv(lid, Z, up), cam_t=0.2),
        Seg(S, "Reach the electronics", "Set it beside the robot on its service loops.", 50, 30,
            mv(lid, up, aside)),
        Seg(S, "Reach the electronics", "Pi 5, ESP32, motor driver and power PCB are open from the top.", -35, 58,
            [], frame="bay", move_t=0.6, hold_t=1.6),
        Seg(S, "Reach the electronics", "Lid back on, drawer back in.", 40, 26,
            mv(lid, aside, up) + mv(drawer, out_d, out_d)),
        Seg(S, "Reach the electronics", "Lid back on, drawer back in.", 40, 26, mv(lid, up, Z) + mv(drawer, out_d, Z),
            cam_t=0.2),
        Seg(S, "Change a motor", "Wheel off: 4 x M4.", 30, 16, mv(wheelL, Z, (0, 0.16, 0))),
        Seg(S, "Change a motor", "Then the bracket leg: the module slides out the side.", 30, 16,
            mv(motorL, Z, (0, 0.20, 0)) + mv(wheelL, (0, 0.16, 0), (0, 0.16, 0)), cam_t=0.2),
        Seg(S, "Change a motor", "Back in the same way.", 30, 16,
            mv(motorL, (0, 0.20, 0), Z) + mv(wheelL, (0, 0.16, 0), Z), cam_t=0.2),
        Seg(S, "Front cliff sensor or bump switch", "The bumper comes off first: 2 shoulder bolts.", 38, 14,
            mv(bumper, Z, (0.16, 0, 0))),
        Seg(S, "Front cliff sensor or bump switch", "Each cradle or bracket is held by M4 into the MidCross.", 38, 14,
            mv(front_mods, Z, (0.08, 0, 0)) + mv(bumper, (0.16, 0, 0), (0.16, 0, 0)), cam_t=0.2),
        Seg(S, "Front cliff sensor or bump switch", "Back in the same way, then reset the switch click points.", 38,
            14, mv(front_mods, (0.08, 0, 0), Z) + mv(bumper, (0.16, 0, 0), Z), cam_t=0.2),
        Seg(S, "Rear caster", "Unscrews from below. Nothing else comes off.", -150, 10,
            mv(caster_r, Z, (0, 0, -0.10))),
        Seg(S, "Rear caster", "Unscrews from below. Nothing else comes off.", -150, 10,
            mv(caster_r, (0, 0, -0.10), Z), cam_t=0.2),
    ]


def any_front(p):
    return p["module"] in ("RV-180", "RV-182") and p["centre"][0] > 0


def teardown_segments(asm):
    """The build in reverse, quicker: every shot played backwards, parts vanish where they first appeared."""
    out = []
    for s in reversed(asm):
        out.append(Seg("Disassembly", s.title, "The build in reverse.", s.az, s.el,
                       [(k, b, a) for k, a, b in s.moves], num=s.num, frame=s.frame, cam_t=0.45, move_t=1.0,
                       hold_t=0.15, hide=s.show, drift=0))
    return out


# --------------------------------------------------------------------------------------------- rendering
def bounds_of(parts, ks, offs):
    pts = []
    for k in ks:
        lo, hi = parts[k]["tm"].bounds
        o = offs.get(k, np.zeros(3))
        pts += [lo + o, hi + o]
    pts = np.array(pts)
    return pts.min(axis=0), pts.max(axis=0)


def plan_cameras(parts, segs, aspect, fov):
    """Target camera (az, el, focal, dist) for every shot, framed on what the shot needs to show."""
    offs, vis = {}, set()
    for s in segs:
        vis |= s.show
        starts = {k: a for k, a, _ in s.moves}
        ends = {k: b for k, _, b in s.moves}
        if s.frame == "moving":
            ks = list(starts)
        elif s.frame == "bay":                      # everything still on the robot, not the lid set aside
            ks = [k for k in vis if not (parts[k]["module"] in ("RV-140", "RV-170")
                                          or parts[k]["pn"] in ("RV-430", "RV-551"))]
        else:
            ks = list(vis)
        boxes = [bounds_of(parts, ks, {**offs, **starts}), bounds_of(parts, ks, {**offs, **ends})]
        lo = np.min([b[0] for b in boxes], axis=0)
        hi = np.max([b[1] for b in boxes], axis=0)
        focal = (lo + hi) / 2
        # distance that fits the box: project its corners onto the view plane
        e, a = math.radians(s.el), math.radians(s.az)
        d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        right = np.cross((0, 0, 1), d)
        right /= np.linalg.norm(right)
        upv = np.cross(d, right)
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - focal
        half_w = np.abs(corners @ right).max()
        half_h = np.abs(corners @ upv).max()
        depth = np.abs(corners @ d).max()
        t = math.tan(math.radians(fov) / 2)
        dist = max(half_h / 0.78 / t, half_w / (t * aspect)) * 1.08 + 0.35 * depth
        focal = focal + upv * dist * t * 0.14          # push the subject down, clear of the caption
        s.cam = (s.az, s.el, focal, dist)
        offs.update(ends)
        vis -= s.hide


def lerp_cam(c0, c1, u):
    az0, az1 = c0[0], c1[0]
    daz = (az1 - az0 + 180) % 360 - 180
    return (az0 + daz * u, c0[1] + (c1[1] - c0[1]) * u, np.asarray(c0[2]) + (np.asarray(c1[2]) - c0[2]) * u,
            c0[3] + (c1[3] - c0[3]) * u)


def caption(img, seg, t_seg, size, total_steps):
    W, H = size
    k = W / 1920
    d = ImageDraw.Draw(img, "RGBA")
    fade = min(1.0, t_seg / 0.35)
    a = int(255 * fade)
    x, y = int(70 * k), int(60 * k)
    d.text((x, y), seg.section.upper(), font=font(int(30 * k), True), fill=(234, 88, 12, a))
    head = (f"{seg.num}  " if seg.num else "") + seg.title
    d.text((x, y + int(44 * k)), head, font=font(int(64 * k), True), fill=(17, 24, 39, a))
    d.text((x, y + int(128 * k)), seg.sub, font=font(int(34 * k)), fill=(75, 85, 99, a))
    if seg.num:                                    # progress along the build
        bx, by, bw = x, H - int(70 * k), int(520 * k)
        d.rounded_rectangle([bx, by, bx + bw, by + int(10 * k)], radius=int(5 * k), fill=(229, 231, 235, 255))
        d.rounded_rectangle([bx, by, bx + int(bw * seg.num / total_steps), by + int(10 * k)], radius=int(5 * k),
                            fill=(234, 88, 12, 255))
        d.text((bx + bw + int(20 * k), by - int(14 * k)), f"step {seg.num} of {total_steps}",
               font=font(int(26 * k)), fill=(107, 114, 128, 255))
    d.text((W - int(430 * k), H - int(84 * k)), "RV-100 RoamView", font=font(int(28 * k), True),
           fill=(156, 163, 175, 255))
    return img


def card(size, title, sub):
    W, H = size
    k = W / 1920
    img = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(img)
    f1, f2 = font(int(84 * k), True), font(int(38 * k))
    tw = d.textlength(title, font=f1)
    d.text(((W - tw) / 2, H / 2 - int(90 * k)), title, font=f1, fill="#111827")
    sw = d.textlength(sub, font=f2)
    d.text(((W - sw) / 2, H / 2 + int(20 * k)), sub, font=f2, fill="#4b5563")
    d.rectangle([W / 2 - int(60 * k), H / 2 - int(120 * k), W / 2 + int(60 * k), H / 2 - int(112 * k)], fill=ARROW)
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=os.path.join(OUT, "RV-100_assembly.mp4"))
    ap.add_argument("--draft", action="store_true", help="960x540 at 15 fps")
    ap.add_argument("--chunk", default=None, help="I/K: render only the I-th of K equal frame ranges (rebuild.py)")
    ap.add_argument("--test", nargs="*", type=float, help="write stills at these times (s) instead of the video")
    a = ap.parse_args()
    size, fps = ((960, 540), 15) if a.draft else ((1920, 1080), 30)
    fov = 28

    parts = load_parts()
    asm = assembly_segments(parts)
    srv = service_segments(parts)
    tear = teardown_segments(asm)
    segs = asm + srv + tear
    plan_cameras(parts, segs, size[0] / size[1], fov)
    nsteps = len(STEPS)

    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("#eef1f5", top="#ffffff")
    pl.enable_lightkit()
    actors = []
    for p in parts:
        metal = p["pn"] in METAL
        act = pl.add_mesh(p["mesh"], color=p["rgb"], smooth_shading=True, split_sharp_edges=True, feature_angle=35,
                          ambient=0.18, diffuse=0.78, specular=0.45 if metal else 0.18,
                          specular_power=30 if metal else 12)
        act.SetVisibility(False)
        actors.append(act)
    pl.camera.view_angle = fov
    pl.enable_anti_aliasing("ssaa")

    # shot list with absolute times; cards at the start, between sections and at the end
    shots, t = [], 0.0
    intro = ("card", 2.5, "RV-100 assembly and disassembly", "How the RoamView robot goes together and comes apart")
    shots.append((t, intro)); t += intro[1]                                                # noqa: E702
    for i, s in enumerate(segs):
        if s is srv[0]:
            c = ("card", 2.0, "Service", "The common jobs, and what has to come off for each")
            shots.append((t, c)); t += c[1]                                                # noqa: E702
        if s is tear[0]:
            c = ("card", 2.0, "Full teardown", "The build in reverse")
            shots.append((t, c)); t += c[1]                                                # noqa: E702
        shots.append((t, s)); t += s.dur                                                   # noqa: E702
    outro = ("card", 2.5, "RV-100 RoamView", "Assembly guide: Drawings/Assembly_Guide")
    shots.append((t, outro)); t += outro[1]                                                # noqa: E702
    total = t
    print(f"{len(segs)} shots, {total:.1f} s")

    # replay the state (offsets, visibility, camera) shot by shot
    def state_at(T):
        offs, vis = {}, set()
        cam = None
        for t0, s in shots:
            if isinstance(s, tuple):
                if T < t0 + s[1]:
                    return ("card", s), offs, vis, cam, 0
                continue
            prev = cam or s.cam
            end_cam = (s.cam[0] + s.drift * (s.move_t + s.hold_t), *s.cam[1:])
            if T < t0 + s.dur:
                ts = T - t0
                vis |= s.show
                u = ease((ts - s.cam_t) / s.move_t)
                for k, a0, b0 in s.moves:
                    offs[k] = a0 + (b0 - a0) * u
                if ts < s.cam_t:
                    c = lerp_cam(prev, s.cam, ease(ts / s.cam_t))
                else:
                    c = (s.cam[0] + s.drift * (ts - s.cam_t), *s.cam[1:])
                if ts >= s.cam_t + s.move_t:
                    vis -= s.hide
                return s, offs, vis, c, ts
            vis |= s.show
            for k, _, b0 in s.moves:
                offs[k] = b0
            vis -= s.hide
            cam = end_cam
        return None, offs, vis, cam, 0

    def frame(T):
        s, offs, vis, c, ts = state_at(T)
        if s is None or isinstance(s, tuple):
            kind = s[1] if s else outro
            return card(size, kind[2], kind[3])
        for k, act in enumerate(actors):
            act.SetVisibility(k in vis)
            act.SetPosition(*offs.get(k, (0.0, 0.0, 0.0)))
        pos, foc = cam_at(c[2], c[3], c[1], c[0])
        pl.camera.position, pl.camera.focal_point, pl.camera.up = pos, foc, (0, 0, 1)
        pl.camera.view_angle = fov
        pl.reset_camera_clipping_range()
        pl.render()
        img = Image.fromarray(pl.screenshot(None, return_img=True)).convert("RGB")
        return caption(img, s, ts, size, nsteps)

    if a.test is not None:
        for t0, s in shots:
            print(f"{t0:6.1f} s  " + (s[2] if isinstance(s, tuple) else f"{s.section}: {s.title} | {s.sub}"))
        for T in a.test:
            p = os.path.join(os.environ.get("TEMP", "."), f"rv_video_{T:05.1f}s.png")
            frame(T).save(p)
            print("wrote", p)
        pl.close()
        return

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    w = imageio.get_writer(a.out, fps=fps, macro_block_size=8, **movie_kwargs())
    print("encoder:", encoder_name(), flush=True)
    n = int(total * fps)
    chunk = Chunk.parse(a.chunk, n)
    for i in range(chunk.lo, chunk.hi):
        w.append_data(np.asarray(frame(i / fps)))
        if i % (fps * 10) == 0:
            print(f"{i / fps:6.1f} s / {total:.1f} s", flush=True)
    w.close()
    pl.close()
    print("wrote", a.out, f"{os.path.getsize(a.out) / 1e6:.1f} MB, {n} frames")


if __name__ == "__main__":
    main()
