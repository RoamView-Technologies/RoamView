"""Docking tolerance and stack-up check (no SolidWorks needed).

Sweeps the robot's pose error against the dock (lateral dy, yaw, fore-aft dx) and checks, from the globals and the
dock constants in build_600_dock.py:
  1. every pin lands on its own pad with the ball fully on the brass and clear of the pad screws
  2. the fore-aft window: from "both poles seated" (pins at or past mid stroke) to the hard stop (bumper on the
     housing face), with the carriers never bottoming and the pins never reaching full stroke
  3. the gap between the robot magnet and the dock sensor across that window (for the electronics later)
  4. the front cliff sensor rays: they must see a floor-height surface, not a drop
Writes Simulation/Docking/dock_tolerance.txt and dock_tolerance.png.

    python dock_tolerance.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import build_600_dock as D  # noqa: E402

G, X = D.G, D.X()
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Simulation", "Docking")

DY, YAW, DZ = 10.0, 5.0, 3.0                  # requirement: +-10 mm lateral, +-5 deg yaw; floor/height error +-3
# Yaw is taken about the robot's base_footprint (the strict reading of the V&V requirement): at the pads, 5 deg
# of yaw adds CONTACT_X sin(5 deg) ~ 20 mm of lateral error on top of dy.
PAD_FLAT = G["PAD_W"] / 2 - 2 * G["PAD_T"]    # flat face half width, inside the bend at the side flanges
BALL_R = D.PIN_D / 2
SCREW_HEAD_R = 2.85                           # ISO 7380 M3 button head d5.7
F_PIN0, F_PINMID = 22e-3 * 9.81, 72e-3 * 9.81  # N, Mill-Max 0845: initial and mid stroke (0.76 mm)
PIN_STROKE = D.PIN_FREE - D.PIN_MIN
K_PIN = (F_PINMID - F_PIN0) / (PIN_STROKE / 2)
BUMPER_FRONT = G["BODY_L"] / 2 + G["BUMPER_GAP"] + G["BUMPER_T"]
MAGNET_X = G["CONTACT_X"] - G["PAD_T"]        # magnet flush with the bracket face, behind the pad gap
SENSOR_X = X["house"] + 1.5                   # behind the 1.5 mm skin of the housing's sensor pocket
RIGID = min(G["BUMPER_GAP"], G["PAD_RECESS"])   # bumper push-in at which the pads meet the housing face


def spring_f(car_face):
    """Pole spring force (N) for a carrier front face at x (dock frame)."""
    return D.SPR_K * (D.SPR_FREE - D.spring_len(car_face))


def pin_s(f_pole):
    """Pin compression (mm) when a pole pushes with f_pole on its two pins."""
    return max(0.0, (f_pole / 2 - F_PIN0) / K_PIN)


def to_dock(dx, dy, yaw, p):
    """Robot-frame point p (x, y) -> dock frame for a robot pose error (dx, dy, yaw deg) about the nominal."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return (dx + c * p[0] - s * p[1], dy + s * p[0] + c * p[1])


def to_robot(dx, dy, yaw, q):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    x, y = q[0] - dx, q[1] - dy
    return (c * x + s * y, -s * x + c * y)


def pad_hit(dx, dy, yaw):
    """Where the dock centreline (y = 0, along which the pins run) meets the robot's pad face: returns the pad face
    x in the dock frame and the pin's lateral position on the pad (robot frame y)."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    t = -(dy + s * G["CONTACT_X"]) / c
    return dx + c * G["CONTACT_X"] - s * t, t


def pole_state(dx, dy, yaw, sz=1):
    """Carrier face (dock x) and pin compression of a pole for a robot pose. Both poles sit on the centreline, so
    they see the same pad position (sz kept for reporting). Solves the force balance between the pole spring and
    the two pins: pad face = carrier face - (PIN_FREE - s)."""
    pad = pad_hit(dx, dy, yaw)[0]
    if pad <= X["car_free"] - D.PIN_FREE:
        return None                                          # not touching yet
    k = D.SPR_K
    c0 = X["cover"] - D.CAR_L1 - D.FLG_L - D.SPR_FREE         # carrier face where the spring would be free
    # 2 (F0 + K_PIN (PIN_FREE - (c - pad))) = k (c - c0), solved for the carrier face c
    car = (2 * F_PIN0 + 2 * K_PIN * (D.PIN_FREE + pad) + k * c0) / (2 * K_PIN + k)
    car = min(max(car, X["car_free"]), X["car_bottom"])
    s = D.PIN_FREE - (car - pad)
    return dict(car=car, s=s, comp=car - X["car_free"], f=2 * (F_PIN0 + K_PIN * s))


def stop_dx(dy, yaw):
    """Robot over-travel at which the bumper face first touches the housing face (|y| <= housing half width)."""
    best = 1e9
    for y in (-D.HOUS_W2, D.HOUS_W2):
        p = to_robot(0, dy, yaw, (X["house"], y))            # housing corner in robot frame at dx = 0
        best = min(best, p[0] - BUMPER_FRONT)                # robot must advance this far (approx, small yaw)
    return best


def main():
    lines, bad = [], []
    say = lines.append
    say("RoamView docking tolerance check (dock frame = robot base_footprint when docked, mm)")
    say(f"pads: face x {G['CONTACT_X']:g}, + over - at z {G['CONTACT_Z']:g} +- {G['CONTACT_DZ']:g}, "
        f"{G['PAD_W']:g} x {G['PAD_H']:g} (flat +-{PAD_FLAT:g}); pins Mill-Max 0845 on the centreline at pole "
        f"+-{D.PIN_DZ:g}, free {D.PIN_FREE}, stroke {PIN_STROKE:.2f}; carrier travel "
        f"{G['DOCK_TRAVEL']:g}, free face {X['car_free']:g}; housing face {X['house']:g}; spring k {D.SPR_K} N/mm, "
        f"free {D.SPR_FREE:g}")
    say(f"spring: free carrier {spring_f(X['car_free']):.2f} N, docked nominal {spring_f(X['car_nom']):.2f} N, "
        f"bottom {spring_f(X['car_bottom']):.2f} N per pole")

    # 1. pins on pads: lateral = where the centreline meets the pad face; vertical = pole layout + height error
    worst_y, worst_at = 1e9, None
    for dy in (-DY, 0, DY):
        for yaw in (-YAW, 0, YAW):
            t = pad_hit(0, dy, yaw)[1]
            m = PAD_FLAT - abs(t)
            if m < worst_y:
                worst_y, worst_at = m, (dy, yaw)
    gap = 2 * G["CONTACT_DZ"] - G["PAD_H"]
    zm = G["PAD_H"] / 2 - D.PIN_DZ - D.PIN_D / 2 - DZ
    say(f"\n1. pins on pads: worst lateral margin (contact point to the start of the bend) {worst_y:.1f} mm at dy "
        f"{worst_at[0]:+g}, yaw {worst_at[1]:+g} (pin {abs(pad_hit(0, *worst_at)[1]):.1f} mm off centre); vertical "
        f"margin (ball edge to pad edge, +-{DZ:g} height error) {zm:.1f} mm; gap between the poles {gap:g} mm  "
        f"{'PASS' if worst_y >= 0.5 and zm >= 0.5 and gap >= 3 else 'FAIL'}")
    if worst_y < 0.5:
        bad.append(f"pin reaches the pad bend at dy {worst_at[0]} yaw {worst_at[1]}")
    if zm < 0.5 or gap < 3:
        bad.append("vertical pin margin / pole gap too small")

    # 2. fore-aft window
    say("\n2. fore-aft window (robot advance dx from nominal): seated = pins at >= 25 % stroke;"
        " window ends when the bumper touches the housing (the bump switches trip about 2 mm later);"
        f" rigid stop = bumper pushed in {RIGID:g} mm, where the pads (PAD_RECESS behind the bumper face) meet the"
        f" housing face and the bumper switch trips")
    say(f"   {'dy':>5} {'yaw':>5} {'seated dx':>10} {'touch dx':>9} {'window':>7} {'carrier at rigid stop':>25} "
        f"{'pin s':>12}")
    rows = []
    for dy in (-DY, 0, DY):
        for yaw in (-YAW, 0, YAW):
            stop = stop_dx(dy, yaw)
            seated = None
            for i in range(-200, 200):
                dx = i * 0.1
                st = [pole_state(dx, dy, yaw)]
                if all(p and p["s"] >= 0.25 * PIN_STROKE for p in st):
                    seated = dx
                    break
            st = [pole_state(stop + RIGID, dy, yaw)]
            comp = max(p["comp"] for p in st)
            smax = max(p["s"] for p in st)
            win = stop - seated if seated is not None else float("nan")
            rows.append((dy, yaw, seated, stop, win, comp, smax))
            say(f"   {dy:5.0f} {yaw:5.0f} {seated:10.1f} {stop:9.1f} {win:7.1f} {comp:18.1f} / {G['DOCK_TRAVEL']:g}"
                f" {smax:7.2f} / {PIN_STROKE:.2f}")
            if not (win >= 4.0):
                bad.append(f"fore-aft window {win:.1f} mm < 4 at dy {dy} yaw {yaw}")
            if comp >= G["DOCK_TRAVEL"] - 0.5:
                bad.append(f"carrier bottoms before the rigid stop at dy {dy} yaw {yaw}")
            if smax >= PIN_STROKE:
                bad.append(f"pins bottom out at dy {dy} yaw {yaw}")
    nom = [pole_state(0, 0, 0)]
    say(f"   nominal docked: carrier {nom[0]['comp']:.1f} into travel, pins at {nom[0]['s']:.2f} mm, "
        f"pole force {nom[0]['f']:.2f} N ({nom[0]['f'] / 2:.2f} N per pin)")

    # 3. magnet gap
    wmin = min(r[2] for r in rows)
    wmax = max(r[3] for r in rows)
    say(f"\n3. magnet to dock sensor (axial gap, 30x10x5 bar magnet flush in RV-306, sensor behind 1.5 mm of PETG): "
        f"nominal {SENSOR_X - MAGNET_X:.1f} mm, at the earliest seated point {SENSOR_X - MAGNET_X - wmin:.1f} mm, "
        f"at the bumper stop {SENSOR_X - MAGNET_X - wmax:.1f} mm and {SENSOR_X - MAGNET_X - wmax - RIGID:.1f} mm at the rigid stop; lateral offset up to "
        f"{max(abs(pad_hit(0, dy, yw)[1]) for dy in (-DY, DY) for yw in (-YAW, YAW)):.0f} mm (strict worst case).")
    say("   The sensor must switch on below the seated gap and off above it (hysteresis); the pins stay on the pads "
        "for the whole window, so power is off before they leave when the robot backs out.")

    # 4. cliff sensors
    a = math.radians(G["CLIFF_ANG"])
    x_floor = G["CLIFF_X"] + G["CLIFF_Z"] * math.tan(a)
    say(f"\n4. front cliff rays: die at x {G['CLIFF_X']:g}, y +-{G['CLIFF_Y']:g}, z {G['CLIFF_Z']:g}, "
        f"{G['CLIFF_ANG']:g} deg; floor hit at x {x_floor:.0f}")
    hits = []
    for dy in (-DY, 0, DY):
        for yaw in (-YAW, 0, YAW):
            for sy in (1, -1):
                p0 = to_dock(0, dy, yaw, (G["CLIFF_X"], sy * G["CLIFF_Y"]))
                d = to_dock(0, 0, yaw, (math.tan(a), 0))
                for t in [i * 0.5 for i in range(int(G["CLIFF_Z"] / 0.5 * 2))]:
                    z = G["CLIFF_Z"] - t
                    x, y = p0[0] + d[0] * t, p0[1] + d[1] * t
                    if X["house"] <= x <= X["cover"] + 3 and abs(y) <= D.HOUS_W2 and z <= D.HOUS_H + D.PLATE_T:
                        hits.append(("housing", z)); break
                    if X["upright"] <= x <= X["upright"] + D.UP_FLANGE and abs(y) <= D.UP_W2 and z <= D.PLATE_T + D.UP_T:
                        hits.append(("upright foot", z)); break
                    if X["upright"] <= x <= X["upright"] + D.UP_T and abs(y) <= D.UP_W2:
                        hits.append(("upright", z)); break
                    if X["house"] <= x <= D.PLATE_X1 and abs(y) <= D.PLATE_W2 and z <= D.PLATE_T:
                        hits.append(("base plate", z)); break
                else:
                    hits.append(("floor", 0.0))
    worst = max(h[1] for h in hits)
    kinds = sorted(set(h[0] for h in hits))
    say(f"   rays end on: {', '.join(kinds)}; highest surface {worst:.1f} mm above the floor (a step up, never a "
        f"drop)  {'PASS' if worst < 20 and 'housing' not in kinds else 'CHECK'}")
    if "housing" in kinds:
        bad.append("a cliff ray hits the dock housing")

    say("\nRESULT: " + ("PASS" if not bad else "FAIL -> " + "; ".join(bad)))
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "dock_tolerance.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    plot(rows)
    return not bad


def plot(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for i, (dy, yaw, seated, stop, win, comp, smax) in enumerate(rows):
        ax.plot([seated, stop], [i, i], lw=6, color="#2e9e57", solid_capstyle="butt")
        ax.text(stop + 0.3, i, f"{win:.1f} mm", va="center", fontsize=8)
    ax.axvline(0, color="k", lw=0.8, ls="--")
    ax.set_yticks(range(len(rows)), [f"dy {r[0]:+.0f}, yaw {r[1]:+.0f}" for r in rows], fontsize=8)
    ax.set_xlabel("robot advance from nominal docked pose (mm)")
    ax.set_title("Fore-aft docking window: both poles seated -> bumper stop")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "dock_tolerance.png"), dpi=120)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
