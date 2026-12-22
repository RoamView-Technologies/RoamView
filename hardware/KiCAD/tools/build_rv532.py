"""RV-532 schematic rev 1.0 (2026-12-09).

Applies the 2026-12-09 changes to the 2026-11-30 draft sheets and writes two new sheets.
Usage: python build_rv532.py BASE_DIR   (BASE_DIR holds the 2026-11-30 draft files)

- ESP32 IO: IR receivers and robot-side Hall removed; IO14 = BMS_ALERT, IO5 = DOCKED_N,
  IO4 = RCSW_PWM; J19-J22 in Pololu #3692 order; off-board DFR0601, 37D #4754 motors,
  Pololu #3692 carriers and GY-521 drawn as modules.
- Power: K1/Q1 coil driver replaced by Pololu #2804 RC switch with relay (E-stop in its
  supply); battery and dock charging moved to the new sheets; PACK+ comes from the BMS.
- BMS (new): BQ40Z80 3S gauge + protector, high-side CHG/DSG NFETs, 1 mOhm shunt.
- Docking (new): robot charge input + docked detect, and the RV-600 dock side (off-board).
"""

import os
import shutil
import sys

import sch
import sexpr
from sexpr import Sym, find

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(HERE, "..", "RoamView")
BASE = sys.argv[1] if len(sys.argv) > 1 else PROJ

ROOT_UUID = "b7cc1e3b-c347-4c01-bfd8-05aeaac0de5f"
ESP_SHEET = "1c869c16-05ec-5c26-b15d-f0164636b6a7"
PWR_SHEET = "2c538a7a-ed96-59cc-9d11-56de24d4f807"
BMS_SHEET = "5a0b2c51-5f0e-4f4e-9d0a-76942bb76942"
DOCK_SHEET = "6d0c0600-2b6a-4a8e-9c1e-0600d0c0600a"
BMS_FILE_UUID = "5a0b2c51-0000-4f4e-9d0a-76942bb70001"
DOCK_FILE_UUID = "6d0c0600-0000-4a8e-9c1e-0600d0c00001"

GLOBAL = {
    "+3V3_S",
    "LA_5V",
    "LB_5V",
    "RA_5V",
    "RB_5V",
    "+5V_B",
    "SDA",
    "SCL",
    "PACK+",
    "VMOT",
    "BMS_ALERT",
    "DOCKED_N",
    "RCSW_PWM",
    "LIDAR_TX",
}

DS = "${KIPRJMOD}/../../datasheets/"

# ------------------------------------------------------------------ new library symbols
B = sch.box_symbol
NEW_SYMBOLS = [
    B(
        "BQ40Z80",
        left=[
            ("32", "VC6"),
            ("1", "VC5"),
            ("2", "VC4"),
            ("3", "VC3"),
            ("4", "VC2"),
            ("5", "VC1"),
            (None, None),
            ("8", "SRP"),
            ("6", "SRN"),
            (None, None),
            ("10", "TS1"),
            ("11", "TS2"),
            ("12", "TS3/GPIO"),
            ("13", "TS4/DISP"),
            ("9", "VSS"),
            ("33", "PAD"),
        ],
        right=[
            ("30", "BAT"),
            ("31", "PBI"),
            ("24", "VCC"),
            ("25", "PACK"),
            ("29", "CHG"),
            ("26", "DSG"),
            ("28", "PCHG"),
            ("23", "FUSE"),
            (None, None),
            ("18", "SMBD"),
            ("19", "SMBC"),
            ("20", "LEDA"),
            ("21", "LEDB"),
            ("22", "LEDC"),
            (None, None),
            ("15", "DISP/GPIO"),
            ("16", "PDSG/GPIO"),
            ("17", "PRES"),
        ],
        bottom=[("7", "NC"), ("14", "NC"), ("27", "NC")],
        width=30.48,
    ),
    B(
        "Q_NMOS_PWR",
        left=[("4", "G")],
        right=[("5", "D"), ("1", "S")],
        ref="Q",
        width=7.62,
        hidden_stack={"2": "1", "3": "1"},
    ),
    B(
        "Q_NPN_BCE",
        left=[("1", "B")],
        right=[("2", "C"), ("3", "E")],
        ref="Q",
        width=7.62,
    ),
    B(
        "Q_PMOS_GSD",
        left=[("1", "G")],
        right=[("2", "S"), ("3", "D")],
        ref="Q",
        width=7.62,
    ),
    B(
        "Pololu_2804_RC_Relay",
        left=[("1", "GND"), ("2", "VRC"), ("3", "RC_IN"), ("4", "GOOD"), ("5", "OUT")],
        right=[("6", "COM"), ("7", "NO"), ("8", "NC")],
        ref="A",
        width=15.24,
    ),
    B(
        "DFR0601",
        left=[
            ("1", "VCC"),
            ("2", "PWM1"),
            ("3", "INA1"),
            ("4", "INB1"),
            ("5", "GND"),
            ("6", "VCC"),
            ("7", "PWM2"),
            ("8", "INA2"),
            ("9", "INB2"),
            ("10", "GND"),
        ],
        right=[
            ("11", "P+"),
            ("12", "P-"),
            (None, None),
            ("13", "M1_A"),
            ("14", "M1_B"),
            (None, None),
            ("15", "M2_A"),
            ("16", "M2_B"),
        ],
        ref="A",
        width=15.24,
    ),
    B(
        "Pololu_37D_4754",
        left=[("1", "RED/M+"), ("2", "BLACK/M-")],
        right=[
            ("3", "BLUE/Vcc"),
            ("4", "GREEN/GND"),
            ("5", "YELLOW/A"),
            ("6", "WHITE/B"),
        ],
        ref="M",
        width=30.48,
    ),
    B(
        "Pololu_3692_VL53L4CD",
        left=[
            ("1", "VDD"),
            ("2", "VIN"),
            ("3", "GND"),
            ("4", "SDA"),
            ("5", "SCL"),
            ("6", "XSHUT"),
            ("7", "GPIO1"),
        ],
        ref="A",
        width=10.16,
    ),
    B(
        "GY521_MPU6050",
        left=[
            ("1", "VCC"),
            ("2", "GND"),
            ("3", "SCL"),
            ("4", "SDA"),
            ("5", "XDA"),
            ("6", "XCL"),
            ("7", "AD0"),
            ("8", "INT"),
        ],
        ref="A",
        width=10.16,
    ),
    B(
        "DRV5032_SOT23",
        left=[("1", "VCC"), (None, None)],
        right=[("2", "OUT"), (None, None)],
        bottom=[("3", "GND")],
        ref="U",
        width=12.7,
    ),
    B(
        "MCP1703A_SOT23",
        left=[("3", "VIN"), (None, None)],
        right=[("2", "VOUT"), (None, None)],
        bottom=[("1", "GND")],
        ref="U",
        width=15.24,
    ),
    B("Conn_R_01", right=[("1", "~")], ref="J", width=5.08),
]


def update_library(path):
    t = sexpr.parse(
        open(os.path.join(BASE, "RoamView.kicad_sym"), encoding="utf8").read()
    )
    names = {s[1] for s in sexpr.findall(t, "symbol")}
    import review_fixes
    base_syms = {x[1]: x for x in sexpr.findall(t, "symbol")}
    for s in NEW_SYMBOLS + review_fixes.library_additions(base_syms):
        if s[1] in names:
            t[:] = [
                x
                for x in t
                if not (isinstance(x, list) and x[:1] == ["symbol"] and x[1] == s[1])
            ]
        t.append(s)
    open(path, "w", encoding="utf8", newline="\n").write(sexpr.dump(t) + "\n")
    return sch.Lib(path)


# ------------------------------------------------------------------ helpers
def place(sh, lib, name, ref, value, x, y, nets, rot=0, stubs=None, **kw):
    s = sh.add_symbol(lib, name, ref, value, x, y, rot, **kw)
    sh.connect(lib, s, nets, glob=GLOBAL, stubs=stubs)
    return s


def set_field(sh, ref, name, value):
    s = sh.symbol(ref)
    p = sh.prop(s, name)
    if p is None:
        at = find(s, "at")
        p = [
            Sym("property"),
            name,
            value,
            [Sym("at"), at[1], at[2], 0],
            [Sym("hide"), Sym("yes")],
            [Sym("show_name"), Sym("no")],
            [Sym("do_not_autoplace"), Sym("no")],
            [Sym("effects"), sch.font()],
        ]
        first_pin = next(
            i for i, x in enumerate(s) if isinstance(x, list) and x and x[0] == "pin"
        )
        s.insert(first_pin, p)
    else:
        p[2] = value


def label_from_pin(sh, ref, num):
    """Return the label element reached from a pin through one stub wire."""
    pt = sh.pin_positions(sh.symbol(ref))[num][0]
    for w in sh.items("wire"):
        a, b = sh.wire_pts(w)
        for p, o in ((a, b), (b, a)):
            if sch.key(p) == sch.key(pt):
                for k in ("label", "global_label"):
                    for x in sh.items(k):
                        at = find(x, "at")
                        if sch.key((float(at[1]), float(at[2]))) == sch.key(o):
                            return x
    raise KeyError((ref, num))


def to_global(sh, lbl, new_text=None):
    at = find(lbl, "at")
    pt = (float(at[1]), float(at[2]))
    ang = int(float(at[3]))
    d = {180: (-1, 0), 0: (1, 0), 90: (0, -1), 270: (0, 1)}[ang]
    text = new_text or lbl[1]
    sh.t.remove(lbl)
    sh.add_label(text, pt, d, glob=True)


def label_on_wire(sh, ref, num, text, offset=None):
    """Name the wire that leaves a pin: local label on that wire, on grid, near the pin."""
    pos = sh.pin_positions(sh.symbol(ref))[num][0]
    for w in sh.items("wire"):
        a, b = sh.wire_pts(w)
        if sch.key(b) == sch.key(pos):
            a, b = b, a
        if sch.key(a) != sch.key(pos):
            continue
        n = max(1, int(abs((b[0] - a[0]) + (b[1] - a[1])) / 1.27 / 2))
        dx = (
            (b[0] - a[0]) / max(abs(b[0] - a[0]), 1e-9)
            if abs(b[0] - a[0]) > 0.01
            else 0
        )
        dy = (
            (b[1] - a[1]) / max(abs(b[1] - a[1]), 1e-9)
            if abs(b[1] - a[1]) > 0.01
            else 0
        )
        pt = (a[0] + dx * 1.27 * min(n, 2), a[1] + dy * 1.27 * min(n, 2))
        sh.t.append(
            [
                Sym("label"),
                text,
                [Sym("at"), sch.r2(pt[0]), sch.r2(pt[1]), 0 if dx or not dy else 90],
                [
                    Sym("effects"),
                    sch.font(),
                    [Sym("justify"), Sym("left"), Sym("bottom")],
                ],
                [Sym("uuid"), sch.uid()],
            ]
        )
        return
    raise KeyError((ref, num))


def move_props_left(sh, ref):
    """Put a vertical part's reference/value on its left side (right-justified)."""
    s = sh.symbol(ref)
    at = find(s, "at")
    x, y = float(at[1]), float(at[2])
    for name, dy in (("Reference", -1.27), ("Value", 1.27)):
        p = sh.prop(s, name)
        pa = find(p, "at")
        pa[1], pa[2] = sch.r2(x - 2.54), sch.r2(y + dy)
        eff = find(p, "effects")
        j = find(eff, "justify")
        if j:
            eff.remove(j)
        eff.append([Sym("justify"), Sym("right")])


def value_vertical_left(sh, ref):
    """Value text vertical, just left of the body (keeps it clear of wires on the pin side)."""
    s = sh.symbol(ref)
    lib = find(s, "lib_id")[1]
    bx = sch.body_bbox(sh.libsyms[lib])
    at = find(s, "at")
    x, y = float(at[1]), float(at[2])
    p = sh.prop(s, "Value")
    pa = find(p, "at")
    pa[1], pa[2] = sch.r2(x + bx[0] - 1.27), sch.r2(y + (bx[1] + bx[3]) / 2)
    while len(pa) > 3:
        pa.pop()
    pa.append(90)
    eff = find(p, "effects")
    j = find(eff, "justify")
    if j:
        eff.remove(j)


def wire_corner(sh, start):
    """Follow wires from a pin through one bend; return the bend's far corner (end of 2nd segment)."""
    pts = []
    cur, prev = sch.key(start), None
    for _ in range(2):
        for w in sh.items("wire"):
            a, b = [sch.key(p) for p in sh.wire_pts(w)]
            if cur in (a, b) and w is not prev:
                nxt = b if a == cur else a
                prev, cur = w, nxt
                pts.append(nxt)
                break
    return pts[-1]


def new_sheet(path, file_uuid, title, comment):
    t = [
        Sym("kicad_sch"),
        [Sym("version"), 20260306],
        [Sym("generator"), "eeschema"],
        [Sym("generator_version"), "10.0"],
        [Sym("uuid"), file_uuid],
        [Sym("paper"), "A3"],
        [
            Sym("title_block"),
            [Sym("title"), title],
            [Sym("date"), "2026-12-09"],
            [Sym("rev"), "1.0"],
            [Sym("company"), "RoamView - ENGR 490 Team 3"],
            [Sym("comment"), 1, comment],
        ],
        [Sym("lib_symbols")],
    ]
    open(path, "w", encoding="utf8", newline="\n").write(sexpr.dump(t) + "\n")


def set_title(sh, title=None, comment=None):
    tb = find(sh.t, "title_block")
    find(tb, "date")[1] = "2026-12-09"
    find(tb, "rev")[1] = "1.0"
    if title:
        find(tb, "title")[1] = title
    if comment:
        c = [x for x in sexpr.findall(tb, "comment") if str(x[1]) == "1"]
        if c:
            c[0][2] = comment


# ------------------------------------------------------------------ ESP32 IO
def esp32_sheet(lib):
    sh = sch.Sheet(
        os.path.join(BASE, "ESP32_IO.kicad_sch"),
        inst_path="/%s/%s" % (ROOT_UUID, ESP_SHEET),
    )
    sh.path = os.path.join(PROJ, "ESP32_IO.kicad_sch")
    set_title(sh, "RV-532 ESP32 control, sensors, I2C, off-board modules")

    # IR receivers and robot-side dock Hall are gone (the magnet is on the robot, the dock senses it)
    sh.remove_refs(["J14", "J15", "R44", "R45", "C44", "C45", "J16", "R43"])
    sh.remove_text("IR RECEIVERS (DOCK BEACON)")
    sh.remove_text("DOCK HALL SENSOR")
    sh.remove_items_in(317, 121, 411, 179, kinds=("rectangle",))
    sh.remove_items_in(249, 117, 311, 151, kinds=("rectangle",))
    for x in sh.items("label"):
        if x[1] in ("IR_VS_L", "IR_VS_R"):
            sh.t.remove(x)

    # ESP32 pin re-assignment
    to_global(sh, label_from_pin(sh, "U8", "12"), "BMS_ALERT")  # IO14 (was IR_L)
    to_global(sh, label_from_pin(sh, "U8", "29"), "DOCKED_N")  # IO5 (was DOCK_HALL)
    lbl = label_from_pin(sh, "U8", "35")  # IO15 (was IR_R): unused
    at = find(lbl, "at")
    sh.t.remove(lbl)
    sh._cascade({sch.key((float(at[1]), float(at[2])))})
    sh.add_noconnect(sh.pin_positions(sh.symbol("U8"))["35"][0])
    assert sh.rename_label("K1_EN", "RCSW_PWM", "global_label") == 1  # IO4

    # BMS ALERT pull-up where the dock Hall block was
    sh.add_block("BQ40Z80 ALERT PULL-UP", 250, 118, 310, 150)
    place(
        sh,
        lib,
        "R_H",
        "R43",
        "10k",
        280.67,
        135.89,
        {"1": "+3V3_S", "2": "BMS_ALERT"},
        footprint="Resistor_SMD:R_0805_2012Metric",
        description="BQ40Z80 pin 15 (DISP/GPIO, open drain, 35 V tolerant) mapped as alert; active low",
    )

    # Pololu #3692 carrier pin order: VDD VIN GND SDA SCL XSHUT GPIO1. J19-J22 = carrier pins 2-6.
    for i, j in enumerate(["J19", "J20", "J21", "J22"], 1):
        l3, l4 = label_from_pin(sh, j, "3"), label_from_pin(sh, j, "4")
        l3[1], l4[1] = l4[1], l3[1]
        p = sh.prop(sh.symbol(j), "Value")
        p[2] = "Cliff %d Pololu #3692" % i
        set_field(
            sh,
            j,
            "Description",
            "To Pololu #3692 VL53L4CD carrier pins 2-6: 1 VIN, 2 GND, 3 SDA, 4 SCL, 5 XSHUT. "
            "XSHUT is pulled up to the carrier's 2.8 V VDD and is not 5 V tolerant: "
            "U10 must only pull it low (pin as output low) or release it (pin as input).",
        )
    set_field(
        sh,
        "U10",
        "Description",
        "I/O expander for the four VL53L4CD XSHUT lines (all sensors boot at 0x29; firmware "
        "releases one at a time and re-addresses to 0x30-0x33). Never drive P0-P3 high.",
    )

    # I2C pull-ups: the breakouts already pull up (INA260 x3, Pololu #3692 x4, GY-521).
    for r in ("R20", "R21"):
        sexpr.find(sh.symbol(r), "dnp")[1] = Sym("yes")
        set_field(
            sh,
            r,
            "Description",
            "DNP: module pull-ups already give about 1 k on the bus. "
            "Fit only if the measured bus pull-up is above 4.7 k",
        )

    # E-stop sense: ECS-22 contacts need >= 3 V / 5 mA (spec A31250); 3.3 V / 560 R = 5.9 mA
    sh.prop(sh.symbol("R42"), "Value")[2] = "560R"
    set_field(
        sh,
        "R42",
        "Description",
        "E-stop sense pull-up: 5.9 mA wetting current for the ECS-22 "
        "contact (minimum 5 mA, spec A31250). 19 mW",
    )

    # Encoders: exact part names
    for j, side, a, b in (
        ("J9", "LEFT", "LA_5V", "LB_5V"),
        ("J10", "RIGHT", "RA_5V", "RB_5V"),
    ):
        sh.prop(sh.symbol(j), "Value")[2] = "%s #4754" % side
        set_field(
            sh,
            j,
            "Description",
            "Encoder lead of the %s Pololu #4754 70:1 Metal Gearmotor 37Dx70L mm 12V with 64 CPR "
            "Encoder (Helical Pinion): 1 BLUE Vcc (3.5-20 V), 2 GREEN GND, 3 YELLOW A, 4 WHITE B. "
            "64 CPR x 70 = 4480 counts per wheel turn. RED/BLACK motor leads go to the DFR0601."
            % side.lower(),
        )
        value_vertical_left(sh, j)
        p3 = sh.pin_positions(sh.symbol(j))["3"][0]
        sh.global_label_at(a, (p3[0] + 6.35, p3[1]), (0, 1))
        sh.global_label_at(b, wire_corner(sh, sh.pin_positions(sh.symbol(j))["4"][0]), (-1, 0))
    sh.remove_text("WHEEL ENCODERS (5 V -> 3.3 V)")
    sh.add_text("ENCODERS #4754 (5 V -> 3.3 V)", 251.27, 41.3)
    sh.remove_text("DFR0601 MOTOR DRIVER HEADER + PULL-DOWNS")
    sh.add_text(
        "DFRobot DFR0601 DUAL 12A MOTOR DRIVER: HEADER J8 + PULL-DOWNS", 21.27, 41.3
    )
    sh.prop(sh.symbol("J8"), "Value")[2] = "DFR0601 control"

    # ---- off-board: DFR0601 + both gearmotors
    sh.add_block(
        "OFF-BOARD: DFR0601 + 2x #4754 GEARMOTORS",
        20,
        126,
        154,
        193,
    )
    place(
        sh,
        lib,
        "DFR0601",
        "A1",
        "DFRobot DFR0601",
        45.72,
        157.48,
        {
            "1": "+3V3_S",
            "2": "PWM_L",
            "3": "INA_L",
            "4": "INB_L",
            "5": "GND",
            "6": "+3V3_S",
            "7": "PWM_R",
            "8": "INA_R",
            "9": "INB_R",
            "10": "GND",
            "11": "VMOT",
            "12": "GND",
            "13": "MOT_L_A",
            "14": "MOT_L_B",
            "15": "MOT_R_A",
            "16": "MOT_R_B",
        },
        on_board=False,
        datasheet="https://wiki.dfrobot.com/DFR0601",
        description="DFRobot Dual Channel 12A DC Motor Driver Board (DFR0601). 6.5-37 V, 3-5 V logic. "
        "Truth table: INA=L INB=H fwd (PWM on M_A), INA=H INB=L rev, L/L brake, H/H coast. "
        "Mounted on RV-312, wired to J6 (P+/P-) and J8 (control).",
        fields={"Board": "off-board module"},
    )
    place(
        sh,
        lib,
        "Pololu_37D_4754",
        "M1",
        "LEFT Pololu #4754",
        113.03,
        144.78,
        {
            "1": "MOT_L_A",
            "2": "MOT_L_B",
            "3": "+5V_B",
            "4": "GND",
            "5": "LA_5V",
            "6": "LB_5V",
        },
        on_board=False,
        datasheet="https://www.pololu.com/product/4754",
        description="Pololu #4754: 70:1 Metal Gearmotor 37Dx70L mm 12V with 64 CPR Encoder (Helical "
        "Pinion). 150 RPM, 200 mA no load, 5.5 A stall at 12 V. Left wheel.",
        fields={"Board": "off-board module"},
    )
    place(
        sh,
        lib,
        "Pololu_37D_4754",
        "M2",
        "RIGHT Pololu #4754",
        113.03,
        175.26,
        {
            "1": "MOT_R_A",
            "2": "MOT_R_B",
            "3": "+5V_B",
            "4": "GND",
            "5": "RA_5V",
            "6": "RB_5V",
        },
        on_board=False,
        datasheet="https://www.pololu.com/product/4754",
        description="Pololu #4754: 70:1 Metal Gearmotor 37Dx70L mm 12V with 64 CPR Encoder (Helical "
        "Pinion). 150 RPM, 200 mA no load, 5.5 A stall at 12 V. Right wheel.",
        fields={"Board": "off-board module"},
    )

    # ---- off-board sensor modules
    sh.add_block("OFF-BOARD: 4x POLOLU #3692 + GY-521 MPU-6050", 318, 122, 410, 193)
    for i, (x, y) in enumerate(
        [(339.09, 143.51), (367.03, 143.51), (394.97, 143.51), (339.09, 175.26)], 1
    ):
        place(
            sh,
            lib,
            "Pololu_3692_VL53L4CD",
            "A%d" % (2 + i),
            "Cliff %d Pololu #3692" % i,
            x,
            y,
            {
                "1": None,
                "2": "+3V3_S",
                "3": "GND",
                "4": "SDA",
                "5": "SCL",
                "6": "XSHUT%d" % i,
                "7": None,
            },
            on_board=False,
            datasheet="https://www.pololu.com/product/3692",
            description="Pololu #3692 VL53L4CD Time-of-Flight Distance Sensor Carrier with Voltage "
            "Regulator, 120cm Max. VIN 2.6-5.5 V, I2C level-shifted to VIN, default 0x29.",
            fields={"Board": "off-board module"},
        )
    place(
        sh,
        lib,
        "GY521_MPU6050",
        "A7",
        "GY-521 MPU-6050",
        367.03,
        175.26,
        {
            "1": "+3V3_S",
            "2": "GND",
            "3": "SCL",
            "4": "SDA",
            "5": None,
            "6": None,
            "7": None,
            "8": None,
        },
        on_board=False,
        description="GY-521 breakout, MPU-6050 IMU. AD0 pulled low on the board: 0x68. "
        "Wired to J23.",
        fields={"Board": "off-board module"},
    )
    sh.save()
    return sh


# ------------------------------------------------------------------ Power
def power_sheet(lib):
    sh = sch.Sheet(
        os.path.join(BASE, "Power.kicad_sch"),
        inst_path="/%s/%s" % (ROOT_UUID, PWR_SHEET),
    )
    sh.path = os.path.join(PROJ, "Power.kicad_sch")
    set_title(sh, "RV-532 Power path, motor relay + E-stop, regulators")
    move_props_left(sh, "C6")

    sh.remove_refs(
        [
            "K1",
            "Q1",
            "D2",
            "R1",
            "R2",
            "R3",  # coil driver, replaced by #2804
            "J2",
            "F4",
            "D3",
            "U6",  # charging -> Docking sheet
            "J1",
        ]
    )  # battery -> BMS sheet
    sh.remove_text("DOCK CHARGING INPUT")
    sh.remove_items_in(19, 159, 176, 206, kinds=("rectangle",))
    sh.remove_text("BATTERY INPUT, MAIN FUSE, PACK CURRENT")
    sh.add_text(
        "PACK+ FROM BMS SHEET, MAIN FUSE, MAIN SWITCH, PACK CURRENT", 21.27, 43.3
    )
    sh.remove_text("MOTOR POWER: K1 RELAY WITH HARD E-STOP, MOTOR CURRENT, VMOT")
    sh.add_text("MOTOR POWER: #2804 RELAY + E-STOP, MOTOR CURRENT", 212.09, 96.01)
    sh.prop(sh.symbol("J6"), "Value")[2] = "VMOT out"
    for r in sh.items("rectangle"):
        if sexpr.find(r, "start")[1:] == ["140", "88"]:
            st = sexpr.find(r, "start")
            st[1], st[2] = 128.27, 92.71
            en = sexpr.find(r, "end")
            en[1], en[2] = 298.45, 200

    # F1 now fed from PACK+ (after the BQ40Z80 FETs)
    n = 0
    for x in sh.items("label"):
        if x[1] == "BAT+":
            to_global(sh, x, "PACK+")
            n += 1
    assert n == 1, n
    for x in sh.items("label"):
        if x[1] == "VMOT":
            to_global(sh, x)

    # #2804: relay contacts in the motor feed, coil logic powered from 5 V through E-stop NC #1
    f2 = sh.pin_positions(sh.symbol("F2"))["2"][0]
    sh.add_wire(f2, (f2[0], f2[1] + 2.54))
    sh.add_wire((f2[0], f2[1] + 2.54), (f2[0] + 5.08, f2[1] + 2.54))
    sh.add_label("RLY_COM", (f2[0] + 5.08, f2[1] + 2.54), (1, 0))
    sh.connect(lib, sh.symbol("U2"), {"1": "VMOT_SW"}, glob=GLOBAL)
    sh.connect(lib, sh.symbol("J25"), {"1": "+5V_B", "2": "RCSW_VRC"}, glob=GLOBAL)
    set_field(
        sh,
        "J25",
        "Description",
        "E-stop contact 1 (NC) in the #2804 VRC supply: pressing it drops the relay, no firmware involved",
    )
    sh.prop(sh.symbol("J25"), "Value")[2] = "E-STOP NC #1"

    place(
        sh,
        lib,
        "Conn_L_02",
        "J27",
        "#2804 relay COM/NO",
        190.5,
        116.84,
        {"1": "RLY_COM", "2": "VMOT_SW"},
        footprint="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        description="To #2804 relay terminals: 1 COM, 2 NO. 14 AWG. Relay Omron G5LE-14-DC5, 10 A.",
    )
    place(
        sh,
        lib,
        "74AHCT1G125",
        "U9",
        "74AHCT1G125",
        172.72,
        160.02,
        {"1": "GND", "2": "RCSW_PWM", "3": "GND", "4": "RCSW_IN", "5": "+5V_B"},
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        description="3.3 V -> 5 V buffer for the #2804 RC input (Pololu does not specify RC IN thresholds)",
    )
    place(
        sh,
        lib,
        "R",
        "R2",
        "100k",
        147.32,
        172.72,
        {"1": "RCSW_PWM", "2": "GND"},
        footprint="Resistor_SMD:R_0805_2012Metric",
        description="Holds RC IN low while the ESP32 boots: no pulses = relay off",
    )
    place(
        sh,
        lib,
        "C",
        "C46",
        "100nF",
        134.62,
        172.72,
        {"1": "+5V_B", "2": "GND"},
        footprint="Capacitor_SMD:C_0805_2012Metric",
        description="U9 decoupling",
    )
    place(
        sh,
        lib,
        "Conn_L_03",
        "J26",
        "#2804 RC header",
        213.36,
        160.02,
        {"1": "GND", "2": "RCSW_VRC", "3": "RCSW_IN"},
        footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
        description="To #2804 logic pins by name: 1 GND, 2 VRC, 3 RC IN. GOOD and OUT not used.",
    )
    place(
        sh,
        lib,
        "Pololu_2804_RC_Relay",
        "A2",
        "Pololu #2804",
        256.54,
        177.8,
        {
            "1": "GND",
            "2": "RCSW_VRC",
            "3": "RCSW_IN",
            "4": None,
            "5": None,
            "6": "RLY_COM",
            "7": "VMOT_SW",
            "8": None,
        },
        on_board=False,
        datasheet="https://www.pololu.com/docs/0J60",
        description="Pololu RC Switch with Relay (Assembled), #2804. Relay on when RC pulse > 1696 us "
        "(default). Signal lost 130 ms -> relay off; power-up in safe-start (needs off then on). "
        "VRC 3.75-8.5 V for the relay: fed from +5V_B through E-stop NC #1.",
        fields={"Board": "off-board module"},
    )
    sh.save()
    return sh


# ------------------------------------------------------------------ BMS
def bms_sheet(lib):
    path = os.path.join(PROJ, "BMS.kicad_sch")
    new_sheet(
        path,
        BMS_FILE_UUID,
        "RV-532 Battery management: BQ40Z80 3S gauge and protector",
        "Pack must have a 3S balance lead (JST-XH 4-pin) and a 10k NTC lead",
    )
    sh = sch.Sheet(path, inst_path="/%s/%s" % (ROOT_UUID, BMS_SHEET))
    R8 = "Resistor_SMD:R_0805_2012Metric"
    C8 = "Capacitor_SMD:C_0805_2012Metric"
    BQDS = DS + "KiCAD/TI_BQ40Z80_datasheet.pdf"

    def P(name, ref, val, x, y, nets, **kw):
        return place(sh, lib, name, ref, val, x, y, nets, **kw)

    # pack connections
    sh.add_block("3S2P PACK: POWER (XT60), BALANCE LEAD, THERMISTOR", 20, 34, 104, 120)
    P("Conn_R_02", "J1", "XT60 battery", 40.64, 55.88, {"1": "BATT+", "2": "BATT-"},
      footprint="Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal",
      description="Pack power leads. Pack: 11.1 V 3S2P 18650, see README for the required leads")
    P("Conn_R_04", "J201", "3S balance (JST-XH)", 40.64, 80.01,
      {"1": "BATT-", "2": "CELL1", "3": "CELL2", "4": "CELL3"}, stubs={"1": 12.7},
      footprint="Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
      description="Balance lead: 1 B- (cell 1 -), 2 cell 1 +, 3 cell 2 +, 4 cell 3 + (B+). Kelvin taps")
    P("Conn_R_02", "J202", "Pack NTC 10k", 40.64, 104.14, {"1": "BATT-", "2": "TS1_NTC"},
      footprint="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
      description="10k NTC (Semitec 103AT or equal) taped to the cells: 1 VSS (BATT-), 2 TS1")

    # cell inputs (datasheet Table 4-1: 100 R + 0.1 uF to the next lower input; VC4-VC6 tied to VC3)
    sh.add_block("CELL INPUT FILTERS (3S: VC4-VC6 TIED TO VC3)", 108, 34, 190, 120)
    for i, (src, dst, x) in enumerate((("CELL3", "VC3", 124.46), ("CELL2", "VC2", 147.32), ("CELL1", "VC1", 170.18))):
        P("R", "R%d" % (201 + i), "100R", x, 55.88, {"1": src, "2": dst}, footprint=R8,
          description="Cell input filter and balance current limit (100 R - 1 k recommended)")
    for i, (a_, b_, x) in enumerate((("VC3", "VC2", 129.54), ("VC2", "VC1", 151.13), ("VC1", "BATT-", 172.72))):
        P("C", "C%d" % (201 + i), "100nF 50V", x, 88.9, {"1": a_, "2": b_}, footprint=C8,
          description="Cell input filter, to the next lower cell input")

    # gauge
    sh.add_block("BQ40Z80 GAUGE + PROTECTOR (SMBus 0x0B)", 194, 34, 300, 175)
    P("BQ40Z80", "U201", "BQ40Z80RSMR", 246.38, 101.6,
      {"32": "VC3", "1": "VC3", "2": "VC3", "3": "VC3", "4": "VC2", "5": "VC1",
       "8": "SRP", "6": "SRN", "10": "TS1_NTC", "11": "TS2_NTC", "12": "BATT-", "13": "BATT-",
       "9": "BATT-", "33": "BATT-",
       "30": "BQ_BAT", "31": "BQ_PBI", "24": "BQ_VCC", "25": "BQ_PACK", "29": "CHG_DRV", "26": "DSG_DRV",
       "28": None, "23": "BATT-", "18": "BQ_SDA", "19": "BQ_SCL", "20": "BQ_LEDA", "21": "BQ_LEDB",
       "22": "BQ_LEDC", "15": "BMS_ALERT", "16": "BATT-", "17": "BATT-",
       "7": None, "14": None, "27": None},
      footprint="Package_DFN_QFN:VQFN-32-1EP_4x4mm_P0.4mm_EP2.8x2.8mm", datasheet=BQDS,
      description="TI BQ40Z80 2-6S gauge (Impedance Track: SOC, remaining capacity, SOH) and protector. "
                  "SMBus 0x0B, 100 kHz, clock stretching. Settings in data flash (reprogrammable) via "
                  "BQSTUDIO + EV2400: 3 cells, chemistry ID, design capacity, FET control. "
                  "Pin 15 (DISP/GPIO, open drain) is mapped as the alert output. Verify the RSM pad size.")

    # programming header (EV2400 + BQSTUDIO): data flash, written before the first power-up
    sh.add_block("PROGRAMMING: EV2400 HEADER + SMBus ISOLATION JUMPERS", 304, 124, 410, 175)
    P("Conn_R_02", "JP201", "SDA link", 330.2, 142.24, {"1": "BQ_SDA", "2": "SDA"},
      footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
      description="Shunt fitted in normal use. Remove both JP201/JP202 to program the gauge, so the "
                  "unpowered ESP32, INA260s, TCA9534 and VL53L4CDs do not clamp the bus")
    P("Conn_R_02", "JP202", "SCL link", 330.2, 157.48, {"1": "BQ_SCL", "2": "SCL"},
      footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
      description="Shunt fitted in normal use, removed for programming")
    P("Conn_L_04", "J203", "EV2400 SMBus", 386.08, 147.32,
      {"1": "BQ_SDA", "2": "BQ_SCL", "3": "BQ_VPU", "4": "BATT-"},
      footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
      description="To TI EV2400 SMBus port: 1 SMBD, 2 SMBC, 3 pull-up supply (optional), 4 VSS (BATT-). "
                  "Pack connected while programming")
    P("R", "R217", "4.7k DNP", 356.87, 156.21, {"1": "BQ_VPU", "2": "BQ_SDA"}, footprint=R8,
      description="Fit only if the programmer has no SMBus pull-ups")
    P("R", "R218", "4.7k DNP", 369.57, 156.21, {"1": "BQ_VPU", "2": "BQ_SCL"}, footprint=R8,
      description="Fit only if the programmer has no SMBus pull-ups")
    for r in ("R217", "R218"):
        sexpr.find(sh.symbol(r), "dnp")[1] = Sym("yes")

    # gauge supply and unused LED outputs
    sh.add_block("GAUGE SUPPLY: BAT, PBI, VCC; UNUSED LED OUTPUTS", 304, 34, 410, 120)
    P("D_H", "D201", "BAT46W", 321.31, 50.8, {"2": "BATT+", "1": ""}, footprint="Diode_SMD:D_SOD-123",
      description="BAT diode: keeps the gauge alive when a short pulls the stack down (section 7.3.2.4.1)")
    P("R_H", "R205", "100R", 341.63, 50.8, {"1": "", "2": "BQ_BAT"}, footprint=R8, description="BAT series resistor")
    sh.wire_pins(("D201", "1"), ("R205", "1"))
    P("C", "C204", "100nF 50V", 365.76, 58.42, {"1": "BQ_BAT", "2": "BATT-"}, footprint=C8,
      description="BAT filter")
    P("C", "C205", "2.2uF 10V", 386.08, 58.42, {"1": "BQ_PBI", "2": "BATT-"}, footprint=C8,
      description="PBI backup capacitor, 2.2 uF (section 7.3.2.3.2)")
    P("D_H", "D202", "BAT46W", 321.31, 76.2, {"2": "FET_MID", "1": ""}, footprint="Diode_SMD:D_SOD-123",
      description="VCC diode from the FET common drain (section 7.3.2.4.3)")
    P("R_H", "R206", "100R", 341.63, 76.2, {"1": "", "2": "BQ_VCC"}, footprint=R8, description="VCC series resistor")
    sh.wire_pins(("D202", "1"), ("R206", "1"))
    for i, (net, x) in enumerate((("BQ_LEDA", 331.47), ("BQ_LEDB", 354.33), ("BQ_LEDC", 377.19))):
        P("R", "R%d" % (219 + i), "20k", x, 101.6, {"1": net, "2": "BATT-"}, footprint=R8,
          description="Unused LEDCNTL output: 20 k to VSS (Table 4-1)")

    # current sense
    sh.add_block("CURRENT SENSE: 1 mOhm LOW SIDE (BATT- = VSS, GND = PACK-)", 20, 124, 190, 175)
    P("R_H", "R207", "1m 1W 50ppm", 63.5, 147.32, {"1": "BATT-", "2": "GND"},
      footprint="Resistor_SMD:R_2512_6332Metric",
      description="Sense resistor, e.g. Vishay WSL25121L000FEA. Kelvin traces to R208/R209. "
                  "Charge current flows BATT- -> GND, so SRP is the cell side")
    P("R_H", "R208", "100R", 99.06, 139.7, {"1": "BATT-", "2": "SRP"}, footprint=R8,
      description="SRP filter, required with a 1 mOhm sense resistor (section 7.3.2.2.4)")
    P("R_H", "R209", "100R", 99.06, 157.48, {"1": "GND", "2": "SRN"}, footprint=R8,
      description="SRN filter")
    P("C", "C208", "100pF", 127.0, 148.59, {"1": "SRP", "2": "SRN"}, footprint=C8,
      description="Differential filter across SRP/SRN (section 7.3.2.3.1)")
    P("R", "RT201", "10k NTC 103AT", 152.4, 148.59, {"1": "TS2_NTC", "2": "BATT-"}, footprint=R8,
      description="Board NTC next to Q201/Q202 (TS2)")

    # protection FETs
    sh.add_block("HIGH-SIDE PROTECTION FETs: CHG (CELL SIDE) + DSG (PACK SIDE), COMMON DRAIN", 20, 179, 300, 252)
    P("Q_NMOS_PWR", "Q201", "BSC010N04LS CHG", 68.58, 210.82, {"4": "", "5": "FET_MID", "1": "BATT+"},
      footprint="Package_TO_SOT_SMD:TDSON-8-1",
      description="CHG FET: 40 V, 1.0 mOhm, Vgs +-20 V. Source on BATT+; body diode passes discharge")
    P("Q_NMOS_PWR", "Q202", "BSC010N04LS DSG", 165.1, 210.82, {"4": "", "5": "FET_MID", "1": "PACK+"},
      footprint="Package_TO_SOT_SMD:TDSON-8-1", description="DSG FET: source on PACK+; body diode passes charge")
    P("R_H", "R210", "10k", 38.1, 210.82, {"1": "CHG_DRV", "2": ""}, footprint=R8,
      description="Gate resistor, 10 k (section 7.3.2.4.3)")
    P("R_H", "R211", "10k", 134.62, 210.82, {"1": "DSG_DRV", "2": ""}, footprint=R8, description="Gate resistor, 10 k")
    sh.wire_pins(("R210", "2"), ("Q201", "4"), "CHG_G")
    sh.wire_pins(("R211", "2"), ("Q202", "4"), "DSG_G")
    P("R", "R212", "10M", 50.8, 232.41, {"1": "CHG_G", "2": "BATT+"}, footprint=R8, description="Gate-source bleed")
    P("D", "D203", "BZT52C16", 63.5, 232.41, {"1": "CHG_G", "2": "BATT+"}, footprint="Diode_SMD:D_SOD-123",
      description="16 V gate-source clamp")
    P("R", "R213", "10M", 147.32, 232.41, {"1": "DSG_G", "2": "PACK+"}, footprint=R8, description="Gate-source bleed")
    P("D", "D204", "BZT52C16", 160.02, 232.41, {"1": "DSG_G", "2": "PACK+"}, footprint="Diode_SMD:D_SOD-123",
      description="16 V gate-source clamp")
    P("R_H", "R214", "100R", 205.74, 200.66, {"1": "PACK+", "2": "BQ_PACK"}, footprint=R8,
      description="PACK sense / charger detect, 100 R (section 7.3.2.4.3)")
    P("C", "C209", "100nF 50V", 226.06, 210.82, {"1": "PACK+", "2": "ESD_MID"}, footprint=C8,
      description="PACK+ ESD capacitor 1 of 2 in series (section 7.3.2.2.5)")
    P("C", "C211", "100nF 50V", 241.3, 226.06, {"1": "ESD_MID", "2": "GND"}, footprint=C8,
      description="PACK+ ESD capacitor 2 of 2")
    P("C", "C210", "100nF 50V", 256.54, 210.82, {"1": "BATT+", "2": "BATT-"}, footprint=C8,
      description="Stack decoupling")
    sh.add_text("PACK+ feeds F1 on the Power sheet and the dock charge path on the Docking sheet. "
                "Gauge OCD/SCD limits must trip before the pack's own 7 A protection.", 21.27, 249, 1.27, False)
    sh.save()
    return sh


# ------------------------------------------------------------------ Docking
def docking_sheet(lib):
    path = os.path.join(PROJ, "Docking.kicad_sch")
    new_sheet(
        path,
        DOCK_FILE_UUID,
        "RV-532 Docking: robot charge input and RV-600 dock electronics",
        "Dock-side parts (6xx) are off-board: they belong on the RV-612 pole / dock PCB",
    )
    sh = sch.Sheet(path, inst_path="/%s/%s" % (ROOT_UUID, DOCK_SHEET))
    R8 = "Resistor_SMD:R_0805_2012Metric"
    C8 = "Capacitor_SMD:C_0805_2012Metric"
    OFF = {"Board": "RV-600 dock (not RV-532)"}

    # robot side
    sh.add_block(
        "ROBOT: CHARGE PADS RV-435, FUSE, IDEAL DIODE, CHARGE CURRENT (ON RV-532)",
        20,
        34,
        230,
        100,
    )
    place(
        sh,
        lib,
        "Conn_R_02",
        "J2",
        "Charge pads RV-435",
        35.56,
        63.5,
        {"1": "", "2": "GND"},
        footprint="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
        description="Brass pads RV-435 on the RV-306 holder: upper pad +, lower pad -",
    )
    place(
        sh,
        lib,
        "Fuse_H",
        "F4",
        "3A",
        60.96,
        63.5,
        {"1": "", "2": ""},
        footprint="Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin",
        description="ATO blade, charge path",
    )
    place(
        sh,
        lib,
        "Ideal_Diode_Module",
        "D3",
        "Pololu #5382",
        93.98,
        63.5,
        {"1": "", "2": "GND", "3": ""},
        footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
        description="Pololu Ideal Diode Reverse Voltage Protector, 4-60V, 10A: stops the pack "
        "back-feeding the exposed pads",
    )
    place(
        sh,
        lib,
        "INA260_Breakout",
        "U6",
        "INA260 charge 0x44",
        154.94,
        63.5,
        {"1": "", "2": "PACK+", "3": "+3V3_S", "4": "GND", "5": "SCL", "6": "SDA"},
        footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
        description="Adafruit 4226, A1 jumper closed. Charge enters at PACK+ so the BQ40Z80 CHG FET "
        "can stop it",
    )
    sh.wire_pins(("J2", "1"), ("F4", "1"), "CHG_IN")
    sh.wire_pins(("F4", "2"), ("D3", "1"), "CHG_F")
    sh.wire_pins(("D3", "3"), ("U6", "1"), "CHG_D")

    sh.add_block(
        "ROBOT: CHARGE VOLTAGE PRESENT -> ESP32 IO5 (DOCKED_N)", 20, 104, 230, 160
    )
    place(
        sh,
        lib,
        "R",
        "R301",
        "100k",
        45.72,
        124.46,
        {"1": "CHG_F", "2": ""},
        footprint=R8,
        description="Divider top",
    )
    place(
        sh,
        lib,
        "R",
        "R302",
        "100k",
        45.72,
        143.51,
        {"1": "", "2": "GND"},
        footprint=R8,
        description="Divider bottom: 12.6 V -> 6.3 V gate",
    )
    place(
        sh,
        lib,
        "Q_NMOS_GSD",
        "Q301",
        "2N7002",
        81.28,
        133.35,
        {"1": "", "2": "GND", "3": "DOCKED_N"},
        footprint="Package_TO_SOT_SMD:SOT-23",
        description="Low = voltage on the pads. Not a full docked signal: the Mascot 3546 outputs 0 V once "
        "charging is complete and pulses when it sees no battery",
    )
    sh.wire_pins(("R301", "2"), ("R302", "1"))
    sh.wire_pins(("Q301", "1"), ("R301", "2"), "DOCK_G")
    place(
        sh,
        lib,
        "R",
        "R303",
        "10k",
        106.68,
        124.46,
        {"1": "+3V3_S", "2": "DOCKED_N"},
        footprint=R8,
        description="Pull-up",
    )

    # dock side
    sh.add_block(
        "DOCK RV-600: CHARGER, HALL SENSES ROBOT MAGNET, POLES LIVE ONLY WHEN DOCKED (OFF-BOARD)",
        20,
        166,
        410,
        252,
    )
    place(
        sh,
        lib,
        "Conn_R_02",
        "J601",
        "Mascot 3546 Li 3-cell",
        35.56,
        190.5,
        {"1": "", "2": "DOCK_GND"},
        on_board=False,
        fields=OFF,
        datasheet=DS + "tech-spec-3546-li.pdf",
        description="Mascot 3546 LI, 3-cell version: CC 2.2 A +-0.2 A, CV 12.6 V +-0.1 V (1 h), "
        "100 mA start-up below 9 V, restart at 12.3 V. 0 V output when charge is complete; "
        "short wake-up pulses when no battery is seen (charging method D)",
    )
    place(
        sh,
        lib,
        "Fuse_H",
        "F601",
        "3A",
        71.12,
        190.5,
        {"1": "", "2": ""},
        on_board=False,
        fields=OFF,
        description="Dock fuse",
    )
    place(
        sh,
        lib,
        "MCP1703A_SOT23",
        "U601",
        "MCP1703A-3302",
        99.06,
        190.5,
        {"3": "", "2": "DOCK_3V3", "1": "DOCK_GND"},
        footprint="Package_TO_SOT_SMD:SOT-23",
        on_board=False,
        fields=OFF,
        description="16 V input LDO, 3.3 V for the Hall sensor",
    )
    sh.wire_pins(("J601", "1"), ("F601", "1"), "DOCK_CHG+")
    sh.wire_pins(("F601", "2"), ("U601", "3"), "DOCK_V")
    place(
        sh,
        lib,
        "C",
        "C601",
        "1uF 25V",
        78.74,
        210.82,
        {"1": "DOCK_V", "2": "DOCK_GND"},
        footprint=C8,
        on_board=False,
        fields=OFF,
        description="LDO input",
    )
    place(
        sh,
        lib,
        "C",
        "C602",
        "1uF",
        119.38,
        210.82,
        {"1": "DOCK_3V3", "2": "DOCK_GND"},
        footprint=C8,
        on_board=False,
        fields=OFF,
        description="LDO output",
    )
    place(
        sh,
        lib,
        "DRV5032_SOT23",
        "U602",
        "DRV5032FADBZR",
        147.32,
        190.5,
        {"1": "DOCK_3V3", "2": "HALL_N", "3": "DOCK_GND"},
        footprint="Package_TO_SOT_SMD:SOT-23",
        on_board=False,
        fields=OFF,
        datasheet=DS + "drv5032.pdf",
        description="TI DRV5032FA: omnipolar, push-pull, 20 Hz, BOP 3 mT typ / 4.8 mT max. Output low "
        "with the robot magnet (HW-14 30x10x5) present, either pole. SOT-23: 1 VCC, 2 OUT, 3 GND",
    )
    place(
        sh,
        lib,
        "R",
        "R601",
        "100k",
        167.64,
        205.74,
        {"1": "DOCK_3V3", "2": "HALL_N"},
        footprint=R8,
        on_board=False,
        fields=OFF,
        description="Pull-up (works for open-drain or push-pull output)",
    )
    place(
        sh,
        lib,
        "Q_NMOS_GSD",
        "Q601",
        "2N7002",
        195.58,
        214.63,
        {"1": "HALL_N", "2": "DOCK_GND", "3": "MAG"},
        footprint="Package_TO_SOT_SMD:SOT-23",
        on_board=False,
        fields=OFF,
        description="Inverter",
    )
    place(
        sh,
        lib,
        "R",
        "R602",
        "100k",
        213.36,
        195.58,
        {"1": "DOCK_3V3", "2": "MAG"},
        footprint=R8,
        on_board=False,
        fields=OFF,
        description="Pull-up, MAG high = robot present",
    )
    place(
        sh,
        lib,
        "Q_NMOS_GSD",
        "Q602",
        "2N7002",
        238.76,
        214.63,
        {"1": "MAG", "2": "DOCK_GND", "3": "PFET_G"},
        footprint="Package_TO_SOT_SMD:SOT-23",
        on_board=False,
        fields=OFF,
        description="P-FET gate driver",
    )
    place(
        sh,
        lib,
        "R",
        "R603",
        "100k",
        259.08,
        195.58,
        {"1": "DOCK_V", "2": "PFET_G"},
        footprint=R8,
        on_board=False,
        fields=OFF,
        description="Holds the P-FET off",
    )
    place(
        sh,
        lib,
        "Q_PMOS_GSD",
        "Q603",
        "AO3407A",
        289.56,
        190.5,
        {"1": "PFET_G", "2": "DOCK_V", "3": "POLE+"},
        footprint="Package_TO_SOT_SMD:SOT-23",
        on_board=False,
        fields=OFF,
        description="High-side switch, -30 V, 4.3 A, Vgs +-20 V (sees -12.6 V)",
    )
    place(
        sh,
        lib,
        "Conn_R_01",
        "J602",
        "Pole + (RV-611)",
        330.2,
        190.5,
        {"1": "POLE+"},
        footprint="TestPoint:TestPoint_Pad_4.0x4.0mm",
        on_board=False,
        fields=OFF,
        description="RV-612 pole PCB, Mill-Max 0845 Omniball pin, meets the upper robot pad",
    )
    place(
        sh,
        lib,
        "Conn_R_01",
        "J603",
        "Pole - (RV-611)",
        330.2,
        210.82,
        {"1": "DOCK_GND"},
        footprint="TestPoint:TestPoint_Pad_4.0x4.0mm",
        on_board=False,
        fields=OFF,
        description="RV-612 pole PCB, meets the lower robot pad",
    )
    sh.add_text("Docked: J602 -> robot J2 pin 1 (CHG_IN), J603 -> robot J2 pin 2 (GND).", 21.27, 247.65, 1.27, False)
    sh.add_text("The poles stay dead until U602 sees the robot magnet: no live exposed contacts.",
                21.27, 251.46, 1.27, False)
    sh.save()
    return sh


# ------------------------------------------------------------------ root
def root_sheet(pages, lib):
    """Letter root sheet: one sheet symbol per page plus the reading guide."""
    src = os.path.join(BASE, "RoamView.kicad_sch")
    t = sexpr.parse(open(src, encoding="utf8").read())
    tb = find(t, "title_block")
    find(tb, "rev")[1] = "1.0"
    find(tb, "date")[1] = "2026-12-09"
    find(t, "paper")[1] = "USLetter"
    tpl = sexpr.findall(t, "sheet")[0]
    t[:] = [x for x in t if not (isinstance(x, list) and x and x[0] in ("text", "sheet"))]
    w, h, gap = 44.45, 12.7, 6.35
    for i, (key, fname, sname, suu) in enumerate(pages):
        col, row = i % 5, i // 5
        x, y = 15.24 + col * (w + gap), 17.78 + row * (h + 10.16)
        s = sexpr.parse(sexpr.dump(tpl))
        at = find(s, "at")
        at[1], at[2] = x, y
        sz = find(s, "size")
        sz[1], sz[2] = w, h
        find(s, "uuid")[1] = suu
        for p in sexpr.findall(s, "property"):
            p[2] = sname if p[1] == "Sheetname" else fname
            pa = find(p, "at")
            pa[1], pa[2] = x, (y - 0.7 if p[1] == "Sheetname" else y + h + 0.7)
        find(find(find(s, "instances"), "project"), "path")[2][1] = str(i + 2)
        t.insert(t.index(find(t, "sheet_instances")), s)
    texts = [("RV-532 Power & I/O carrier, rev 1.0", 15.24, 70, 1.8, True),
             ("Power: PACK+ in, main fuse, INA260 x2, Pololu #2804 relay + E-stop, 5 V / 3.3 V regulators.",
              15.24, 75, 1.27, False),
             ("ESP32: DevKit, DFR0601 + 37D #4754 motors, encoders, bumpers, E-stop sense, Pi UART, "
              "I2C (4x Pololu #3692, MPU-6050).", 15.24, 79.5, 1.27, False),
             ("BMS: BQ40Z80 3S gauge (charge %) + protector, FETs, shunt, programming header. Docking: charge input, "
              "charge-voltage detect, RV-600 dock side.", 15.24, 84, 1.27, False)]
    y = 94
    texts.append(("HOW TO READ THIS SCHEMATIC", 15.24, y, 1.5, True))
    col1 = [
        "Reference designators: letter = kind of part, number = which one.",
        "  U   integrated circuit or plug-in module (U8 ESP32, U201 BQ40Z80, U1/U2/U6 INA260 current sensors)",
        "  J   connector: a cable or off-board part plugs in here (J1 battery XT60, J8 motor driver cable)",
        "  JP  jumper: removable shunt linking two pins (JP201/JP202 isolate the BMS for programming)",
        "  F   fuse          R   resistor          RT  thermistor (resistor that senses temperature)",
        "  C   capacitor     D   diode, Zener or TVS (D3 is the Pololu ideal-diode module)",
        "  Q   transistor / MOSFET switch",
        "  A   off-board module, drawn to show its wiring, NOT soldered on this PCB",
        "      (A1 DFR0601 motor driver, A2 #2804 relay, A3-A6 cliff sensors, A7 MPU-6050 IMU)",
        "  M   motor (M1 left, M2 right, Pololu #4754 with encoder)",
        "  #PWR, #FLG  ground symbols and checking flags, not real parts",
        "Numbering: 1-99 Power and ESP32 IO sheets, 2xx BMS, 3xx Docking (robot), 6xx RV-600 dock board.",
        "Values: 10k = 10 000 ohm, 100R = 100 ohm, 1m = 0.001 ohm; 100nF, 2.2uF = capacitance.",
    ]
    col2 = [
        "Symbols and labels:",
        "  Plain text on a wire (PWM_L): net name. Same name on the same sheet = same wire.",
        "  Name in a box with a point (+3V3_S, SDA): global label, connects across ALL sheets.",
        "  Triangle pointing down: GND, 0 V.",
        "  X on a pin end: intentionally not connected.  Big X over a part: DNP, do not fit.",
        "  Dot where wires meet: connected. Wires crossing without a dot are NOT connected.",
        "  Dashed box: one function block; its title says what it does.",
        "  Small numbers at pins = pin numbers; names inside the body = pin functions.",
        "Net names:",
        "  BATT+ / BATT-  raw battery     PACK+  battery after the BMS FETs     VBUS  after main switch",
        "  VMOT  motor supply after the relay     +5V_A  Pi 5     +5V_B  ESP32, sensors, OAK",
        "  +3V3_S  3.3 V logic and sensors     _N at the end (DOCKED_N) = active low",
        "Part numbers and notes: each symbol's Description field, and README_RV-532.md.",
    ]
    for i, line in enumerate(col1):
        texts.append((line, 15.24, y + 5 + i * 3.6, 1.0, i == 0))
    for i, line in enumerate(col2):
        texts.append((line, 142.24, y + 5 + i * 3.6, 1.0, line.endswith(":") and not line.startswith(" ")))
    for txt, x, yy, sz, bold in texts:
        t.insert(len(t) - 1, [Sym("text"), txt, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), x, yy, 0],
                              [Sym("effects"), sch.font(sz, bold), [Sym("justify"), Sym("left"), Sym("bottom")]],
                              [Sym("uuid"), sch.uid()]])
    import review_fixes
    rs = sch.Sheet.__new__(sch.Sheet)
    rs.t, rs.project, rs.inst_path = t, "RoamView", "/" + ROOT_UUID
    rs.libsyms = {x[1]: x for x in sexpr.findall(find(t, "lib_symbols"), "symbol")}
    rs.path = os.path.join(PROJ, "RoamView.kicad_sch")
    review_fixes.root_additions(rs, lib, ROOT_UUID)
    t = rs.t
    t.append(t.pop(t.index(find(t, "sheet_instances"))))
    open(os.path.join(PROJ, "RoamView.kicad_sch"), "w", encoding="utf8", newline="\n").write(sexpr.dump(t) + "\n")


def update_project(pages):
    import json
    p = os.path.join(PROJ, "RoamView.kicad_pro")
    d = json.load(open(p, encoding="utf8"))
    d["sheets"] = [[ROOT_UUID, "Root"]] + [[suu, sname] for _, _, sname, suu in pages]
    open(p, "w", encoding="utf8", newline="\n").write(json.dumps(d, indent=2) + "\n")


def main():
    lib = update_library(os.path.join(PROJ, "RoamView.kicad_sym"))
    esp32_sheet(lib)
    power_sheet(lib)
    bms_sheet(lib)
    docking_sheet(lib)
    import review_fixes
    review_fixes.apply(PROJ, lib)
    # US Letter: split the A3 working sheets into Letter pages
    import paginate
    import letter_layout
    pages, made_global = paginate.build_pages(
        PROJ, ROOT_UUID, letter_layout,
        {"Power.kicad_sch": PWR_SHEET, "ESP32_IO.kicad_sch": ESP_SHEET,
         "BMS.kicad_sch": BMS_SHEET, "Docking.kicad_sch": DOCK_SHEET}, GLOBAL)
    root_sheet(pages, lib)
    update_project(pages)
    print("Letter pages:", ", ".join(f for _, f, _, _ in pages))
    print("labels made global:", ", ".join(made_global))
    print("rev 1.0 sheets written")


if __name__ == "__main__":
    main()
