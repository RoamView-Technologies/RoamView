"""3D-printed parts (3DPrinted). PETG unless noted; bumper TPU 95A.

Heat-set insert holes (brass, e.g. CNC Kitchen / Ruthex): M2.5 d3.6 x 4.5, M3 d4.0 x 5.7, M4 d5.6 x 8.1.
Each part's origin is the layout interface frame it mounts to (see IF_SPECS in build_000_master_layout.py).

    python build_300_printed.py [301 302 ...]
"""
import math
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(__file__))
from cots import Cots  # noqa: E402
from rv_sw import app, cast, read_globals  # noqa: E402

G = read_globals()
Q = lambda n: f'"{n}"'          # noqa: E731
PR = "3DPrinted"
PETG, TPU = (0.9, 0.91, 0.93), (0.83, 0.34, 0.1)
M25, M3, M4 = (3.6, 4.5), (4.0, 5.7), (5.6, 8.1)


def p301_head(sw):
    """Local origin = tower IF_Head (top of the posts, between them). Front-open shell; bezel closes the front,
    touchscreen sits on the 35 deg rear slope."""
    c = Cots(sw, "RV-301", "Head", PR, "Head shell (front-open, 3mm walls), carries bezel, OAK and 7in display",
             source="PRINT", color=PETG, Material="PETG", Print="split L/R if bed < 210mm; 3 perimeters",
             DimSource="layout SK_Side_Tower head profile; posts bolt up with 2x M5 into the 2020 bores")
    ox, oz = G["POST_X"], G["HEAD_Z0"]
    x0, x1, xt, zt = G["HEAD_X0"] - ox, G["HEAD_X1"] - ox, G["HEAD_TOP_X"] - ox, G["HEAD_TOP"] - oz
    zr = zt - (xt - x0) * math.tan(math.radians(G["SCREEN_ANG"]))
    W = G["HEAD_W"]
    prof = [(x0, 0), (x1, 0), (x1, zt), (xt, zt), (x0, zr)]
    c.feature("Body", "y", -W / 2, [("poly", prof)], W, +1)
    c.p.shell("Shell", (x1, 0, zt / 2), 3.0)
    c.feature("FloorHoles", "z", 0, [("circle", (0, sy * G["POST_DY"] / 2), 5.3) for sy in (1, -1)]
              + [("circle", (-25, 0), 20.0)], 3, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Bezel", (x1, 0, 0))
    c.frame_line("IF_Display", "y", 0, (x0, zr), (xt, zt))           # x up the slope, z out of the screen
    return c.finish()


def p302_bezel(sw):
    """Local origin = head IF_Bezel (front face, floor level). Snap-fit cover (tabs not modelled)."""
    c = Cots(sw, "RV-302", "HeadBezel", PR, "Head front bezel with OAK wedge mount and USB-C pass-through",
             source="PRINT", color=(0.2, 0.22, 0.25), Material="PETG", DimSource="head front opening")
    H = G["HEAD_TOP"] - G["HEAD_Z0"]
    zl = G["LENS_Z"] - G["HEAD_Z0"]
    c.feature("Plate", "x", 0, [("rect", (-G["HEAD_W"] / 2, 0), (G["HEAD_W"] / 2, H))], G["BEZEL_T"], +1)
    c.feature("WedgeScrews", "x", 0, [("circle", (sy * 15, zl), 3.4) for sy in (1, -1)], G["BEZEL_T"], +1, cut=True)
    c.feature("USB_Slot", "x", 0, [("rect", (-7, zl - 34), (7, zl - 22))], G["BEZEL_T"], +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Wedge", (G["BEZEL_T"], 0, zl))
    return c.finish()


def p303_wedge(sw):
    """Local origin = back face at lens height. 5 deg wedge: the OAK's front tilts OAK_TILT down."""
    c = Cots(sw, "RV-303", "OAK_Wedge", PR, "OAK-D Pro W 5 deg tilt wedge (VESA M4 to OAK, M3 inserts to bezel)",
             source="PRINT", color=(0.2, 0.22, 0.25), Material="PETG", DimSource="OAK 97x29.5, OAK_TILT")
    t0, tilt = 6.0, math.radians(G["OAK_TILT"])
    top = t0 + 29.5 * math.tan(tilt)
    c.feature("Body", "y", -48.5, [("poly", [(0, -19.5), (t0, -19.5), (top, 10), (0, 10)])], 97, +1)
    c.feature("Inserts_M3", "x", 0, [("circle", (sy * 15, 0), M3[0]) for sy in (1, -1)], M3[1], +1, cut=True)
    c.feature("VESA_M4", "x", 0, [("circle", (sy * 37.5, -4.75), 4.5) for sy in (1, -1)], 12, +1, cut=True)
    xf = t0 + 19.5 * math.tan(tilt)                                  # front face at lens height
    c.frame_line("IF_OAK", "y", 0, (xf, 0), (xf + 10 * math.cos(tilt), -10 * math.sin(tilt)), origin="start")
    c.frame("IF_Mount")
    return c.finish()


def p304_pedestal(sw):
    """Local origin = IF_LidarPedestal (deck top at LIDAR_X). Top face at LIDAR_MOUNT_Z puts the scan at SCAN_Z."""
    c = Cots(sw, "RV-304", "LidarPedestal", PR, "LiDAR pedestal, M4 to deck grid, M2.5 inserts for STL-19P",
             source="PRINT", color=PETG, Material="PETG", link_globals=True,
             DimSource="height = LIDAR_MOUNT_Z - DECK_Z; LiDAR hole positions APPROX (see RV-512)")
    H = G["LIDAR_MOUNT_Z"] - G["DECK_Z"]
    He = f'{Q("LIDAR_MOUNT_Z")} - {Q("DECK_Z")}'
    c.feature("Base", "z", 0, [("rectc", (0, 0), 50, 50)], 4, +1)
    c.feature("DeckHoles", "z", 0, [("circle", (sx * 20, sy * 20), 4.3) for sx in (1, -1) for sy in (1, -1)], 4, +1,
              cut=True)
    c.feature("Column", "z", 4, [("rectc", (0, 0), 30, 30)], H - 8, +1, depth_expr=f"{He} - 8")
    c.feature("Top", "z", H - 4, [("rectc", (0, 0), 58, 58)], 4, +1, plane_expr=f"{He} - 4")
    c.feature("Inserts_M25", "z", H, [("circle", (4.93, 23.4), M25[0]), ("circle", (4.93, -23.4), M25[0]),
                                      ("circle", (-23.39, 0), M25[0])], 4, -1, cut=True, plane_expr=He)
    c.frame("IF_Mount")
    c.frame("IF_Lidar", (0, 0, H), exprs={"z": He})
    return c.finish()


def cliff_windows(z_ref):
    """Bumper / skin cut-outs around the two cliff cradles of one end, as (y, z) rects relative to z_ref.
    Window: cradle + 1.5 mm, down to where the sensor cone leaves the bumper face, and widened inboard for the
    STEMMA cable that drops to the skin hole below the MidCross."""
    g = cliff_geom()
    zm = G["MIDX_Z"] - z_ref
    w2 = CRADLE_W / 2
    win = [("rect", (sy * G["CLIFF_Y"] - (w2 + 11 if sy > 0 else w2 + 1.5), zm + g["exit_z"] - 4),
            (sy * G["CLIFF_Y"] + (w2 + 1.5 if sy > 0 else w2 + 11), zm + g["zt"] + 2)) for sy in (1, -1)]
    return win, zm


# Bumper switch (Omron D2F-01L-D on RV-317). Bracket frame = IF_BumperSw: skin outer face, MidCross slot height.
# Lever heights above the switch hole line, from the datasheet: free 10 max, operate 6.8 +- 1.5, bottom ~5.3.
BSW_XH, BSW_Z = 5.5, -7.4          # switch hole line out from the skin (solder lugs clear the base); below the bolt
BSW_TAB, BSW_W = 4.0, 18.0          # tab thickness, bracket width
BSW_Z0, BSW_Z1 = BSW_Z - 2.9 - BSW_TAB, 5.5     # bracket bottom / top (local z)


def bumper_switch_pockets():
    """Back-face pockets that take the brackets and switches, as (y, z) rects in bumper-local coordinates, plus the
    depth that puts the pocket floor on the lever's free position (10 above the hole line) with the bumper at rest.
    Pushed fully home (BUMPER_GAP), the floor brings the lever to 6 above the hole line: past the worst-case
    operating point once the slotted switch is set, and clear of bottoming."""
    zm = G["MIDX_Z"] - G["BUMPER_Z0"]
    floor = BSW_XH + 10.0                                               # skin to pocket floor at rest
    depth = floor - G["BUMPER_GAP"]
    assert G["BUMPER_T"] - depth >= 3.5, "bumper front wall over the switch is too thin"
    assert floor - G["BUMPER_GAP"] >= 10.0 + 1.0, "the pocket floor reaches the bracket tab at full travel"
    rects = [("rect", (sy * G["BSW_Y"] - (BSW_W / 2 + 1.5) - (3.5 if sy > 0 else 0), zm + BSW_Z0 - 1.5),
              (sy * G["BSW_Y"] + (BSW_W / 2 + 1.5) + (3.5 if sy < 0 else 0), zm + BSW_Z1 + 1.5)) for sy in (1, -1)]
    return rects, depth


def p305_bumper(sw):
    """Local origin = IF_Bumper (back face, BUMPER_Z0); the bumper rides BUMPER_GAP proud of the front skin on two
    guide pins. TPU; two pockets over the bumper-switch brackets (RV-317 + Omron D2F), two windows for the front
    cliff-sensor cradles (RV-307) and one centre window for the charge-pad bracket (RV-306), all fixed to the frame."""
    c = Cots(sw, "RV-305", "Bumper", PR, "Front soft bumper (TPU): 2 bumper-switch pockets, 2 cliff-sensor windows",
             source="PRINT", color=TPU, Material="TPU 95A", link_globals=True,
             DimSource="globals BODY_W, BUMPER_T/GAP, BUMPER_Z0/Z1, BSW_Y, CLIFF_*")
    hw = G["BODY_W"] / 2 - 8
    c.feature("Body", "x", 0, [("rect", (-hw, 0), (hw, G["BUMPER_Z1"] - G["BUMPER_Z0"]),
                                {"w": f'{Q("BODY_W")} - 16', "h": f'{Q("BUMPER_Z1")} - {Q("BUMPER_Z0")}',
                                 "pu": f'{Q("BODY_W")} / 2 - 8'})],
              G["BUMPER_T"], +1, depth_expr=Q("BUMPER_T"))
    pockets, depth = bumper_switch_pockets()
    c.feature("SwitchPockets", "x", 0, pockets, depth, +1, cut=True)
    c.feature("GuidePins", "x", 0, [("circle", (sy * 150, 20), 5.0) for sy in (1, -1)], 10, +1, cut=True)
    win, _ = cliff_windows(G["BUMPER_Z0"])
    c.feature("CliffWindows", "x", 0, win, G["BUMPER_T"], +1, cut=True)
    c.feature("PadWindow", "x", 0, [pad_window(G["BUMPER_Z0"])], G["BUMPER_T"], +1, cut=True)
    c.frame("IF_Mount")
    return c.finish()


# Front charge-pad bracket (RV-306). Local frame = IF_ChargePads: front skin outer face, y = 0, z = CONTACT_Z (centre of
# the pad array), x forward. Two poles stacked on the centreline: + pad at CONTACT_Z + CONTACT_DZ, - pad below. Each
# U-shaped RV-435 pad wraps the bracket sides and is screwed into them, so the contact face is clean edge to edge.
PADB_W2, PADB_H2 = 32.0, 38.0                       # bracket half width (pad inner width) / half height
WIN_CLR_Y, WIN_CLR_Z = 5.0, 2.0                     # bumper window clearance: pad flange + screw head at the sides
PAD_FLANGE, PAD_SCREW_X = 10.0, 5.0                 # pad side flange length and its screw, back from the pad seat
PAD_BOLT_Y = 22.0                                   # 2x M4 into the MidCross slot
PAD_WIRE_Y = 8.0                                    # pad wires, behind each pad; back channel down to the skin slot
SKIN_WIRE_Z = (63.0, 70.0)                          # wire slot in the front skin, between bottom ring and MidCross
MAGNET = (30.4, 10.4, 5.2)                          # HW-14 30 x 10 x 5 N52 bar, lying along y behind the pad gap
#                                                     (brass is non-magnetic): sensed across the lateral docking error


def padb_depth():
    """Skin face to the pad seat: the pads' contact face must land on CONTACT_X."""
    skin = G["RAIL_X"] + G["PROFILE"] / 2 + G["SKIN_T"]
    return G["CONTACT_X"] - G["PAD_T"] - skin


def pad_window(z_ref):
    """Bumper / skin window around the pad bracket, as a (y, z) rect relative to z_ref."""
    zc = G["CONTACT_Z"] - z_ref
    w, h = PADB_W2 + WIN_CLR_Y, PADB_H2 + WIN_CLR_Z
    return ("rect", (-w, zc - h), (w, zc + h))


def p306_padholder(sw):
    """Rigid front bracket for the two stacked charge pads, 2x M4 through the front skin into the MidCross T-slot. It
    passes through a window in the floating bumper, so the dock contacts push on the frame, never on the bumper
    switches. A 30 x 10 x 5 bar magnet (HW-14) behind the pad gap is what the dock senses. Pad wires drop to a skin
    slot."""
    D = padb_depth()
    assert D > PAD_FLANGE + 2, f"pad bracket too thin ({D:.1f})"
    zb = G["MIDX_Z"] - G["CONTACT_Z"]                                   # MidCross slot, local z
    dz = G["CONTACT_DZ"]
    assert dz + G["PAD_H"] / 2 <= PADB_H2 and G["PAD_W"] / 2 == PADB_W2 + G["PAD_T"], "pads do not fit the bracket"
    c = Cots(sw, "RV-306", "ChargePadHolder", PR, "Front charge-pad bracket (through the bumper), dock-detect magnet",
             source="PRINT", color=PETG, Material="PETG", Print="on its back face, no supports",
             DimSource="pad face at CONTACT_X; poles at CONTACT_Z +- CONTACT_DZ; 2x M4 to MidCross; magnet 30x10x5")
    c.feature("Body", "x", 0, [("rectc", (0, 0), 2 * PADB_W2, 2 * PADB_H2)], D, +1)
    # 1 x 1 chamfers on the two front vertical edges: the brass U bends around them (inside radius T / 2)
    c.feature("BendRelief", "z", -PADB_H2, [("poly", [(D, sy * PADB_W2), (D - 1, sy * PADB_W2), (D, sy * (PADB_W2 - 1))])
                                            for sy in (1, -1)], 2 * PADB_H2, +1, cut=True)
    bolts = [(sy * PAD_BOLT_Y, zb) for sy in (1, -1)]
    c.feature("Bolts_M4", "x", 0, [("circle", p, 4.5) for p in bolts], D, +1, cut=True)
    c.feature("BoltHeads", "x", D, [("circle", p, 8.0) for p in bolts], D - 6, -1, cut=True)
    xs = D - PAD_SCREW_X
    for nm, sy in (("PadInsertsL_M3", 1), ("PadInsertsR_M3", -1)):
        c.feature(nm, "y", sy * PADB_W2, [("circle", (xs, sz * dz), M3[0]) for sz in (1, -1)], M3[1], -sy, cut=True)
    assert MAGNET[0] / 2 + 1 < PAD_BOLT_Y - 4, "magnet pocket runs into the bolt counterbores"
    c.feature("Magnet", "x", D, [("rectc", (0, 0), MAGNET[0], MAGNET[1])], MAGNET[2], -1, cut=True)
    wires = [(PAD_WIRE_Y, dz), (PAD_WIRE_Y, SKIN_WIRE_Z[0] + 3.5 - G["CONTACT_Z"])]
    c.feature("PadWires", "x", 0, [("circle", p, 4.0) for p in wires], D, +1, cut=True)
    c.feature("WireChannel", "x", 0, [("rect", (PAD_WIRE_Y - 4, SKIN_WIRE_Z[0] - G["CONTACT_Z"]),
                                               (PAD_WIRE_Y + 4, dz + 4))], 4, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_PadPos", (D, 0, dz))
    c.frame("IF_PadNeg", (D, 0, -dz))
    c.frame("IF_Magnet", (D, 0, 0))
    return c.finish()


TOF_STACK, TOF_HALF = 2.6, 17.7 / 2      # VL53L4CD: board 1.6 + die 1.0; board 17.7 wide up the tilted face
CRADLE_W, CRADLE_BOLT_Y, CRADLE_SEAT = 46.0, 18.0, 6.0


def cliff_geom():
    """Cliff cradle geometry in the IF_Cliff frame: skin outer face, MidCross slot height, x outward.
    The board lies flush on a face tilted CLIFF_ANG from vertical so the die sits at CLIFF_X / CLIFF_Z."""
    a = math.radians(G["CLIFF_ANG"])
    n, t = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))     # face normal (out-down), up the face
    x_skin = G["RAIL_X"] + G["PROFILE"] / 2 + G["SKIN_T"]
    die = (G["CLIFF_X"] - x_skin, G["CLIFF_Z"] - G["MIDX_Z"])
    b = (die[0] - TOF_STACK * n[0], die[1] - TOF_STACK * n[1])          # board back centre = IF_Sensor

    def pt(u, v=0.0):                                                   # u up the face, v into the cradle
        return b[0] + u * t[0] - v * n[0], b[1] + u * t[1] - v * n[1]

    def z_at(x):                                                        # face height at x
        return b[1] + (x - b[0]) * math.tan(a)

    xf, zt = G["BUMPER_T"] - 2, 8.0          # front face 2 mm behind the bumper face; top clears the M4 head
    lo, hi = pt(-TOF_HALF), pt(TOF_HALF, -1.6)
    assert lo[0] >= 0.2, f"board touches the skin ({lo[0]:.2f})"
    assert hi[0] <= xf, f"board stands proud of the cradle front ({hi[0]:.2f} > {xf})"
    assert z_at(CRADLE_SEAT) <= -4.5, "M4 counterbore seat breaks into the sensor face"
    # lowest point where the 18 deg cone leaves the bumper's front plane
    exit_z = die[1] - (G["BUMPER_GAP"] + G["BUMPER_T"] - die[0]) / math.tan(a - math.radians(9))
    return dict(pt=pt, xf=xf, zt=zt, z0=z_at(0), zf=z_at(xf), exit_z=exit_z)


def p307_cliffmount(sw):
    """Local origin = IF_Cliff_xx on the end skin's outer face at MidCross height, x outward. Rigid cradle:
    2x M4 through the skin into the MidCross T-slot; the VL53L4CD lies flush on a CLIFF_ANG face, its STEMMA
    plugs in side pockets that open to the cradle flanks (cable runs down to a skin hole below the MidCross)."""
    g = cliff_geom()
    c = Cots(sw, "RV-307", "CliffSensorMount", PR,
             f"VL53L4CD cliff sensor cradle ({G['CLIFF_ANG']:g} deg), clamps the end skin to the MidCross",
             source="PRINT", color=PETG, Material="PETG", Print="on its side, no supports",
             DimSource="CLIFF_X/Z/ANG; board screws APPROX (2x M2.5 self-tapping, drill with the board as template)")
    W = CRADLE_W
    c.feature("Body", "y", -W / 2, [("poly", [(0, g["z0"]), (g["xf"], g["zf"]), (g["xf"], g["zt"]), (0, g["zt"])])],
              W, +1)
    bolts = [(sy * CRADLE_BOLT_Y, 0) for sy in (1, -1)]
    c.feature("SkinBolts", "x", 0, [("circle", p, 4.5) for p in bolts], g["xf"], +1, cut=True)
    c.feature("BoltHeads", "x", CRADLE_SEAT, [("circle", p, 8.0) for p in bolts], g["xf"] - CRADLE_SEAT, +1, cut=True)
    plug = [g["pt"](u, v) for u, v in ((-2.65, 0), (2.65, 0), (2.65, 3.5), (-2.65, 3.5))]
    for sy, nm in ((1, "PlugL"), (-1, "PlugR")):                       # board plugs at +-9 across the cradle
        c.feature(nm, "y", sy * 5.5, [("poly", plug)], W / 2 - 5.5, sy, cut=True)
    c.frame("IF_Mount")
    c.frame_line("IF_Sensor", "y", 0, g["pt"](-TOF_HALF), g["pt"](TOF_HALF), x_axis="y")
    return c.finish()


def p317_switchbracket(sw):
    """Local origin = IF_BumperSwL/R on the front skin's outer face at MidCross height, x outward. One M4 through
    the skin into the MidCross T-slot; the D2F sits on the tab below the bolt with its lever toward the bumper.
    The M2 holes are slots along x (+-1.5) so the switch can be set to operate at about 2 mm of bumper travel."""
    c = Cots(sw, "RV-317", "BumperSwitchBracket", PR, "Bumper switch bracket (Omron D2F, slotted M2), M4 to MidCross",
             source="PRINT", color=PETG, Material="PETG", Print="flat on the base plate",
             DimSource="D2F holes 6.5 apart, M2 x 10 + washer + nut; datasheet lever travel")
    w2, tt = BSW_W / 2, BSW_Z - 2.9
    c.feature("Base", "y", -w2, [("rect", (0, BSW_Z0), (3, BSW_Z1))], BSW_W, +1)
    c.feature("Tab", "y", -w2, [("rect", (3, BSW_Z0), (10, tt))], BSW_W, +1)
    c.feature("SkinBolt", "x", 0, [("circle", (0, 0), 4.5)], 3, +1, cut=True)
    c.feature("SwitchSlots", "z", tt, [("rectc", (BSW_XH, sy * 3.25), 5.2, 2.2) for sy in (1, -1)], BSW_TAB, -1,
              cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Switch", (BSW_XH, 0, tt))
    return c.finish()


PI_Y, ESP_Y = 47.5, -44.5          # board centres on the compute tray (85 and 77 long, along y)
M8_NUT_HEX = [(7.74 * math.cos(math.radians(a)), 7.74 * math.sin(math.radians(a))) for a in range(0, 360, 60)]


def caster_block(c, rigid):
    """Shared body: top plate under the mid cross member + back wall bolted to its inner face (toward local +x).
    The wall sits wherever the MidCross is, so the block follows CASTER_X; the bolts follow MIDX_Z - CASTER_H."""
    W = G["RAIL_X"] - G["PROFILE"] / 2 - G["CASTER_X"]                 # MidCross inner face, local x
    zb = G["MIDX_Z"] - G["CASTER_H"]                                    # MidCross slot height, local z
    c.feature("Top", "z", 14 if not rigid else 0, [("rect", (-25, -30), (W, 30))], 9.5 if not rigid else 23.5, +1)
    if not rigid:
        c.feature("BackWall", "z", 3.5, [("rect", (W - 6, -30), (W, 30))], 10.5, +1)
    c.feature("RailBolts", "x", W, [("circle", (sy * 15, zb), 4.3) for sy in (1, -1)], 8, -1, cut=True)


def p308_housing(sw):
    c = Cots(sw, "RV-308", "FrontCasterHousing", PR, "Front sprung caster housing (2 guide pins + 2 springs)",
             source="PRINT", color=PETG, Material="PETG",
             DimSource="10mm travel (carriage top 4 -> 14); bolts to front MidCross member; centre hole clears the "
                       "caster's M8 stud and nut at full travel")
    caster_block(c, rigid=False)
    c.feature("GuidePins", "z", 14, [("circle", (sx * 18, 0), 4.2) for sx in (1, -1)], 9.5, +1, cut=True)
    c.feature("SpringSeats", "z", 14, [("circle", (0, sy * 18), 10.0) for sy in (1, -1)], G["SPRING_SEAT"], +1,
              cut=True)
    c.feature("StudClearance", "z", 14, [("circle", (0, 0), 17.0)], 9.5, +1, cut=True)
    c.frame("IF_Mount")
    for nm, sy in (("IF_SpringL", 1), ("IF_SpringR", -1)):          # seat bottom: top end of each spring
        c.frame(nm, (0, sy * 18, 14 + G["SPRING_SEAT"]))
    return c.finish()


def p309_carriage(sw):
    c = Cots(sw, "RV-309", "FrontCasterCarriage", PR, "Front caster sprung carriage plate", source="PRINT",
             color=PETG, Material="PETG",
             DimSource="goBILDA 3621-0001-0001 M8 stud through the centre, M8 nyloc nut on top; guide pins at +-18 "
                       "(x); Lee Spring LC 026EE 10S springs at +-18 (y) on 7.0 pilots (spring ID 8.21)")
    c.feature("Plate", "z", 0, [("rectc", (0, 0), 44, 48)], 4, +1)
    c.feature("SpringPilots", "z", 4, [("circle", (0, sy * 18), 7.0) for sy in (1, -1)], 1.5, +1)
    c.feature("Holes", "z", 0, [("circle", (0, 0), 9.0)] + [("circle", (sx * 18, 0), 4.4) for sx in (1, -1)],
              4, +1, cut=True)
    c.frame("IF_Mount")
    return c.finish()


def p310_riser(sw):
    c = Cots(sw, "RV-310", "RearCasterRiser", PR, "Rear rigid caster riser (captive M8 nut for the caster stud)",
             source="PRINT", color=PETG, Material="PETG",
             DimSource="goBILDA 3621-0001-0001 M8 x 15 stud; M8 nut dropped into the hex pocket from above; "
                       "bolts to rear MidCross")
    caster_block(c, rigid=True)
    c.feature("StudHole_M8", "z", 0, [("circle", (0, 0), 9.0)], 8.5, +1, cut=True)
    c.feature("NutPocket_M8", "z", 23.5, [("poly", M8_NUT_HEX)], 15, -1, cut=True)
    c.frame("IF_Mount")
    return c.finish()


def p311_computetray(sw):
    """Local origin = IF_Compute (pan top). Boards turned 90 deg so the tray is short along x and fits between the
    caster sweeps: Pi 5 at +y with its ports toward +y, ESP32 expansion board at -y with its USB-C toward -y."""
    c = Cots(sw, "RV-311", "ComputeTray", PR, "Compute tray: Pi 5 + ESP32 expansion board standoffs",
             source="PRINT", color=PETG, Material="PETG", link_globals=True,
             DimSource="COMPUTE_L x COMPUTE_W; Pi 58x49 holes; ESP32 board 4x M4 APPROX")
    c.feature("Plate", "z", 0, [("rectc", (0, 0), G["COMPUTE_L"], G["COMPUTE_W"],
                                 {"w": Q("COMPUTE_L"), "h": Q("COMPUTE_W")})], 3, +1)
    pi = [(-py, PI_Y + px) for px in (-39, 19) for py in (24.5, -24.5)]       # Pi x along tray +y
    esp = [(py, ESP_Y - px) for px in (34.5, -34.5) for py in (23.5, -23.5)]  # ESP x along tray -y
    c.feature("Standoffs", "z", 3, [("circle", p, 6.0) for p in pi] + [("circle", p, 10.0) for p in esp], 6, +1)
    c.feature("Inserts", "z", 9, [("circle", p, M25[0]) for p in pi] + [("circle", p, M4[0]) for p in esp], 6, -1,
              cut=True)
    c.feature("PanHoles", "z", 0, [("circle", (sx * 28, sy * 86), 4.3) for sx in (1, -1) for sy in (1, -1)], 3, +1,
              cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Pi", (0, PI_Y, 9), x="y", y="x", flip_y=True)
    c.frame("IF_ESP32", (0, ESP_Y, 9), x="y", y="x", flip_x=True)
    return c.finish()


def p312_drivermount(sw):
    c = Cots(sw, "RV-312", "DriverMount", PR, "DFR0601 motor driver mount (M3 inserts)", source="PRINT",
             color=PETG, Material="PETG", DimSource="DFR0601 45x45 hole square")
    c.feature("Plate", "z", 0, [("rectc", (0, 0), 56, 56)], 3, +1)
    pts = [(sx * 22.5, sy * 22.5) for sx in (1, -1) for sy in (1, -1)]
    c.feature("Standoffs", "z", 3, [("circle", p, 6.0) for p in pts], 5, +1)
    c.feature("Inserts_M3", "z", 8, [("circle", p, M3[0]) for p in pts], M3[1], -1, cut=True)
    c.feature("PanHoles", "z", 0, [("circle", (sx * 24, 0), 4.3) for sx in (1, -1)], 3, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Driver", (0, 0, 8))
    return c.finish()


SKIN_H = f'{Q("TOPRING_Z")} + {Q("PROFILE")} / 2 - {Q("PAN_TOP")}'


def p313_skinside(sw):
    """Local origin = IF_SkinL/R (rail outer face, pan top, x = 0); +y outward. Wheel notch around the axle."""
    c = Cots(sw, "RV-313", "SkinSide", PR, "Side skin panel with wheel notch (used L and R)", source="PRINT",
             color=(0.23, 0.28, 0.34), Material="PETG", link_globals=True, Print="416 long: print in 2 halves",
             DimSource="frame length, TOPRING_Z, WHEEL_D/AXLE_Z notch")
    L2 = G["RAIL_X"] + G["PROFILE"] / 2
    h = G["TOPRING_Z"] + G["PROFILE"] / 2 - G["PAN_TOP"]
    c.feature("Panel", "y", 0, [("rect", (-L2, 0), (L2, h), {"w": f'2 * ({Q("RAIL_X")} + {Q("PROFILE")} / 2)',
                                                             "h": SKIN_H, "pu": f'{Q("RAIL_X")} + {Q("PROFILE")} / 2'})],
              G["SKIN_T"], +1, depth_expr=Q("SKIN_T"))
    nw = G["WHEEL_D"] / 2 + 5
    nh = G["AXLE_Z"] + G["WHEEL_D"] / 2 + 6 - G["PAN_TOP"]
    c.feature("WheelNotch", "y", 0, [("rect", (-nw, 0), (nw, nh), {"w": f'{Q("WHEEL_D")} + 10',
                                                                 "h": f'{Q("AXLE_Z")} + {Q("WHEEL_D")} / 2 + 6 - {Q("PAN_TOP")}',
                                                                 "pu": f'{Q("WHEEL_D")} / 2 + 5'})],
              G["SKIN_T"], +1, cut=True)
    c.frame("IF_Mount")
    return c.finish()


TRAY_WALL = 43.5                                   # RV-432 wall top above the tray underside (build_430)
DRAWER_TOP = max(G["SM_T"] + G["BAT_H"], TRAY_WALL)  # tallest thing that passes through the rear opening
FACE_HALF_W, OPENING_HALF_W = 65.0, 67.0              # face plate, rear-skin opening (clears the +-1.5 mm side play)

# Drawer snap latch. One PETG hook on top of the drawer face (RV-316) runs forward through the rear opening above
# the tray walls; its lip springs up in front of a catch rib on the inside of the rear skin (RV-315). Both lip faces
# are 30 deg ramps, so it clicks home in the last 0.5 mm of travel and lets go with a firm pull on the handle
# (about 14 N plus the XT60): the hook tip is inside the robot, out of reach of a thumb tab.
LATCH_T, LATCH_L, LATCH_W = 2.0, 16.0, 12.0          # arm thickness, length from the plate's front face, width
LATCH_LIP, LATCH_CLEAR = 1.5, 0.4                    # lip height above the arm; catch rib bottom above the arm top
LATCH_ARM_TOP = DRAWER_TOP + 4 - 1.0                 # arm top above the tray underside: 1 mm under the opening top
LATCH_LIP_X = (LATCH_L - 7.0, LATCH_L)               # lip footprint along the arm (from the plate's front face)
LATCH_RAMP = LATCH_LIP / math.tan(math.radians(30))  # run of each 30 deg lip ramp
LATCH_CATCH_X = -(G["RAIL_X"] + G["PROFILE"] / 2) + LATCH_LIP_X[0] - 0.5   # rib front face, robot x, drawer shut


# Battery blind-mate XT60. The female (battery side, recessed live contacts) sits in a printed cap on the tray's inner
# end (RV-320) inside a sleeve. The male sits in a printed carrier (RV-319) that floats on two M3 shoulder screws in
# oversized holes of a bracket (RV-318) bolted to the top of the front MidCross. Pushing the drawer home, the
# carrier's nose enters the sleeve's funnel, which centres it before the pins meet. XT60 bodies: Amass V1.2
# drawing (8.1 x 15.5; female 20.2 long, male 20.5 with a 16 mm shell), 8 mm engagement assumed.
XT60_ENGAGE = 8.0                                  # female nose inside the male shell when seated
XT60_FLOAT_Y, XT60_FLOAT_Z = 1.5, 1.0              # carrier float on its shoulder screws
XT60_FUNNEL_HALF_Y, XT60_FUNNEL_HALF_Z = 3.5, 2.0  # sleeve mouth opening beyond the bore, each side
XT60_AXIS_Z = G["DRAWER_Z"] + G["SM_T"] + 10.0     # mating axis, robot z (10 mm above the tray floor)
XT60_SEAT_X = 125.0 + 2.0                          # female front face, robot x, drawer shut (tray end + 2)
XT60_BODY = (15.5, 8.1)                            # connector outline (y, z)
XT60_NOSE = (XT60_BODY[0] + 2.4, XT60_BODY[1] + 2.4)  # carrier nose tube around the male (y, z)
XT60_BORE = (XT60_NOSE[0] + 0.4, XT60_NOSE[1] + 0.4)  # sleeve bore around the nose
XT60_SLEEVE_MOUTH = (XT60_BORE[0] + 2 * (XT60_FUNNEL_HALF_Y + 1.0),   # sleeve outline: funnel + 1 mm wall
                     XT60_BORE[1] + 2 * (XT60_FUNNEL_HALF_Z + 1.0))
XT60_FLANGE = (44.0, 20.0)                         # carrier flange (y, z)
XT60_SLEEVE_X = (-6.5, 12.0)                       # sleeve, cap-local x (tray end = 0)


def skin_end(sw, pn, name, desc, opening):
    c = Cots(sw, pn, name, PR, desc, source="PRINT", color=(0.23, 0.28, 0.34), Material="PETG", link_globals=True,
             DimSource="frame width, TOPRING_Z")
    W2 = G["RAIL_Y"] + G["PROFILE"] / 2
    h = G["TOPRING_Z"] + G["PROFILE"] / 2 - G["PAN_TOP"]
    c.feature("Panel", "x", 0, [("rect", (-W2, 0), (W2, h), {"w": f'2 * ({Q("RAIL_Y")} + {Q("PROFILE")} / 2)',
                                                             "h": SKIN_H, "pu": f'{Q("RAIL_Y")} + {Q("PROFILE")} / 2'})],
              G["SKIN_T"], +1, depth_expr=Q("SKIN_T"))
    if opening:
        # opening clears the taller of the battery and the tray walls by 4 mm (sweep check found the pack top
        # hitting a 46 mm opening; the 38 mm pack sits lower than the RV-432 walls)
        z0 = G["DRAWER_Z"] - 2 - G["PAN_TOP"]
        z1 = G["DRAWER_Z"] + DRAWER_TOP + 4 - G["PAN_TOP"]
        c.feature("DrawerOpening", "x", 0, [("rect", (-OPENING_HALF_W, z0), (OPENING_HALF_W, z1))], G["SKIN_T"], +1, cut=True)
        # snap-latch catch for the RV-316 hook: a rib on the inside face just above the opening; the hook lip
        # clicks in front of it. Local +x points out of the robot here, so the rib grows toward -x.
        zr = G["DRAWER_Z"] + LATCH_ARM_TOP + LATCH_CLEAR - G["PAN_TOP"]
        c.feature("LatchCatch", "x", 0, [("rect", (-(LATCH_W / 2 + 3), zr), (LATCH_W / 2 + 3, zr + 10))],
                  LATCH_LIP_X[0] - 0.5, -1)
    else:
        # bumper-switch brackets (RV-317): M4 into the MidCross slot; lead hole inboard, below the MidCross
        zm = G["MIDX_Z"] - G["PAN_TOP"]
        c.feature("SwitchBolts", "x", 0, [("circle", (sy * G["BSW_Y"], zm), 4.5) for sy in (1, -1)],
                  G["SKIN_T"], +1, cut=True)
        yl = G["BSW_Y"] - BSW_W / 2 - 2.5
        c.feature("SwitchLeads", "x", 0, [("rectc", (sy * yl, zm - 12.5), 4, 5) for sy in (1, -1)],
                  G["SKIN_T"], +1, cut=True)
        # charge-pad bracket (RV-306): 2x M4 into the MidCross slot, pad wires through a slot below the MidCross
        c.feature("PadBolts", "x", 0, [("circle", (sy * PAD_BOLT_Y, zm), 4.5) for sy in (1, -1)],
                  G["SKIN_T"], +1, cut=True)
        c.feature("PadWires", "x", 0, [("rect", (PAD_WIRE_Y - 4, SKIN_WIRE_Z[0] - G["PAN_TOP"]),
                                                (PAD_WIRE_Y + 4, SKIN_WIRE_Z[1] - G["PAN_TOP"]))],
                  G["SKIN_T"], +1, cut=True)
    # cliff cradles (RV-307): 2x M4 through the skin into the MidCross slot; cable hole inboard, between the
    # bottom ring and the MidCross
    zm = G["MIDX_Z"] - G["PAN_TOP"]
    c.feature("CliffBolts", "x", 0, [("circle", (sy * (G["CLIFF_Y"] + dy), zm), 4.5)
                                     for sy in (1, -1) for dy in (CRADLE_BOLT_Y, -CRADLE_BOLT_Y)],
              G["SKIN_T"], +1, cut=True)
    zc = G["BOTRING_Z"] + G["PROFILE"] / 2 + 4.5 - G["PAN_TOP"]
    c.feature("CliffCables", "x", 0, [("rect", (sy * (G["CLIFF_Y"] - CRADLE_W / 2 - 1) - 4, zc),
                                       (sy * (G["CLIFF_Y"] - CRADLE_W / 2 - 1) + 4, zc + 8)) for sy in (1, -1)],
              G["SKIN_T"], +1, cut=True)
    c.frame("IF_Mount")
    return c.finish()


def p314_skinfront(sw):
    return skin_end(sw, "RV-314", "SkinFront", "Front skin panel", False)


def p315_skinrear(sw):
    return skin_end(sw, "RV-315", "SkinRear", "Rear skin panel with battery drawer opening", True)


def p316_drawerface(sw):
    """Local origin = tray IF_Face (rear end of the tray floor). Face plate + pull handle, outside the tray."""
    c = Cots(sw, "RV-316", "DrawerFace", PR, "Battery drawer face with pull handle and snap latch", source="PRINT",
             color=(0.17, 0.2, 0.24), Material="PETG",
             DimSource="covers rear opening (battery or tray wall + 4 mm); latch hook LATCH_* (2 % strain max)")
    top = DRAWER_TOP + 4
    c.feature("Plate", "x", 0, [("rect", (-FACE_HALF_W, -2), (FACE_HALF_W, top))], 4, -1)
    c.feature("Handle", "x", -4, [("rect", (-35, top - 22), (35, top - 14))], 10, -1)
    c.feature("LatchArm", "x", 0, [("rect", (-LATCH_W / 2, LATCH_ARM_TOP - LATCH_T), (LATCH_W / 2, LATCH_ARM_TOP))],
              LATCH_L, +1)
    x0, x1 = LATCH_LIP_X
    c.feature("LatchLip", "y", -LATCH_W / 2, [("poly", [(x0, LATCH_ARM_TOP), (x0 + LATCH_RAMP, LATCH_ARM_TOP + LATCH_LIP),
                                                         (x1 - LATCH_RAMP, LATCH_ARM_TOP + LATCH_LIP),
                                                         (x1, LATCH_ARM_TOP)])], LATCH_W, +1)
    c.frame("IF_Mount")
    return c.finish()


def p318_xt60bracket(sw):
    """Local origin = layout IF_XT60: top face of the front MidCross on the centreline, x forward. Floor along the
    MidCross top, side walls, and a face plate at the back carrying two M3 heat-set inserts for the carrier's
    shoulder screws. 2x M4 into the MidCross top slot."""
    c = Cots(sw, "RV-318", "XT60Bracket", PR, "Battery connector bracket (holds the floating XT60 carrier)",
             source="PRINT", color=PETG, Material="PETG", DimSource="MidCross top slot; XT60_* in build_300_printed")
    zc = XT60_AXIS_Z - (G["MIDX_Z"] + G["PROFILE"] / 2)          # mating axis above the MidCross top
    xf = 144.0 - G["RAIL_X"]                                       # face plate rear face (carrier flange), local x
    c.feature("Floor", "z", 0, [("rect", (xf + 3, -25), (G["PROFILE"] / 2, 25))], 3, +1)
    c.feature("Face", "x", xf, [("rect", (-25, 0), (25, zc + XT60_FLANGE[1] / 2 + 4))], 3, +1)
    c.feature("Walls", "z", 0, [("rect", (xf + 3, 22), (0, 25)), ("rect", (xf + 3, -25), (0, -22))], 20, +1)
    c.feature("SlotBolts", "z", 0, [("circle", (0, sy * 15), 4.3) for sy in (1, -1)], 3, +1, cut=True)
    c.feature("Inserts", "x", xf, [("circle", (sy * 17, zc), 4.0) for sy in (1, -1)], 3, +1, cut=True)
    c.feature("WireFace", "x", xf, [("rectc", (0, zc), 14, 8)], 3, +1, cut=True)
    c.feature("WireFloor", "z", 0, [("rectc", (xf + 12, 0), 10, 12)], 3, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Carrier", (xf, 0, zc))
    return c.finish()


def p319_xt60carrier(sw):
    """Local origin = flange front face (against the bracket) on the mating axis, x forward. Nose tube around the
    male XT60 pointing back at the drawer; oversized holes let it float XT60_FLOAT_Y / _Z on the shoulder screws.
    The male bottoms on a step at the back of its bore (mating load); epoxy or a cable tie holds it for pull-out."""
    c = Cots(sw, "RV-319", "XT60Carrier", PR, "Floating XT60 carrier (male, robot side)", source="PRINT",
             color=PETG, Material="PETG", DimSource="XT60_* in build_300_printed")
    fy, fz = XT60_FLANGE
    ny, nz = XT60_NOSE
    c.feature("Flange", "x", 0, [("rect", (-fy / 2, -fz / 2), (fy / 2, fz / 2))], 3, -1)
    c.feature("Nose", "x", -3, [("rect", (-ny / 2, -nz / 2), (ny / 2, nz / 2))], 22, -1)
    by, bz = XT60_BODY[0] + 0.2, XT60_BODY[1] + 0.2
    c.feature("Bore", "x", -25, [("rect", (-by / 2, -bz / 2), (by / 2, bz / 2))], 16, +1, cut=True)
    c.feature("TailHole", "x", -9, [("rect", (-7, -3.25), (7, 3.25))], 9, +1, cut=True)
    c.feature("FloatHoles", "x", 0, [("rectc", (sy * 17, 0), 3.2 + 2 * XT60_FLOAT_Y, 3.2 + 2 * XT60_FLOAT_Z)
                                     for sy in (1, -1)], 3, -1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Male", (-25, 0, 0))
    return c.finish()


def p320_xt60traycap(sw):
    """Local origin = tray IF_End: inner end of the tray, on the centreline, on the floor; x forward. Base screwed
    through the tray floor, a block holding the female XT60 (front face XT60_SEAT_X when shut) and a sleeve with a
    funnel mouth that centres the carrier's nose."""
    c = Cots(sw, "RV-320", "XT60TrayCap", PR, "Drawer XT60 cap with sleeve and funnel (female, battery side)",
             source="PRINT", color=PETG, Material="PETG", DimSource="XT60_* in build_300_printed")
    ax = XT60_AXIS_Z - (G["DRAWER_Z"] + G["SM_T"])
    x0, x1 = XT60_SLEEVE_X
    sy, sz = XT60_SLEEVE_MOUTH
    by, bz = XT60_BORE
    c.feature("Base", "z", 0, [("rect", (-26, -14), (x0, 14))], 3, +1)
    c.feature("Block", "z", 0, [("rect", (-14, -sy / 2), (x0, sy / 2))], ax + sz / 2, +1)
    c.feature("Sleeve", "x", x0, [("rect", (-sy / 2, ax - sz / 2), (sy / 2, ax + sz / 2))], x1 - x0, +1)
    c.feature("SleeveBore", "x", x0, [("rect", (-by / 2, ax - bz / 2), (by / 2, ax + bz / 2))], x1 - x0, +1,
              cut=True)
    fy, fz, d = XT60_FUNNEL_HALF_Y, XT60_FUNNEL_HALF_Z, 3.0
    c.feature("FunnelZ", "y", -by / 2, [("poly", [(x1 - d, ax + bz / 2), (x1, ax + bz / 2 + fz), (x1 + 0.5, ax + bz / 2 + fz),
                                                   (x1 + 0.5, ax - bz / 2 - fz), (x1, ax - bz / 2 - fz),
                                                   (x1 - d, ax - bz / 2)])], by, +1, cut=True)
    c.feature("FunnelY", "z", ax - bz / 2, [("poly", [(x1 - d, by / 2), (x1, by / 2 + fy), (x1 + 0.5, by / 2 + fy),
                                                       (x1 + 0.5, -by / 2 - fy), (x1, -by / 2 - fy),
                                                       (x1 - d, -by / 2)])], bz, +1, cut=True)
    ey, ez = XT60_BODY[0] + 0.2, XT60_BODY[1] + 0.2
    c.feature("FemalePocket", "x", x0, [("rect", (-ey / 2, ax - ez / 2), (ey / 2, ax + ez / 2))], 4.0, -1, cut=True)
    c.feature("TailSlot", "x", x0 - 4.0, [("rect", (-7, ax - 3.0), (7, ax + 3.0))], 4.5, -1,
              cut=True)
    c.feature("Screws", "z", 0, [("circle", (-20, s * 9), 3.4) for s in (1, -1)], 3, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Female", (XT60_SEAT_X - 125.0, 0, ax))
    return c.finish()


# ---- power-board enclosure (RV-321 base + RV-322 lid) around the electrical team's RV-532 board -------------------
# Fills the reserved PCB_L x PCB_W x PCB_H volume at IF_Power (local x fwd, y left, z up from the pan top).
# The board interface (outline, M3 pattern, part heights) is RV532_BOARD in cots_data.py.
from cots_data import RV532_BOARD as BRD  # noqa: E402

ENC_WALL, ENC_FLOOR, ENC_LID = 2.5, 3.0, 3.0
ENC_BASE_H = G["PCB_H"] - ENC_LID
ENC_INNER = (G["PCB_L"] - 2 * ENC_WALL, G["PCB_W"] - 2 * ENC_WALL)
STANDOFF_H, STANDOFF_D = 5.0, 7.0
BOARD_HOLES = [(sx * BRD["holes_x"] / 2, sy * BRD["holes_y"] / 2) for sx in (1, -1) for sy in (1, -1)]
ENC_FLOOR_SCREWS = [(sx * 30.0, sy * 53.5) for sx in (1, -1) for sy in (1, -1)]   # M4 down through the pan, nyloc
NOTCH_FRONT, NOTCH_REAR = (40.0, 14.0), (30.0, 10.0)     # (width along y, depth from the wall top), open at the top
LID_HOOK_T, LID_HOOK_L, LID_HOOK_W, LID_HOOK_LIP = 1.5, 16.0, 10.0, 0.8   # L 16: <= 1.2 % across layers
LID_HOOK_X = 25.0                                        # hooks at x +-25 on both side walls
LID_HOOK_LIP_LEN = 6.0                                   # lip length up the hook, from its tip


def p321_powerbase(sw):
    """Local origin = layout IF_Power (pan top, centre of the reserved power volume). Open box, 4 M3 heat-set standoffs
    for the board, 4 M4 holes to the pan beside the board, harness notches open at the top of the front (battery,
    dock, motor drivers) and rear (compute, E-stop) walls with cable-tie slots, inlet vents low in the side walls and
    windows for the lid's snap hooks."""
    c = Cots(sw, "RV-321", "PowerEnclosureBase", PR, "Power board enclosure base (snap lid, M3 standoffs, M4 to pan)",
             source="PRINT", color=PETG, Material="PETG", link_globals=True,
             DimSource="PCB_L x PCB_W envelope; board interface RV532_BOARD in cots_data.py")
    ix, iy = ENC_INNER
    hx, hy, H = ix / 2, iy / 2, ENC_BASE_H
    c.feature("Box", "z", 0, [("rectc", (0, 0), G["PCB_L"], G["PCB_W"], {"w": Q("PCB_L"), "h": Q("PCB_W")})], H, +1)
    c.feature("Cavity", "z", ENC_FLOOR, [("rectc", (0, 0), ix, iy)], H - ENC_FLOOR, +1, cut=True)
    c.feature("Standoffs", "z", ENC_FLOOR, [("circle", p, STANDOFF_D) for p in BOARD_HOLES], STANDOFF_H, +1)
    c.feature("Inserts_M3", "z", ENC_FLOOR + STANDOFF_H, [("circle", p, M3[0]) for p in BOARD_HOLES], M3[1], -1,
              cut=True)
    c.feature("PanScrews_M4", "z", 0, [("circle", p, 4.5) for p in ENC_FLOOR_SCREWS], ENC_FLOOR, +1, cut=True)
    (fw, fd), (rw, rd) = NOTCH_FRONT, NOTCH_REAR
    c.feature("NotchFront", "x", hx, [("rect", (-fw / 2, H - fd), (fw / 2, H))], ENC_WALL, +1, cut=True)
    c.feature("NotchRear", "x", -hx, [("rect", (-rw / 2, H - rd), (rw / 2, H))], ENC_WALL, -1, cut=True)
    c.feature("TieFront", "x", hx, [("rect", (s * (fw / 2 + 2) - 2, H - fd - 6), (s * (fw / 2 + 2) + 2, H - fd - 4))
                                    for s in (1, -1)], ENC_WALL, +1, cut=True)
    c.feature("TieRear", "x", -hx, [("rect", (s * (rw / 2 + 2) - 2, H - rd - 6), (s * (rw / 2 + 2) + 2, H - rd - 4))
                                    for s in (1, -1)], ENC_WALL, -1, cut=True)
    z0, z1 = H - LID_HOOK_L - 0.5, H - LID_HOOK_L + LID_HOOK_LIP_LEN + 0.5      # lip zone with the lid on
    for s in (1, -1):
        side = "L" if s > 0 else "R"
        c.feature(f"HookWindows{side}", "y", s * hy,
                  [("rect", (x - LID_HOOK_W / 2 - 0.5, z0), (x + LID_HOOK_W / 2 + 0.5, z1)) for x in (LID_HOOK_X, -LID_HOOK_X)],
                  ENC_WALL, s, cut=True)
        c.feature(f"Vents{side}", "y", s * hy, [("rect", (x - 1.5, ENC_FLOOR + 2), (x + 1.5, ENC_FLOOR + 12))
                                                for x in (-36.0, -12.0, 12.0, 36.0)], ENC_WALL, s, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Lid", (0, 0, H))
    c.frame("IF_Board", (0, 0, ENC_FLOOR + STANDOFF_H))
    return c.finish()


def p322_powerlid(sw):
    """Local origin = lid underside centre (base IF_Lid). 3 mm plate with vent slots over the board and four snap hooks
    that drop inside the side walls; their 30 deg lips click into the base windows and pull out with a firm lift, so
    no tools are needed under the battery drawer."""
    c = Cots(sw, "RV-322", "PowerEnclosureLid", PR, "Power board enclosure snap lid with vents", source="PRINT",
             color=PETG, Material="PETG", link_globals=True, DimSource="PCB_L x PCB_W; LID_HOOK_* (1.2 % strain max, hooks bend across layers)")
    c.feature("Plate", "z", 0, [("rectc", (0, 0), G["PCB_L"], G["PCB_W"], {"w": Q("PCB_L"), "h": Q("PCB_W")})],
              ENC_LID, +1)
    c.feature("Vents", "z", 0, [("rectc", (0, y), 50, 3) for y in range(-36, 37, 8)], ENC_LID, +1, cut=True)
    y0 = ENC_INNER[1] / 2 - 0.2                                     # hook outer face, 0.2 mm inside the wall
    run = LID_HOOK_LIP / math.tan(math.radians(30))
    for s in (1, -1):
        side = "L" if s > 0 else "R"
        c.feature(f"Hooks{side}", "z", 0, [("rect", (x - LID_HOOK_W / 2, s * (y0 - LID_HOOK_T)), (x + LID_HOOK_W / 2, s * y0))
                                           for x in (LID_HOOK_X, -LID_HOOK_X)], LID_HOOK_L, -1)
        for i, x in enumerate((LID_HOOK_X, -LID_HOOK_X)):
            zt = -LID_HOOK_L
            lip = [(s * y0, zt), (s * (y0 + LID_HOOK_LIP), zt + run), (s * (y0 + LID_HOOK_LIP), zt + LID_HOOK_LIP_LEN - run),
                   (s * y0, zt + LID_HOOK_LIP_LEN)]
            c.feature(f"Lip{side}{i}", "x", x - LID_HOOK_W / 2, [("poly", lip)], LID_HOOK_W, +1)
    c.frame("IF_Mount")
    return c.finish()


PARTS = {"301": p301_head, "302": p302_bezel, "303": p303_wedge, "304": p304_pedestal, "305": p305_bumper,
         "306": p306_padholder, "307": p307_cliffmount, "308": p308_housing, "309": p309_carriage,
         "310": p310_riser, "311": p311_computetray, "312": p312_drivermount, "313": p313_skinside,
         "314": p314_skinfront, "315": p315_skinrear, "316": p316_drawerface, "317": p317_switchbracket,
         "318": p318_xt60bracket, "319": p319_xt60carrier, "320": p320_xt60traycap, "321": p321_powerbase,
         "322": p322_powerlid}

if __name__ == "__main__":
    sw = app()
    ok = 0
    keys = sys.argv[1:] or list(PARTS)
    for k in keys:
        try:
            r = PARTS[k](sw)
            ok += not r["not_fully_defined"]
            print(f"OK   {r['part']:40s} sketches={r['sketches']:2d} not_fully_defined={r['not_fully_defined']}")
        except Exception as e:
            traceback.print_exc()
            print(f"FAIL RV-{k}: {e}")
            for d in (sw.GetDocuments() or []):
                doc = cast(d, "IModelDoc2")
                if doc.GetPathName() == "":
                    sw.QuitDoc(doc.GetTitle())
    print(f"\n{ok}/{len(keys)} parts clean")
