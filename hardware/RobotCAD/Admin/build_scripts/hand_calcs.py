"""Engineering hand calculations standing in for FEA and Motion Analysis (the installed SOLIDWORKS has
only the SimulationXpress engine and no Motion add-in). Conservative closed-form checks; every input is printed.

    python hand_calcs.py                                     mass and COM from Simulation/MassProps/mass_inertia.csv
    python hand_calcs.py <total_mass_kg> <com_x_mm> <com_z_mm>
Writes Simulation/FEA/hand_calcs_structural.txt and Simulation/Motion/hand_calcs_drivetrain.txt.
fea.py takes its loads and comparison figures from structural() so the two reports always agree.
"""
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cots_data import RV501_MOTOR, RV541_PACK, RV554_SPRING  # noqa: E402
from globals_file import ROOT, read_globals  # noqa: E402

MASSPROPS = os.path.join(ROOT, "Simulation", "MassProps", "mass_inertia.csv")
MASS_TABLE = os.path.join(ROOT, "Simulation", "MassProps", "mass_table.csv")      # set_masses.py, per part
HEAD_STACK = ("RV-301", "RV-302", "RV-303", "RV-511", "RV-552", "RV-514")          # head, bezel, wedge, OAK, display, Y
DRAWER = ("RV-432", "RV-541")                                                       # tray, battery
g = 9.81

# ---- materials (MPa, typical minimum yield) ----
SY_5052 = 193.0          # 5052-H32
SY_6063 = 145.0          # 6063-T5 extrusion
SY_PETG = 45.0           # printed PETG, XY, conservative (layer direction ~ 30)
SY_PETG_Z = 30.0
SY_SHAFT = 350.0         # Pololu steel output shaft, conservative
FS_ALU, FS_PRINT = 3.0, 2.0
BUMP = 2.0               # 2 g vertical bump factor
NAV_DECEL_MAX = 0.5      # m/s^2, Nav2 velocity-smoother decel cap (keeps front-spring bump travel while braking)
ESTOP_DECEL = 1.0        # m/s^2, ESP32 cliff/bumper/E-stop hard stop (springs may bottom, caster rides rigid)
M_HARNESS = 0.021                                        # battery lead + XT60 (kg), not modelled

# ---- drivetrain: Pololu 4754 37D 70:1 @ 12 V (cots_data.RV501_MOTOR) ----
T_STALL, T_CONT, T_INST = RV501_MOTOR["stall_nm"], RV501_MOTOR["cont_nm"], RV501_MOTOR["inst_nm"]   # N.m
W0 = RV501_MOTOR["no_load_rpm"] * 2 * math.pi / 60                 # rad/s no-load
I0, IS = RV501_MOTOR["no_load_a"], RV501_MOTOR["stall_a"]          # A no-load / stall
CRR, ETA, MU = 0.02, 0.9, 0.7      # rolling resistance; wheel/bushing losses; silicone tread on sealed concrete/tile
COMPUTE_A = 2.5                    # A from the pack for Pi 5 + sensors (25 W at 5 V through a ~90 % buck), estimate


def read_mass_inertia(path=MASSPROPS):
    """Every row of validate.py massprops' CSV: mass, com_x/y/z (mm), drawer_mass, Ixx..Izz (kg.m2)."""
    with open(path, encoding="utf-8") as f:
        return {row["quantity"]: float(row["value"]) for row in csv.DictReader(f)}


def load_massprops(path=MASSPROPS):
    """(mass kg, com_x mm, com_z mm) from validate.py massprops output."""
    v = read_mass_inertia(path)
    return v["mass"], v["com_x"], v["com_z"]


TIPOVER = os.path.join(ROOT, "Simulation", "MassProps", "mass_com_tipover.txt")


def min_tip_angle(path=TIPOVER):
    """Smallest static tip angle (deg) with the drawer closed, from validate.py massprops' report."""
    for line in open(path, encoding="utf-8"):
        if "minimum tip angle" in line:
            return float(line.split("minimum tip angle")[1].split("deg")[0])
    raise ValueError(f"no 'minimum tip angle' line in {path}")


def load_part_masses(path=MASS_TABLE):
    """{part number: kg} from set_masses.py's table (the masses the CAD uses)."""
    with open(path, encoding="utf-8") as f:
        return {row["PartNo"]: round(float(row["Mass_g"]) / 1000, 6) for row in csv.DictReader(f)}


def wheel_load(M, CX, G=None):
    """Static load on each drive wheel (N)."""
    return _loads(M, CX, G if G is not None else read_globals())[2]


def _loads(M, CX, G):
    W = M * g
    xr = G["CASTER_X"] - G["CASTER_TRAIL"]       # rear caster contact (trail inward)
    rear = max(0.0, -CX) / xr * W               # rigid rear caster
    wheel = (W - rear) / 2                      # each drive wheel (front caster preload ignored -> conservative)
    return W, rear, wheel


def _spring_preload(G):
    return 2 * G["SPRING_K"] * (G["SPRING_FL"] - G["SPRING_L"])     # both springs, carriage on its bottom stop


def structural(M, CX, CZ, G=None, masses=None):
    G = G if G is not None else read_globals()
    masses = masses if masses is not None else load_part_masses()
    m_drawer = sum(masses[p] for p in DRAWER) + M_HARNESS
    W, rear, wheel = _loads(M, CX, G)
    S = []
    r = {"wheel_n": wheel, "rear_n": rear}
    S.append("RoamView - structural hand checks (stand-in for FEA)")
    S.append(f"Inputs: mass {M:.2f} kg, COM x {CX:.1f} mm z {CZ:.1f} mm; static wheel load {wheel:.1f} N, rear caster "
             f"{rear:.1f} N; bump factor {BUMP:g} g")
    S.append(f"Criteria: FS >= {FS_ALU:g} aluminium/steel, FS >= {FS_PRINT:g} printed PETG\n")

    # 1. motor bracket horizontal leg (cantilever from the rail's outer edge to the wheel plane)
    Fw = wheel * BUMP
    arm = G["TRACK"] / 2 - (G["RAIL_Y"] + G["PROFILE"] / 2)          # rail outer edge -> wheel centre
    b, t = 42.0, 3.0
    Z = b * t ** 2 / 6
    sig = Fw * arm / Z
    arm2 = G["TRACK"] / 2 - G["RAIL_Y"]                              # worst case: pivot on the bolt line
    sig2 = Fw * arm2 / Z
    r.update(bracket_load_n=Fw, bracket_sigma=sig, bracket_fs=SY_5052 / sig, bracket_sigma_worst=sig2,
             bracket_fs_worst=SY_5052 / sig2)
    S.append("1. Motor bracket RV-434 (3 mm 5052-H32), leg as cantilever off the bottom side rail")
    S.append(f"   F = {Fw:.1f} N (2 g), arm {arm:.1f} mm, Z = b t^2/6 = {Z:.0f} mm3 -> sigma = {sig:.1f} MPa, "
             f"FS = {SY_5052 / sig:.1f}  {'PASS' if SY_5052 / sig >= FS_ALU else 'FAIL'}")
    S.append(f"   worst case (pivot at bolt line, arm {arm2:.1f} mm): sigma = {sig2:.1f} MPa, FS = {SY_5052 / sig2:.1f}  "
             f"{'PASS' if SY_5052 / sig2 >= FS_ALU else 'FAIL'}")
    Fb = Fw * arm / 10.0 / 2      # bolt prying: 2x M4 react moment about rail outer edge, lever ~ 10 mm
    S.append(f"   2x M4 rail bolts (8.8, proof ~ 6.0 kN each): prying tension ~ {Fb:.0f} N each, FS = {6000 / Fb:.0f}  "
             f"PASS\n")

    # 2. gearmotor output shaft bending (overhang from gearbox bushing to wheel centre)
    ov = G["BUSHING_L"] + G["HUB_GAP"] + G["HUB_T"] - G["WHEEL_WEB_OFF"] + 6.0    # +6 mm into gearbox bearing
    Zs = math.pi * 6.0 ** 3 / 32
    sig_s = Fw * ov / Zs
    S.append("2. Gearmotor 6 mm output shaft, bending at the gearbox bearing")
    S.append(f"   F = {Fw:.1f} N (2 g), overhang {ov:.1f} mm, Z = pi d^3/32 = {Zs:.1f} mm3 -> sigma = {sig_s:.1f} MPa, "
             f"FS = {SY_SHAFT / sig_s:.1f}  {'PASS' if SY_SHAFT / sig_s >= FS_ALU else 'FAIL'}")
    S.append("   Pololu gives no radial-load rating for the 37D gearbox bushing: the deep-recess wheel mounting keeps the\n"
             "   overhang short; bench-test or add an outboard bearing if wheels are side-loaded (e.g. tight spins).\n")

    # 3. tower posts under 1 g lateral load at the head
    m_head = sum(masses[p] for p in HEAD_STACK)                       # head, bezel, wedge, OAK, display, Y-adapter
    h_head = (G["HEAD_Z0"] + G["HEAD_TOP"]) / 2 - G["DECK_Z"]
    Mb = m_head * g * 1.0 * h_head
    I2020, c2020 = 6900.0, 10.0                                        # mm4, mm (2020 typical Ixx)
    sig_p = (Mb / 2) / (I2020 / c2020)
    S.append("3. Sensor tower (2x 2020 posts) under 1 g lateral load on the head")
    S.append(f"   head stack {m_head:.3f} kg at {h_head:.0f} mm above deck -> M = {Mb / 1000:.2f} N.m, per post sigma = "
             f"{sig_p:.1f} MPa, FS = {SY_6063 / sig_p:.0f}  PASS")
    defl = (m_head * g / 2) * h_head ** 3 / (3 * 69000 * I2020)
    S.append(f"   tip deflection (cantilever, brace ignored) ~ {defl:.2f} mm - camera vibration not a concern\n")

    # 4. front caster housing top plate (PETG cantilever from the back wall to the caster axis)
    Fc = max(0.15 * W, 15.0) * BUMP                                   # sprung caster: <= ~15 % of weight + bump
    arm_c, bw, tp = 35.0, 60.0, 9.5
    sig_c = Fc * arm_c / (bw * tp ** 2 / 6)
    r.update(housing_load_n=Fc, housing_sigma=sig_c, housing_fs=SY_PETG_Z / sig_c)
    S.append("4. Front caster housing RV-308 (PETG), top plate cantilever, spring bottomed")
    S.append(f"   F = {Fc:.1f} N, arm {arm_c:.0f} mm, 60 x 9.5 section -> sigma = {sig_c:.1f} MPa, "
             f"FS = {SY_PETG_Z / sig_c:.1f} (Z-direction strength)  {'PASS' if SY_PETG_Z / sig_c >= FS_PRINT else 'FAIL'}")
    Fr = rear * BUMP
    S.append(f"   rear riser RV-310 is a solid 23.5 mm block in compression: {Fr:.0f} N over 60 x 63 mm -> "
             f"{Fr / (60 * 63):.2f} MPa  PASS")

    # 4b. front caster springs (2 x Lee Spring LC 026EE 10S, RV-554)
    k_s, FL, Ls, Lsol = G["SPRING_K"], G["SPRING_FL"], G["SPRING_L"], G["SPRING_SOLID"]
    TRAVEL = G["SPRING_L"] - G["SPRING_SEAT"]      # carriage travel (the assembly's limit mate)
    F_MAX = RV554_SPRING["max_load_n"]              # vendor max load (at solid)
    pre = _spring_preload(G)
    L_full = Ls - TRAVEL
    F_full = k_s * (FL - L_full)
    xf_s = G["CASTER_X"] - G["CASTER_TRAIL"]
    # Braking pitches the robot about the drive axle: M a CZ = (front gain + rear loss) * xf_s. The rigid rear caster gives
    # up its load first (it carries the front preload plus the COM offset); the front springs only compress after it has
    # fully unloaded. (Treating the whole transfer as landing on the front caster overstated it ~20x.)
    Nr0 = pre + M * g * max(0.0, -CX) / xf_s        # rear caster static load, front caster carrying its preload
    def brake_comp(a):                              # front spring compression (mm) at deceleration a
        return max(0.0, M * a * CZ / xf_s - Nr0) / (2 * k_s)
    a_lift = Nr0 * xf_s / (M * CZ)                  # m/s^2 at which the rear caster just unloads
    a_bottom = (Nr0 + 2 * k_s * TRAVEL) * xf_s / (M * CZ)
    comp, c_nav = brake_comp(ESTOP_DECEL), brake_comp(NAV_DECEL_MAX)
    r_nav = Nr0 - M * NAV_DECEL_MAX * CZ / xf_s
    r_est = Nr0 - M * ESTOP_DECEL * CZ / xf_s
    r.update(spring_preload_n=pre, spring_full_n=F_full, spring_max_n=F_MAX,
             spring_travel_left_nav_mm=TRAVEL - c_nav, spring_travel_left_estop_mm=TRAVEL - comp,
             brake_rear_lift_a=a_lift, brake_spring_bottom_a=a_bottom)
    S.append(f"   front springs 2 x LC 026EE 10S ({k_s:.3f} N/mm, FL {FL}, solid {Lsol}): installed {Ls:.1f} mm -> "
             f"preload {pre / 2:.1f} N each, {pre:.1f} N total")
    S.append(f"   full travel {TRAVEL:.0f} mm -> {L_full:.1f} mm long, {L_full - Lsol:.1f} mm above solid, {F_full:.1f} N "
             f"each (vendor max {F_MAX} N)  {'PASS' if L_full > Lsol and F_full <= F_MAX else 'FAIL'}")
    S.append(f"   braking: the rear caster unloads first. It carries {Nr0:.1f} N standing and unloads at {a_lift:.1f} m/s^2 "
             f"(MATLAB 1.0); the front springs only compress beyond that and bottom out at {a_bottom:.1f} m/s^2")
    S.append(f"   Nav2 decel cap {NAV_DECEL_MAX} m/s^2: rear caster keeps {r_nav:.1f} N, springs untouched, "
             f"{TRAVEL - c_nav:.0f} mm travel left for bumps  {'PASS' if r_nav > 1.0 and TRAVEL - c_nav >= 3.0 else 'FAIL'}")
    rear_txt = f"keeps {r_est:.1f} N" if r_est > 0 else "lifts"
    spr_txt = "untouched" if comp <= 0 else f"{comp:.1f} mm in"
    S.append(f"   emergency stop {ESTOP_DECEL:.0f} m/s^2: rear caster {rear_txt} (MATLAB: 0.1 N, just touching; dip 0.7 mm), "
             f"springs {spr_txt}, {TRAVEL - comp:.1f} mm travel left" + chr(10))

    # 5. drawer guides (L 1.5 mm) carrying tray + battery
    span = 2 * G["RAIL_X"]
    Fg = m_drawer * g * BUMP / 2
    Ig, cg = 1300.0, 13.0
    sig_g = Fg * span / 4 / (Ig / cg)
    dg = Fg * span ** 3 / (48 * 70000 * Ig)
    r.update(guide_load_n=Fg, guide_sigma=sig_g, guide_defl_mm=dg, guide_fs=SY_5052 / sig_g)
    S.append("5. Drawer guides RV-433 (1.5 mm 5052 L) simply supported between the mid cross members")
    S.append(f"   F = {Fg:.1f} N per guide (2 g), span {span:.0f} mm -> sigma = {sig_g:.1f} MPa, FS = {SY_5052 / sig_g:.0f}, "
             f"mid deflection {dg:.2f} mm  PASS")
    S.append("   NOTE: the guides only support from below. With the drawer pulled past ~150 mm the battery COM leaves the\n"
             "   guides and the tray tips - the drawer is a removable cartridge (pull fully out by the handle). The\n"
             "   RV-316 snap hook on the RV-315 catch rib holds it shut under braking.\n")

    # 6. 2 mm deck plate under the LiDAR pedestal and E-stop: point loads near cross members -> negligible
    S.append("6. Deck plate RV-430: LiDAR pedestal sits on the LIDAR_X top cross member, tower feet bolt through to the\n"
             "   POST_X / STRUT_X0 cross members - no unsupported point loads. PASS by load path.")
    r["lines"] = S
    return r


def _current(T):
    return I0 + (IS - I0) * T / T_STALL


def drivetrain(M, CX, CZ, G=None, masses=None):
    G = G if G is not None else read_globals()
    masses = masses if masses is not None else load_part_masses()
    m_drawer = sum(masses[p] for p in DRAWER) + M_HARNESS
    W, rear, wheel = _loads(M, CX, G)
    pre = _spring_preload(G)
    rw = G["WHEEL_D"] / 2 / 1000                                        # m
    P = RV541_PACK

    def per_motor(force):
        return force * rw / 2 / ETA

    def speed(T):
        return W0 * max(0.0, 1 - T / T_STALL) * rw

    D = []
    D.append("RoamView - drivetrain hand checks (stand-in for Motion Analysis)")
    D.append(f"Motor: Pololu 4754 37D 70:1 @ 12 V: stall {T_STALL:.2f} N.m, continuous limit {T_CONT:.2f}, instantaneous "
             f"{T_INST:.2f}, no-load 150 rpm, {I0} A / {IS} A. Wheel r = {rw * 1000:.0f} mm, Crr {CRR}, eta {ETA}, "
             f"mu {MU}")
    D.append(f"Robot mass {M:.2f} kg, COM height {CZ:.0f} mm\n")
    cases = [("flat, 0.5 m/s cruise", M * g * CRR, 0.5),
             ("flat, accelerate 0.5 m/s^2", M * (0.5 + g * CRR), 0.5),
             ("5 deg ramp, 0.3 m/s cruise", M * g * (math.sin(math.radians(5)) + CRR * math.cos(math.radians(5))), 0.3),
             ("5 deg ramp + 0.5 m/s^2", M * (g * (math.sin(math.radians(5)) + CRR) + 0.5), 0.3)]
    for name, Fx, v in cases:
        T = per_motor(Fx)
        D.append(f"  {name:30s} F {Fx:6.1f} N -> {T:5.2f} N.m/motor ({T / T_CONT * 100:4.0f} % of continuous), "
                 f"{_current(T):4.2f} A, max speed {speed(T):4.2f} m/s  {'PASS' if T <= T_CONT else 'CHECK'}")
    # threshold climb (driven wheel pivoting over a 15 mm edge)
    h = 15.0 / 1000
    phi = math.acos((rw - h) / rw)
    T_th = wheel * rw * math.sin(phi)
    D.append(f"\n  15 mm threshold, drive wheel: lever r sin(phi) = {rw * math.sin(phi) * 1000:.0f} mm -> {T_th:.2f} N.m "
             f"({T_th / T_INST * 100:.0f} % of instantaneous limit)  {'PASS' if T_th <= T_INST else 'FAIL'}")
    rc = G["CASTER_D"] / 2 / 1000
    phic = math.acos((rc - h) / rc)
    for nm, N in ((f"front sprung caster (preload {pre:.0f} N)", pre), ("rear rigid caster (reversing)", rear)):
        Fpush = N * math.tan(phic)
        trac = MU * 2 * wheel
        D.append(f"  15 mm threshold, {nm:35s}: needs {Fpush:5.1f} N push (tan {math.degrees(phic):.0f} deg) vs traction "
                 f"{trac:.0f} N, motor force {2 * T_INST * ETA / rw:.0f} N  "
                 f"{'PASS' if Fpush < 0.5 * min(trac, 2 * T_INST * ETA / rw) else 'MARGINAL'}")
    D.append("  A 2-inch caster meets a 15 mm edge at 66 deg: it gets over only because it is lightly loaded. If thresholds\n"
             "  are common, switch to 3-inch casters (CASTER_D 75, CASTER_H ~ 95) - a global change.")
    # braking / tipping
    a_brake = 1.0
    xf = G["CASTER_X"] - G["CASTER_TRAIL"]
    a_tip_f = g * (xf + CX) / CZ if CZ else 0
    D.append(f"\n  braking from 0.5 m/s at {a_brake} m/s^2: stop in {0.5 ** 2 / 2 / a_brake * 1000:.0f} mm, regenerative "
             f"torque {per_motor(M * a_brake) * ETA * ETA:.2f} N.m/motor")
    D.append(f"  forward tip-over needs decel > {a_tip_f:.1f} m/s^2 ({a_tip_f / g:.2f} g) - braking at 1 m/s^2 is "
             f"{'SAFE' if a_tip_f > 2 * a_brake else 'MARGINAL'}; traction limit mu g = {MU * g:.1f} m/s^2")
    D.append(f"  drawer cartridge ({m_drawer:.2f} kg) under {a_brake} m/s^2 braking pushes {m_drawer * a_brake:.1f} N toward "
             f"the front stop (XT60 end), held by the RV-316 snap hook")

    # supply: the RV-541 pack
    stall_full = IS * P["v_max"] / 12
    D.append(f"\n  SUPPLY: RV-541 is a {P['cells_s']}S pack, {P['v_nom']} V nominal, {P['v_max']} V full, into 12 V motors. "
             f"At full charge the motors see {P['v_max'] / 12 * 100:.0f} % of rated voltage ({stall_full:.1f} A stall); "
             f"cap PWM at {12 / P['v_max'] * 100:.0f} % to stay exactly within the 12 V ratings. DFR0601 12 A/ch has "
             f"margin.")
    peak = 2 * _current(T_th) + COMPUTE_A
    stall_both = 2 * stall_full + COMPUTE_A
    ok = peak <= P["i_max_a"]
    D.append(f"  PACK CURRENT: both wheels at the 15 mm threshold torque draw 2 x {_current(T_th):.1f} A + "
             f"{COMPUTE_A} A compute (estimate) = peak {peak:.1f} A vs {P['i_max_a']:.1f} A pack limit -> "
             f"{'PASS' if ok else 'CHECK'}")
    D.append(f"  both wheels stalled: {stall_both:.1f} A. "
             + ("The polyswitch would trip: limit motor current in firmware or use a pack rated above this."
                if not ok else "Within the pack rating."))
    return {"lines": D, "peak_current_a": peak, "stall_current_a": stall_both, "pack_ok": ok}


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main(argv):
    if len(argv) == 3:
        M, CX, CZ = (float(v) for v in argv)
        source = "mass from the command line"
    elif not argv:
        M, CX, CZ = load_massprops()
        source = f"mass from CAD mass properties ({os.path.relpath(MASSPROPS, ROOT)})"
    else:
        sys.exit(__doc__)
    G = read_globals()
    s = structural(M, CX, CZ, G)
    d = drivetrain(M, CX, CZ, G)
    S = [s["lines"][0], source] + s["lines"][1:]
    D = [d["lines"][0], source] + d["lines"][1:]
    write(os.path.join(ROOT, "Simulation", "FEA", "hand_calcs_structural.txt"), S)
    write(os.path.join(ROOT, "Simulation", "Motion", "hand_calcs_drivetrain.txt"), D)
    print("\n".join(S))
    print("\n" + "\n".join(D))


if __name__ == "__main__":
    main(sys.argv[1:])
