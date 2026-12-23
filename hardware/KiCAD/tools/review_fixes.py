"""PR #79 review fixes, applied to the A3 working sheets before they are split into Letter pages.

#7/#10  D36V50F5 EN pins pulled up to VIN (100 k), every floating pin documented.
#14     Plug-in modules drawn as the socket/land on the PCB (reference J), the module itself
        listed as a BOM-only item (reference A) on the root page.
#20/#21 Connector families and pin orders: keyed housings, ground first, no two different
        pinouts share a family and pin count unless swapping them is harmless.
#6      Manufacturer and MPN on every part that is not R/C/L (unconfirmed ones flagged).
#9      Mounting holes (M3) with a 0 R DNP option to tie them to GND.
"""
import os

import sch
import sexpr
from sexpr import Sym, find, findall


# ------------------------------------------------------------------ symbol helpers
def custom_symbol(name, rect, pins, ref="J", texts=()):
    """pins: (num, name, x, y, angle, length, hidden). Lib coordinates (y up)."""
    def font():
        return [Sym("font"), [Sym("size"), 1.27, 1.27]]
    plist = []
    for num, nm, x, y, a, ln, hid in pins:
        p = [Sym("pin"), Sym("passive"), Sym("line"), [Sym("at"), x, y, a], [Sym("length"), ln]]
        if hid:
            p.append([Sym("hide"), Sym("yes")])
        p += [[Sym("name"), nm, [Sym("effects"), font()]], [Sym("number"), num, [Sym("effects"), font()]]]
        plist.append(p)
    x0, y0, x1, y1 = rect
    body = [Sym("symbol"), name + "_0_1",
            [Sym("rectangle"), [Sym("start"), x0, y1], [Sym("end"), x1, y0],
             [Sym("stroke"), [Sym("width"), 0.254], [Sym("type"), Sym("default")]],
             [Sym("fill"), [Sym("type"), Sym("background")]]]]
    for t, tx, ty in texts:
        body.append([Sym("text"), t, [Sym("at"), tx, ty, 0], [Sym("effects"), font()]])

    def prop(n, v, y, hide=False):
        p = [Sym("property"), n, v, [Sym("at"), 0, y, 0]]
        if hide:
            p.append([Sym("hide"), Sym("yes")])
        return p + [[Sym("effects"), font()]]
    return [Sym("symbol"), name, [Sym("pin_names"), [Sym("offset"), 1.016]],
            [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")], [Sym("on_board"), Sym("yes")],
            prop("Reference", ref, y1 + 1.27), prop("Value", name, y0 - 1.27),
            prop("Footprint", "", 0, True), prop("Datasheet", "", 0, True), prop("Description", "", 0, True),
            body, [Sym("symbol"), name + "_1_1"] + plist]


def renumbered(lib_tree_syms, base, newname, mapping):
    """Copy of a library symbol with pin numbers remapped (positions unchanged)."""
    src = lib_tree_syms[base]
    cp = sexpr.parse(sexpr.dump(src))
    cp[1] = newname
    for sub in findall(cp, "symbol"):
        sub[1] = sub[1].replace(base, newname, 1)
        for p in findall(sub, "pin"):
            num = find(p, "number")
            if num[1] in mapping:
                num[1] = mapping[num[1]]
    return cp


SYMBOLS = [
    # Pololu D36V50F5 (#4091): 2x6 header, columns EN|PG, VRP, VIN, GND, GND, VOUT (Pololu pictures 0J10742/0J10735).
    # Odd pins = edge row, even = inner row. EN (1) and PG (2) share a column; the other columns are one signal.
    # VIN/GND/VOUT keep the old symbol's pin positions so the existing wiring stays valid.
    custom_symbol("D36V50F5_Socket", (-10.16, -3.81, 10.16, 3.81), [
        ("5", "VIN", -11.43, 1.27, 0, 1.27, False), ("6", "VIN", -11.43, 1.27, 0, 1.27, True),
        ("11", "VOUT", 11.43, 1.27, 180, 1.27, False), ("12", "VOUT", 11.43, 1.27, 180, 1.27, True),
        ("7", "GND", 11.43, -1.27, 180, 1.27, False), ("8", "GND", 11.43, -1.27, 180, 1.27, True),
        ("9", "GND", 11.43, -1.27, 180, 1.27, True), ("10", "GND", 11.43, -1.27, 180, 1.27, True),
        ("1", "EN", -6.35, -6.35, 90, 2.54, False),
        ("2", "PG", -1.27, -6.35, 90, 2.54, False),
        ("3", "VRP", 3.81, -6.35, 90, 2.54, False), ("4", "VRP", 3.81, -6.35, 90, 2.54, True)]),
    # Adafruit 4226 INA260: header VCC GND SCL SDA ALERT VBUS + terminal VIN+ VIN-.
    custom_symbol("INA260_4226_Land", (-12.7, -2.54, 12.7, 8.89), [
        ("1", "V+", -15.24, 0, 0, 2.54, False), ("2", "V-", 15.24, 0, 180, 2.54, False),
        ("3", "VCC", -7.62, -5.08, 90, 2.54, False), ("4", "GND", -2.54, -5.08, 90, 2.54, False),
        ("5", "SCL", 2.54, -5.08, 90, 2.54, False), ("6", "SDA", 7.62, -5.08, 90, 2.54, False),
        ("7", "ALERT", -10.16, 11.43, 270, 2.54, False), ("8", "VBUS", 10.16, 11.43, 270, 2.54, False)]),
    # Pololu #5382: pads VIN, GND, VOUT, GND.
    custom_symbol("Pololu_5382_Land", (-6.35, -2.54, 6.35, 2.54), [
        ("1", "IN", -8.89, 0, 0, 2.54, False), ("3", "OUT", 8.89, 0, 180, 2.54, False),
        ("2", "GND", 0, -5.08, 90, 2.54, False), ("4", "GND", 0, -5.08, 90, 2.54, True)]),
    custom_symbol("MountingHole_Pad", (-1.27, -1.27, 1.27, 1.27), [("1", "~", 0, -3.81, 90, 2.54, False)],
                  ref="H"),
    custom_symbol("Module_BOM", (-17.78, -1.27, 17.78, 1.27), [], ref="A"),
]
VARIANTS = [  # (base, new name, pin-number mapping)
    ("Conn_R_02", "Conn_R_02_GND1", {"1": "2", "2": "1"}),
    ("Conn_L_02", "Conn_L_02_GND1", {"1": "2", "2": "1"}),
    ("Conn_R_04", "Conn_R_04_GND1", {"1": "2", "2": "1"}),
    ("Conn_R_04", "Conn_R_04_Qwiic", {"1": "2", "2": "1", "3": "4", "4": "3"}),
    ("Conn_R_05", "Conn_R_05_GND1", {"1": "2", "2": "1"}),
    ("Conn_L_03", "Conn_L_03_GND1", {"1": "2", "2": "1"}),
    ("SW_Conn_SPST", "SW_Conn_SPST_VH3", {"2": "3"}),
]


def library_additions(lib_syms):
    return SYMBOLS + [renumbered(lib_syms, b, n, m) for b, n, m in VARIANTS]


# ------------------------------------------------------------------ parts data
FP = {
    "PH2": "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
    "PH3": "Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical",
    "PH4": "Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical",
    "PH5": "Connector_JST:JST_PH_B5B-PH-K_1x05_P2.00mm_Vertical",
    "PH10": "Connector_JST:JST_PH_B10B-PH-K_1x10_P2.00mm_Vertical",
    "XH2": "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
    "XH3": "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
    "XH4": "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
    "VH2": "Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical",
    "VH3": "Connector_JST:JST_VH_B3P-VH_1x03_P3.96mm_Vertical",
    "SH4": "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
    "GH4": "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
    "XT30": "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal",
    "XT60": "Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal",
    "MKDS2": "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
    "HDR2": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
    "HDR4": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
}
JST = "JST"
# ref -> (manufacturer, MPN, footprint key or None, note); note "VERIFY" = not confirmed against the part
PARTS = {
    # connectors (families: XT60/XT30 power, VH 5 V power, XH 5 V signals, PH 3.3 V signals, SH Qwiic, GH Pi)
    "J1": ("Amass", "XT60PW-M", "XT60", ""),
    "J2": ("Phoenix Contact", "1715721", "MKDS2", "fixed wiring to the RV-435 pads, not a plug"),
    "J3": (JST, "B2P-VH(LF)(SN)", "VH2", ""), "J4": (JST, "B2P-VH(LF)(SN)", "VH2", ""),
    "J5": (JST, "B3B-XH-A(LF)(SN)", "XH3", ""),
    "J6": ("Amass", "XT30PW-M", "XT30", ""),
    "J8": (JST, "B10B-PH-K-S(LF)(SN)", "PH10", ""),
    "J9": (JST, "B4B-PH-K-S(LF)(SN)", "PH4", ""), "J10": (JST, "B4B-PH-K-S(LF)(SN)", "PH4", ""),
    "J11": (JST, "B2B-PH-K-S(LF)(SN)", "PH2", ""), "J12": (JST, "B2B-PH-K-S(LF)(SN)", "PH2", ""),
    "J13": (JST, "B2B-PH-K-S(LF)(SN)", "PH2", ""),
    "J18": (JST, "SM04B-GHS-TB(LF)(SN)", "GH4", ""),
    "J19": (JST, "B5B-PH-K-S(LF)(SN)", "PH5", ""), "J20": (JST, "B5B-PH-K-S(LF)(SN)", "PH5", ""),
    "J21": (JST, "B5B-PH-K-S(LF)(SN)", "PH5", ""), "J22": (JST, "B5B-PH-K-S(LF)(SN)", "PH5", ""),
    "J23": (JST, "SM04B-SRSS-TB(LF)(SN)", "SH4", "Qwiic/STEMMA QT pinout"),
    "J24": (JST, "B3P-VH(LF)(SN)", "VH3", "middle pin unused so no 2-pin plug fits"),
    "J25": (JST, "B2B-XH-A(LF)(SN)", "XH2", ""),
    "J26": (JST, "B3B-PH-K-S(LF)(SN)", "PH3", ""),
    "J27": ("Phoenix Contact", "1715721", "MKDS2", "fixed wiring to the #2804 relay terminals, not a plug"),
    "J201": (JST, "B4B-XH-A(LF)(SN)", "XH4", "matches the pack's balance plug"),
    "J202": (JST, "B2B-PH-K-S(LF)(SN)", "PH2", ""),
    "J203": ("Sullins", "PREC004SAAN-RC", "HDR4", "programming only, not a cable connector"),
    "JP201": ("Sullins", "PREC002SAAN-RC", "HDR2", "with shunt Sullins QPC02SXGN-RC"),
    "JP202": ("Sullins", "PREC002SAAN-RC", "HDR2", "with shunt Sullins QPC02SXGN-RC"),
    "J601": ("Phoenix Contact", "1715721", "MKDS2", "dock board"),
    "J602": ("Mill-Max", "0845-0-15-20-52-14-11-0", None, "dock board"),
    "J603": ("Mill-Max", "0845-0-15-20-52-14-11-0", None, "dock board"),
    # module sockets / lands
    "J30": ("Sullins", "PPTC081LFBN-RC", None, "1x8 socket or soldered header for Adafruit 4226, plus wire posts in the 2 terminal holes: the posts carry the current"),
    "J31": ("Sullins", "PPTC081LFBN-RC", None, "1x8 socket or soldered header for Adafruit 4226, plus wire posts in the 2 terminal holes: the posts carry the current"),
    "J32": ("Sullins", "PPTC081LFBN-RC", None, "1x8 socket or soldered header for Adafruit 4226, plus wire posts in the 2 terminal holes: the posts carry the current"),
    "J33": ("Sullins", "PPTC062LFBN-RC", None, "2x6 socket for Pololu D36V50F5 (needs 1.8 mm clearance underneath)"),
    "J34": ("Sullins", "PPTC062LFBN-RC", None, "2x6 socket for Pololu D36V50F5 (needs 1.8 mm clearance underneath)"),
    "J35": ("", "", None, "solder land for Pololu #5382 (4 plated slots)"),
    "J36": ("-", "-", None, "geeekus ESP32 dev board soldered here by its pins. Pin order checked against its silkscreen 2026-12-23. Fits 22.86 or 25.4 mm row spacing"),
    # semiconductors
    "U5": ("Diodes Inc.", "AP2112K-3.3TRG1", None, ""),
    "U9": ("Texas Instruments", "SN74AHCT1G125DBVR", None, ""),
    "U10": ("Texas Instruments", "TCA9534PWR", None, ""),
    "U201": ("Texas Instruments", "BQ40Z80RSMR", None, ""),
    "U601": ("Microchip", "MCP1703AT-3302E/CB", None, ""),
    "U602": ("Texas Instruments", "DRV5032FADBZR", None, ""),
    "Q201": ("Infineon", "BSC010N04LSATMA1", None, ""), "Q202": ("Infineon", "BSC010N04LSATMA1", None, ""),
    "Q301": ("Diodes Inc.", "2N7002-7-F", None, ""), "Q601": ("Diodes Inc.", "2N7002-7-F", None, ""),
    "Q602": ("Diodes Inc.", "2N7002-7-F", None, ""), "Q603": ("Alpha & Omega", "AO3407A", None, ""),
    "D1": ("Vishay", "SMBJ15A-E3/52", None, ""), "D4": ("Vishay", "SS14-E3/61T", None, ""),
    "D201": ("Diodes Inc.", "BAT46W-7-F", None, ""), "D202": ("Diodes Inc.", "BAT46W-7-F", None, ""),
    "D203": ("Diodes Inc.", "BZT52C16-7-F", None, ""), "D204": ("Diodes Inc.", "BZT52C16-7-F", None, ""),
    "R207": ("Vishay", "WSL25121L000FEA", None, ""),
    "RT201": ("Murata", "NCP21XH103J03RA", None, "B = 3380 K; set in the gauge data flash"),
    # fuses: holder + insert
    "F1": ("Littelfuse", "2x 01000057Z + 028707.5PXCN", None, "2 clips per fuse"),
    "F2": ("Littelfuse", "2x 01000057Z + 0287005.PXCN", None, "2 clips per fuse"),
    "F3": ("Littelfuse", "2x 01000057Z + 0287005.PXCN", None, "2 clips per fuse"),
    "F4": ("Littelfuse", "2x 01000057Z + 0287003.PXCN", None, "2 clips per fuse"),
    "F601": ("Littelfuse", "2x 01000057Z + 0287003.PXCN", None, "dock board; holder VERIFY"),
    # off-board modules
    "A1": ("DFRobot", "DFR0601", None, ""), "A2": ("Pololu", "2804", None, ""),
    "A3": ("Pololu", "3692", None, ""), "A4": ("Pololu", "3692", None, ""),
    "A5": ("Pololu", "3692", None, ""), "A6": ("Pololu", "3692", None, ""),
    "A7": ("generic", "GY-521 (InvenSense MPU-6050)", None, "no single manufacturer; VERIFY board"),
    "M1": ("Pololu", "4754", None, ""), "M2": ("Pololu", "4754", None, ""),
}

# module sockets: old ref -> (new ref, new symbol, pin map old->new, value)
SOCKETS = {
    "Power.kicad_sch": {
        "U1": ("J30", "INA260_4226_Land", None, "INA260 pack 0x40"),
        "U2": ("J31", "INA260_4226_Land", None, "INA260 motor 0x41"),
        "U3": ("J33", "D36V50F5_Socket", {"1": "5", "2": "1", "3": "7", "4": "11"}, "D36V50F5 A"),
        "U4": ("J34", "D36V50F5_Socket", {"1": "5", "2": "1", "3": "7", "4": "11"}, "D36V50F5 B"),
    },
    "Docking.kicad_sch": {
        "U6": ("J32", "INA260_4226_Land", None, "INA260 charge 0x44"),
        "D3": ("J35", "Pololu_5382_Land", None, "#5382 land"),
    },
    "ESP32_IO.kicad_sch": {
        "U8": ("J36", None, None, "ESP32 dev board (soldered)"),
    },
}
CONN_VARIANTS = {  # ref -> new lib symbol (pin numbers remapped, positions unchanged)
    "J1": "Conn_R_02_GND1", "J6": "Conn_L_02_GND1",  # KiCad AMASS XT60/XT30 footprints: pad 1 = minus, pad 2 = plus
    "J9": "Conn_R_04_GND1", "J10": "Conn_R_04_GND1",
    "J11": "Conn_R_02_GND1", "J12": "Conn_R_02_GND1", "J13": "Conn_R_02_GND1",
    "J19": "Conn_R_05_GND1", "J20": "Conn_R_05_GND1", "J21": "Conn_R_05_GND1", "J22": "Conn_R_05_GND1",
    "J23": "Conn_R_04_Qwiic", "J5": "Conn_L_03_GND1", "J24": "SW_Conn_SPST_VH3",
}
MODULES_BOM = [  # BOM-only entries for the plug-in modules (root page)
    ("A10", "Adafruit 4226 INA260 (in J30)", "Adafruit", "4226"),
    ("A11", "Adafruit 4226 INA260 (in J31)", "Adafruit", "4226"),
    ("A12", "Adafruit 4226 INA260 (in J32)", "Adafruit", "4226"),
    ("A13", "Pololu D36V50F5 (in J33)", "Pololu", "4091"),
    ("A14", "Pololu D36V50F5 (in J34)", "Pololu", "4091"),
    ("A15", "Pololu #5382 ideal diode (on J35)", "Pololu", "5382"),
    ("A16", "ESP32-WROOM-32E dev board (in J36)", "geeekus", "ESP32 38-pin USB-C dev board"),
]


MODULE_FP = {  # drawn by make_footprints.py
    "J30": "RoamView:Adafruit_4226_INA260", "J31": "RoamView:Adafruit_4226_INA260", "J32": "RoamView:Adafruit_4226_INA260",
    "J33": "RoamView:Pololu_D36V50Fx_2x06", "J34": "RoamView:Pololu_D36V50Fx_2x06",
    "J35": "RoamView:Pololu_5380-5383_RVP01A", "J36": "RoamView:ESP32_DevKit38_P22.86_or_25.4",
    **{f: "RoamView:Fuse_ATO_2xClip_Littelfuse_01000057" for f in ("F1", "F2", "F3", "F4")},
}


# ------------------------------------------------------------------ edits
def set_prop(sh, s, name, value, hide=True):
    p = sh.prop(s, name)
    if p is None:
        at = find(s, "at")
        p = [Sym("property"), name, value, [Sym("at"), at[1], at[2], 0]]
        if hide:
            p.append([Sym("hide"), Sym("yes")])
        p += [[Sym("show_name"), Sym("no")], [Sym("do_not_autoplace"), Sym("no")], [Sym("effects"), sch.font()]]
        first_pin = next(i for i, x in enumerate(s) if isinstance(x, list) and x and x[0] == "pin")
        s.insert(first_pin, p)
    else:
        p[2] = value


def rename(sh, s, new_ref):
    sh.prop(s, "Reference")[2] = new_ref
    for path in findall(find(find(s, "instances"), "project"), "path"):
        find(path, "reference")[1] = new_ref


def swap_lib(sh, lib, s, newname, pin_map=None):
    """Point an instance at another library symbol and rebuild its pin list."""
    full = sh.ensure_lib(lib, newname)
    find(s, "lib_id")[1] = full
    s[:] = [x for x in s if not (isinstance(x, list) and x and x[0] == "pin")]
    inst_i = next(i for i, x in enumerate(s) if isinstance(x, list) and x and x[0] == "instances")
    for p in sch.sym_pins(lib.syms[newname]):
        s.insert(inst_i, [Sym("pin"), p["num"], [Sym("uuid"), sch.uid()]])
        inst_i += 1


def apply(proj, lib):
    for fname, socks in SOCKETS.items():
        sh = sch.Sheet(os.path.join(proj, fname))
        sh.libsyms = {x[1]: x for x in findall(find(sh.t, "lib_symbols"), "symbol")}
        for old, (new, symname, pmap, value) in socks.items():
            s = sh.symbol(old)
            old_pins = sh.pin_positions(s)
            if symname:
                swap_lib(sh, lib, s, symname, pmap)
                new_pts = {sch.key(v[0]) for v in sh.pin_positions(s).values()}
                for num, (pt, d, p) in old_pins.items():
                    if sch.key(pt) not in new_pts:  # pin moved (EN): drop what hung on the old spot
                        sh.remove_label_at(pt)
            rename(sh, s, new)
            sh.prop(s, "Value")[2] = value
        if fname == "Power.kicad_sch":
            buck_en_pullups(sh, lib)
            for ref in ("J30", "J31"):
                ina_extras(sh, ref)
        if fname == "Docking.kicad_sch":
            ina_extras(sh, "J32")
        if fname == "ESP32_IO.kicad_sch":
            tca_unused_to_gnd(sh, lib)
        sh.save()

    for fname in ("Power.kicad_sch", "ESP32_IO.kicad_sch", "BMS.kicad_sch", "Docking.kicad_sch"):
        sh = sch.Sheet(os.path.join(proj, fname))
        for s in sh.items("symbol"):
            ref = sh.ref(s)
            if ref in CONN_VARIANTS:
                swap_lib(sh, lib, s, CONN_VARIANTS[ref])
            if ref in PARTS:
                man, mpn, fpk, note = PARTS[ref]
                if fpk:
                    sh.prop(s, "Footprint")[2] = FP[fpk]
                set_prop(sh, s, "Manufacturer", man)
                set_prop(sh, s, "MPN", mpn)
                if note:
                    set_prop(sh, s, "Note", note)
            if ref in MODULE_FP:
                sh.prop(s, "Footprint")[2] = MODULE_FP[ref]
        sh.save()


def tca_unused_to_gnd(sh, lib):
    """TCA9534 has no internal I/O pull-ups (datasheet 8.1): tie unused P4-P7 to GND.
    Firmware must keep P4-P7 configured as inputs."""
    s = sh.symbol("U10")
    pos = sh.pin_positions(s)
    pts = [pos[n][0] for n in ("9", "10", "11", "12")]
    d = pos["9"][1]
    for pt in pts:
        sh.remove_label_at(pt)
        sh.add_wire(pt, (pt[0] + d[0] * 2.54, pt[1]))
    xb = pts[0][0] + d[0] * 2.54
    ys = [p[1] for p in pts]
    sh.add_wire((xb, min(ys)), (xb, max(ys) + 2.54))
    for y in ys[1:-1]:
        sh.add_junction((xb, y))
    sh.add_junction((xb, max(ys)))
    sh.add_power(lib, "GND", xb, max(ys) + 2.54, 0)
    set_prop(sh, s, "Note", "P4-P7 tied to GND: keep them as inputs in firmware (no internal pull-ups)")


def ina_extras(sh, ref):
    """INA260 ALERT and VBUS: documented no-connects (ALERT unused; VBUS tied to VIN+ on the board)."""
    s = sh.symbol(ref)
    pos = sh.pin_positions(s)
    for n in ("7", "8"):
        sh.add_noconnect(pos[n][0])
    at = find(s, "at")
    x, y = float(at[1]), float(at[2])
    for name, dx, just in (("Reference", -10.16, "right"), ("Value", -8.89, "left")):
        p = sh.prop(s, name)
        pa = find(p, "at")
        pa[1], pa[2] = sch.r2(x + dx), sch.r2(y - 13.97)
        eff = find(p, "effects")
        j = find(eff, "justify")
        if j:
            eff.remove(j)
        eff.append([Sym("justify"), Sym(just)])


def buck_en_pullups(sh, lib):
    """EN of each D36V50F5 pulled up to its VIN through 100 k (review #7)."""
    vin_x = None
    for ref, rref in (("J33", "R50"), ("J34", "R51")):
        s = sh.symbol(ref)
        pos = sh.pin_positions(s)
        en = pos["1"][0]
        vin = pos["5"][0]
        # vertical wire that feeds both VIN pins
        if vin_x is None:
            best = None
            for w in sh.items("wire"):
                a, b = sh.wire_pts(w)
                if abs(a[0] - b[0]) < 0.01 and a[0] < vin[0] and min(a[1], b[1]) <= vin[1] + 0.01:
                    if best is None or a[0] > best[0]:
                        best = (a[0], min(a[1], b[1]), max(a[1], b[1]))
            vin_x, vy0, vy1 = best
        r = sh.add_symbol(lib, "R", rref, "100k", en[0], en[1] + 3.81,
                          footprint="Resistor_SMD:R_0805_2012Metric",
                          description="Holds the D36V50F5 EN pin high (on) so it never floats")
        p2 = sh.pin_positions(r)["2"][0]
        sh.add_wire(p2, (vin_x, p2[1]))
        if vy0 - 0.01 <= p2[1] <= vy1 + 0.01:
            sh.add_junction((vin_x, p2[1]))
        else:
            sh.add_wire((vin_x, p2[1]), (vin_x, vy1))
            sh.add_junction((vin_x, vy1))
        for pin in ("2", "3"):  # PG (open-drain output) and VRP: unused
            sh.add_noconnect(pos[pin][0])
        # value text off the bottom pins
        at = find(s, "at")
        x, y = float(at[1]), float(at[2])
        pv = sh.prop(s, "Value")
        pa = find(pv, "at")
        pa[1], pa[2] = sch.r2(x + 1.27), sch.r2(y - 5.08)
        eff = find(pv, "effects")
        if find(eff, "justify") is None:
            eff.append([Sym("justify"), Sym("left")])
        pr = sh.prop(s, "Reference")
        pa = find(pr, "at")
        pa[1], pa[2] = sch.r2(x - 1.27), sch.r2(y - 5.08)
        eff = find(pr, "effects")
        if find(eff, "justify") is None:
            eff.append([Sym("justify"), Sym("right")])


def root_additions(sh, lib, root_uuid):
    """Mounting holes and BOM-only module entries on the root page (US Letter coordinates)."""
    sh.add_block("MECHANICAL: M3 MOUNTING HOLES", 15.24, 150, 98, 202)
    xs = [27.94, 43.18, 58.42, 73.66]
    for i, x in enumerate(xs, 1):
        s = sh.add_symbol(lib, "MountingHole_Pad", "H%d" % i, "M3", x, 165.1,
                          footprint="MountingHole:MountingHole_3.2mm_M3_Pad_Via",
                          description="M3 mounting hole, plated", fields={"Manufacturer": "-", "MPN": "-"})
        sh.connect(lib, s, {"1": "MH_GND"})
    r = sh.add_symbol(lib, "R", "R60", "0R DNP", 30.48, 187.96, footprint="Resistor_SMD:R_1206_3216Metric",
                      description="Fit to tie the mounting holes (chassis) to GND; leave open to isolate")
    sexpr.find(r, "dnp")[1] = Sym("yes")
    sh.connect(lib, r, {"1": "MH_GND", "2": "GND"})
    sh.add_text("Holes isolated by default; fit R60 to ground the chassis.", 40.64, 189.23, 1.0, False)
    sh.add_block("PLUG-IN MODULES (BOM ONLY)", 101.6, 150, 154, 202)
    for i, (ref, val, man, mpn) in enumerate(MODULES_BOM):
        s = sh.add_symbol(lib, "Module_BOM", ref, val, 133.35, 158.75 + i * 5.08, on_board=False,
                          ref_off=(-19.05, 0.0), val_off=(0, 0), fields={"Manufacturer": man, "MPN": mpn})
        for pname in ("Reference", "Value"):
            eff = find(sh.prop(s, pname), "effects")
            sz = find(find(eff, "font"), "size")
            sz[1] = sz[2] = 1.0
        eff = find(sh.prop(s, "Reference"), "effects")
        eff.append([Sym("justify"), Sym("right")])
