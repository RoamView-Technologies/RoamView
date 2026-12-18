"""Charging dock parts (Dock folder), RV-601 to RV-613.

The dock's origin is the robot's base_footprint when docked (ROS axes: x from the robot toward the dock, y left,
z up, floor at z = 0). The robot meets the dock with two front-facing brass pads (RV-435 on RV-306) stacked on its
centreline: + at CONTACT_Z + CONTACT_DZ, - at CONTACT_Z - CONTACT_DZ, face at CONTACT_X. Each pole of the dock is a
sprung carrier (RV-603) carrying a small PCB (RV-612) with two Mill-Max Omniball pins (RV-611) one above the other on
the centreline. Pins on the centreline make lateral error a slide along a pad, and yaw no longer loads one pole before
the other; the two carriers still move on their own for pitch and height.

Docked positions along x (all from the globals):
    pad face          CONTACT_X                       pins touch here at their working height PIN_WORK
    carrier face      CONTACT_X + PIN_WORK            DOCK_NOM into the carrier travel (free = DOCK_NOM less)
    housing face      CONTACT_X + PAD_RECESS + DOCK_OVER
                      the robot's bumper reaches it after DOCK_OVER of over-travel: the bumper switches are the
                      hard stop, while the carriers still have travel left (DOCK_TRAVEL)
    tag face          LENS_X + DOCK_TAG_DIST

    python build_600_dock.py [601 602 ...]
"""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(__file__))
from cots import Cots  # noqa: E402
from rv_sw import app, cast, read_globals  # noqa: E402

G = read_globals()
DK = "Dock"
PETG_DK, ALU = (0.22, 0.25, 0.29), (0.82, 0.83, 0.85)
M3, M4 = (4.0, 5.7), (5.6, 8.1)              # heat-set insert hole d x depth

# ---- Mill-Max 0845-0-15-20-52-14-11-0 Omniball (DigiKey): working height 9.75 max / 9.00 rec / 8.23 min,
#      plunger d3.96, SMT land d4.75, 22 gf initial / 72 gf mid stroke, 10.4 A
PIN_FREE, PIN_WORK, PIN_MIN, PIN_D, PIN_LAND = 9.75, 9.00, 8.23, 3.96, 4.75
PIN_DZ = 6.0                                  # two pins per pole, one above the other about the pole centre

# ---- carrier and housing
CAR_W, CAR_H, CAR_L1 = 26.0, 24.0, 12.0       # front body (runs in the lip)
FLG_W, FLG_H, FLG_L = 30.0, 28.0, 15.0        # guide block behind the lip (runs in the chamber)
BOSS_D, BOSS_L, WIRE_D = 6.0, 5.0, 2.5        # spring pilot and pole wire hole
PCB_W, PCB_H, PCB_T = 22.0, 20.0, 1.6
CLR = 0.3                                     # sliding clearance per side
LIP = 4.0                                     # housing front wall
HOUS_W2, HOUS_H, HOUS_D = 40.0, 127.0, 53.0   # housing half width (narrow: under yaw a bumper corner arrives
#                                               early), height above the plate, depth
BAY_W2, BAY_Z1 = 34.0, 45.0                   # electronics bay under the pole chambers
INS_Y = 37.0                                  # floor and cover inserts, in the side walls
PLATE_T, PLATE_W2, PLATE_X1 = 3.0, 150.0, 375.0
UP_T, UP_W2, UP_TOP, UP_FLANGE = 2.0, 110.0, 520.0, 60.0
TAG_T = 0.5

# ---- spring (one per pole): stainless compression spring, OD ~9, wire 0.5, free ~42, rate ~0.08 N/mm
SPR_D, SPR_WIRE, SPR_FREE, SPR_K, SPR_TURNS = 8.5, 0.5, 42.0, 0.08, 9


def X():
    """Docked x positions (dock frame) of every interface."""
    cx = G["CONTACT_X"]
    d = dict(pad=cx, car_nom=cx + PIN_WORK, house=cx + G["PAD_RECESS"] + G["DOCK_OVER"],
             tag=G["LENS_X"] + G["DOCK_TAG_DIST"])
    d["car_free"] = d["car_nom"] - G["DOCK_NOM"]
    d["car_bottom"] = d["car_free"] + G["DOCK_TRAVEL"]
    d["cover"] = d["house"] + HOUS_D
    d["upright"] = d["tag"] + TAG_T
    assert d["car_free"] + CAR_L1 >= d["house"] + LIP - 1e-6, "carrier guide block clears the lip when free"
    # bumper meets the housing at robot over-travel DOCK_OVER: carriers then at car_nom + DOCK_OVER < bottom
    assert d["car_nom"] + G["DOCK_OVER"] < d["car_bottom"], "carriers bottom out before the bumper stop"
    assert d["cover"] + 3 < d["upright"], "housing cover runs into the tag upright"
    return d


def spring_len(car_face):
    """Seat-to-seat spring length for a carrier front face at x (dock frame)."""
    return X()["cover"] - (car_face + CAR_L1 + FLG_L)


# ------------------------------------------------------------------ parts
def p601_plate(sw):
    """Local origin = dock origin (robot base_footprint when docked) on the floor. Carries the dock frames."""
    x = X()
    c = Cots(sw, "RV-601", "DockBasePlate", DK, "Dock base plate, 3mm 5052, floor-anchored", source="SHEET",
             color=ALU, Material="5052-H32 3.0mm",
             DimSource="front edge on the housing face; 4x floor screws + VHB pads (the dock must not slide)")
    c.sheet("Plate", "z", 0, [("rect", (x["house"], -PLATE_W2), (PLATE_X1, PLATE_W2))], PLATE_T, PLATE_T,
            want=("z", 0, PLATE_T))
    hx = [x["house"] + 10, x["house"] + HOUS_D - 10]
    ux = [x["upright"] + 20, x["upright"] + 45]
    holes = [("circle", (px, sy * INS_Y), 4.5) for px in hx for sy in (1, -1)]
    holes += [("circle", (px, sy * 80), 4.5) for px in ux for sy in (1, -1)]
    holes += [("circle", (px, sy * 135), 5.0) for px in (x["house"] + 15, PLATE_X1 - 15) for sy in (1, -1)]
    c.feature("Holes", "z", 0, holes, PLATE_T, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Housing", (x["house"], 0, PLATE_T))
    c.frame("IF_Upright", (x["upright"], 0, PLATE_T))
    return c.finish()


def p602_housing(sw):
    """Local origin = housing front face, plate top, y = 0. Two pole chambers (+ above -) open to the back (the RV-605
    cover closes them and seats the springs), a sensor pocket between them behind a 1.5 mm skin, facing the robot's
    magnet, an electronics bay underneath, two LED windows in the front wall."""
    x = X()
    zc, dz = G["CONTACT_Z"] - PLATE_T, G["CONTACT_DZ"]
    c = Cots(sw, "RV-602", "DockHousing", DK, "Dock housing: 2 sprung pole chambers, sensor pocket, electronics bay",
             source="PRINT", color=PETG_DK, Material="PETG", Print="standing on its back face, 4 perimeters",
             DimSource="poles at CONTACT_Z +- CONTACT_DZ; front face DOCK_OVER ahead of the bumper when docked")
    c.feature("Body", "x", 0, [("rect", (-HOUS_W2, 0), (HOUS_W2, HOUS_H))], HOUS_D, +1)
    poles = [(0, zc + sz * dz) for sz in (1, -1)]
    c.feature("Lip", "x", 0, [("rectc", p, CAR_W + 2 * CLR, CAR_H + 2 * CLR) for p in poles], LIP, +1, cut=True)
    c.feature("Chambers", "x", HOUS_D, [("rectc", p, FLG_W + 2 * CLR, FLG_H + 2 * CLR) for p in poles],
              HOUS_D - LIP, -1, cut=True)
    web = 2 * dz - FLG_H - 2 * CLR
    assert web - 5.0 >= 4.0, f"web between the chambers too thin for the sensor pocket ({web:.1f})"
    c.feature("SensorPocket", "x", HOUS_D, [("rectc", (0, zc), 12.0, 5.0)], HOUS_D - 1.5, -1, cut=True)
    assert BAY_Z1 + 3 <= zc - dz - FLG_H / 2 - CLR, "bay roof too thin"
    c.feature("Bay", "x", HOUS_D, [("rect", (-BAY_W2, 3), (BAY_W2, BAY_Z1))], HOUS_D - LIP, -1, cut=True)
    c.feature("LEDs", "x", 0, [("circle", (sy * 22, 25), 5.2) for sy in (1, -1)], LIP, +1, cut=True)
    c.feature("FloorInserts_M4", "z", 0, [("circle", (px, sy * INS_Y), M4[0]) for px in (10, HOUS_D - 10)
                                          for sy in (1, -1)], M4[1], +1, cut=True)
    c.feature("CoverInserts_M3", "x", HOUS_D, [("circle", (sy * INS_Y, pz), M3[0]) for sy in (1, -1)
                                               for pz in (10, HOUS_H - 10)], M3[1], -1, cut=True)
    car = x["car_nom"] - x["house"]
    c.frame("IF_Mount")
    c.frame("IF_PolePos", (car, 0, zc + dz))
    c.frame("IF_PoleNeg", (car, 0, zc - dz))
    c.frame("IF_Sensor", (1.5, 0, zc))
    c.frame("IF_Cover", (HOUS_D, 0, 0))
    return c.finish()


def p603_carrier(sw):
    """Local origin = carrier front face centre (PCB face), x into the dock. Front body runs in the housing lip,
    the guide block in the chamber; the spring sits on the rear pilot. The pole wire runs through the centre."""
    c = Cots(sw, "RV-603", "PoleCarrier", DK, "Sprung pole carrier (used x2): PCB pocket, spring pilot, wire hole",
             source="PRINT", color=(0.85, 0.36, 0.12), Material="PETG",
             Print="front face down; ream the outside to slide freely",
             DimSource=f"{CAR_W:g}x{CAR_H:g} body in a {CAR_W + 2 * CLR:g} lip; {FLG_W:g}x{FLG_H:g} guide; "
                       f"DOCK_TRAVEL travel")
    c.feature("Body", "x", 0, [("rectc", (0, 0), CAR_W, CAR_H)], CAR_L1, +1)
    c.feature("Guide", "x", CAR_L1, [("rectc", (0, 0), FLG_W, FLG_H)], FLG_L, +1)
    c.feature("Pilot", "x", CAR_L1 + FLG_L, [("circle", (0, 0), BOSS_D)], BOSS_L, +1)
    c.feature("PCB_Pocket", "x", 0, [("rectc", (0, 0), PCB_W + 0.4, PCB_H + 0.4)], PCB_T, +1, cut=True)
    c.feature("WireHole", "x", PCB_T, [("circle", (0, 0), WIRE_D)], CAR_L1 + FLG_L + BOSS_L - PCB_T, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Spring", (CAR_L1 + FLG_L, 0, 0))
    return c.finish()


def p604_upright(sw):
    """Local origin = upright front face at the plate top, y = 0. 2 mm L bracket: the tag face plus a foot flange
    bolted to the plate."""
    c = Cots(sw, "RV-604", "TagUpright", DK, "AprilTag upright, 2mm 5052 L bracket", source="SHEET", color=ALU,
             Material="5052-H32 2.0mm", DimSource="front face at LENS_X + DOCK_TAG_DIST + tag thickness")
    h = UP_TOP - PLATE_T
    c.sheet("Upright", "y", -UP_W2, [("path", [(0, h), (0, 0), (UP_FLANGE, 0)])], UP_T, UP_T, depth=2 * UP_W2,
            sign=+1, want=("x", 0, UP_FLANGE))
    c.feature("FootHoles", "z", 0, [("circle", (px, sy * 80), 4.5) for px in (20, 45) for sy in (1, -1)],
              UP_T, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_Tag", (0, 0, G["DOCK_TAG_Z"] - PLATE_T), flip_x=True)
    return c.finish()


def p605_cover(sw):
    """Local origin = cover front face (housing back), plate top, y = 0. Closes the chambers and the bay, seats the
    two springs on pilots, passes the pole wires and the charger lead."""
    zc, dz = G["CONTACT_Z"] - PLATE_T, G["CONTACT_DZ"]
    poles = [(0, zc + sz * dz) for sz in (1, -1)]
    c = Cots(sw, "RV-605", "DockBackCover", DK, "Dock back cover: spring seats, wire and charger-lead holes",
             source="PRINT", color=PETG_DK, Material="PETG", Print="flat",
             DimSource="4x M3 into the housing inserts")
    c.feature("Plate", "x", 0, [("rect", (-HOUS_W2, 0), (HOUS_W2, HOUS_H))], 3, +1)
    c.feature("Pilots", "x", 0, [("circle", p, BOSS_D) for p in poles], BOSS_L, -1)
    c.feature("Holes", "x", -BOSS_L, [("circle", p, WIRE_D) for p in poles], BOSS_L + 3, +1, cut=True)
    c.feature("Screws_M3", "x", 0, [("circle", (sy * INS_Y, pz), 3.4) for sy in (1, -1) for pz in (10, HOUS_H - 10)],
              3, +1, cut=True)
    c.feature("Grommets", "x", 0, [("circle", (sy * 20, 30), 6.0) for sy in (1, -1)] + [("circle", (0, 15), 10.0)],
              3, +1, cut=True)
    c.frame("IF_Mount")
    for nm, sz in (("IF_SpringPos", 1), ("IF_SpringNeg", -1)):
        c.frame(nm, (0, 0, zc + sz * dz), flip_x=True)
    return c.finish()


def p606_tag(sw):
    """Local origin = tag back face centre, x out of the printed face."""
    s = G["DOCK_TAG_SIZE"]
    c = Cots(sw, "RV-606", "AprilTag_36h11_id0", DK, f"AprilTag tag36h11 id 0, {s:g} mm black square",
             source="PRINT", color=(0.05, 0.05, 0.05), Material="matte laminated print",
             DimSource=f"DOCK_TAG_SIZE (black edge); print {s * 1.25:g} mm square with the white quiet zone")
    c.feature("Tag", "x", 0, [("rectc", (0, 0), s, s)], TAG_T, +1)
    c.frame("IF_Mount")
    return c.finish()


def p611_pin(sw):
    """Mill-Max 0845-0-15-20-52-14-11-0 Omniball, modelled at its recommended working height (the docked state).
    Local origin = solder land centre, x along the plunger. Barrel and tip shape APPROX until the vendor STEP is in."""
    c = Cots(sw, "RV-611", "Pin_MillMax_0845", r"COTS\Electronics",
             "Mill-Max 0845-0-15-20-52-14-11-0 Omniball spring pin, SMT, 10.4 A", source="COTS",
             color=(0.83, 0.69, 0.22), Manufacturer="Mill-Max", Mass_g="0.5", MPN="0845-0-15-20-52-14-11-0",
             DimSource="DigiKey: working height 9.75/9.00/8.23, plunger d3.96, land d4.75; barrel APPROX")
    c.feature("Barrel", "x", 0, [("circle", (0, 0), PIN_LAND)], 5.5, +1)
    c.feature("Plunger", "x", 5.5, [("circle", (0, 0), PIN_D)], PIN_WORK - 5.5, +1)
    c.frame("IF_Mount")
    c.frame("IF_Tip", (PIN_WORK, 0, 0))
    return c.finish()


def p612_pcb(sw):
    """Local origin = PCB front face centre, x into the board. Pins stand on the front face, pointing -x."""
    c = Cots(sw, "RV-612", "DockPolePCB", r"COTS\Electronics", "Dock pole PCB (used x2): 2 Omniball lands + wire pad",
             source="ENVELOPE", color=(0.1, 0.45, 0.2), Material="FR4 1.6mm, 2 oz Cu", Mass_g="3",
             DimSource=f"{PCB_W:g} x {PCB_H:g}; pins at +-{PIN_DZ:g} on the centreline")
    c.feature("Board", "x", 0, [("rectc", (0, 0), PCB_W, PCB_H)], PCB_T, +1)
    c.feature("WirePad", "x", 0, [("circle", (0, 0), 1.2)], PCB_T, +1, cut=True)
    c.frame("IF_Mount")
    c.frame("IF_PinT", (0, 0, PIN_DZ), flip_x=True)
    c.frame("IF_PinB", (0, 0, -PIN_DZ), flip_x=True)
    return c.finish()


def p613_spring(sw):
    """Pole spring at its docked length (rigid in the assembly; the travel is checked in dock_tolerance.py).
    Local origin = cover seat, coil along local +z; IF_Mount turns local z onto the frame's x."""
    L = spring_len(X()["car_nom"])
    c = Cots(sw, "RV-613", "DockSpring", r"COTS\Hardware",
             f"Pole spring, stainless, OD {SPR_D + SPR_WIRE:g}, wire {SPR_WIRE:g}, free {SPR_FREE:g}, "
             f"~{SPR_K:g} N/mm (used x2)", source="COTS", color=(0.75, 0.76, 0.78), Mass_g="0.6",
             DimSource=f"modelled at docked length {L:.1f}; buy to spec (Lee Spring LC stainless or equal)")
    c.coil("Coil", SPR_D, SPR_WIRE, L, SPR_TURNS)
    c.frame("IF_Mount", x="z", y="y")
    return c.finish()


PARTS = {"601": p601_plate, "602": p602_housing, "603": p603_carrier, "604": p604_upright, "605": p605_cover,
         "606": p606_tag, "611": p611_pin, "612": p612_pcb, "613": p613_spring}

if __name__ == "__main__":
    print({k: round(v, 2) for k, v in X().items()},
          {f"spring {k}": round(spring_len(X()[k]), 1) for k in ("car_free", "car_nom", "car_bottom")})
    sw = app()
    for k in sys.argv[1:] or list(PARTS):
        try:
            r = PARTS[k](sw)
            print(f"OK   {r['part']:40s} sketches={r['sketches']:2d} not_fully_defined={r['not_fully_defined']}")
        except Exception as e:
            traceback.print_exc()
            print(f"FAIL RV-{k}: {e}")
            for d in (sw.GetDocuments() or []):
                doc = cast(d, "IModelDoc2")
                if doc.GetPathName() == "":
                    sw.QuitDoc(doc.GetTitle())
