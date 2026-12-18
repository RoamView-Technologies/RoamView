"""Bill of materials from the RV-100 assembly tree + the hardware that is not modelled.

Writes Drawings/RV-100_BOM.csv (one row per unique part, quantity counted over the whole tree) with the
Source split: PURCHASED (COTS), MANUFACTURED (PRINT / SHEET / WELD), RESERVED (ENVELOPE: to buy or design),
and HARDWARE (estimated, not modelled). `python bom.py 600` does the same for the charging dock (RV-600_BOM.csv).
"""
import collections
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from bom_purpose import PURPOSE  # noqa: E402
from rv_sw import K, ROOT, app, cast  # noqa: E402

TOPS = {"100": "RV-100_RoamView", "600": "RV-600_ChargingDock"}
GROUP = {"COTS": "PURCHASED", "PRINT": "MANUFACTURED - 3D print", "SHEET": "MANUFACTURED - sheet metal",
         "WELD": "MANUFACTURED - weldment", "ENVELOPE": "RESERVED (buy / design)"}

# hardware not modelled (estimate from the design; confirm at assembly)
HARDWARE = [
    ("HW-01", "Heat-set insert M2.5 (Pi 5 x4, LiDAR x3)", 7),
    ("HW-02", "Heat-set insert M3 (OAK wedge x2, driver x4, charge pad bracket x4, power enclosure standoffs x4)", 14),
    ("HW-03", "Heat-set insert M4 (ESP32 board x4, rear caster riser x4)", 8),
    ("HW-04", "2020 inside corner bracket + M4 T-nut set (frame joints)", 24),
    ("HW-05", "M4 x 8 SHCS + M4 slot-6 T-nut (pan, deck, skins, guides, brackets, caster blocks)", 90),
    ("HW-06", "M5 x 12 SHCS (head to post bores)", 2),
    ("HW-07", "M3 x 6 SHCS (gearbox face to motor bracket, 6 per motor)", 12),
    ("HW-08", "M4 x 8 SHCS (wheel to Sonic Hub, 4 per wheel)", 8),
    ("HW-09", "M4 x 10 SHCS (caster plates)", 8),
    ("HW-10", "M4 shoulder bolt 4 x 20 (front caster guide pins)", 2),
    ("HW-12", "M2.5 x 6 self-tapping screw (cliff sensor boards, 2 per cradle)", 8),
    ("HW-19", "M4 x 12 SHCS + M4 slot-6 T-nut (cliff cradles through the end skins into the MidCross)", 8),
    ("HW-13", "M2 x 10 screw + washer + nut (bumper switches to their slotted brackets, 2 each)", 4),
    ("HW-20", "M4 x 8 SHCS + M4 slot-6 T-nut (bumper switch brackets through the front skin)", 2),
    ("HW-21", "Bumper float: 2 x shoulder bolt d5, 4 mm travel, + 2 light return springs (guide pins at +-150)", 2),
    ("HW-14", "Neodymium bar magnet 30 x 10 x 5 N52, glued in RV-306 behind the pad gap (dock detect)", 1),
    ("HW-24", "M3 x 6 low-head button screw ISO 7380, stainless (charge pad side flanges, 2 per pad)", 4),
    ("HW-25", "M4 x 12 SHCS + M4 slot-6 T-nut (charge pad bracket through the front skin into the MidCross)", 2),
    ("HW-27", "M4 x 10 button head + M4 nyloc nut (power enclosure base through the floor pan)", 4),
    ("HW-28", "M3 x 6 SHCS (power board onto the enclosure standoffs)", 4),
    ("HW-26", "Silicone wire 18 AWG red + black, ~0.4 m each, soldered to the pad backs", 1),
    ("HW-15", "XT60 mount hardware: 2x M3 shoulder screw + 2x M3 heat-set insert (RV-319 float), "
              "2x M4 x 8 + T-nut (RV-318), 2x M3 x 8 + nut (RV-320 through the tray floor)", 1),
    ("HW-16", "Cable grommet d25 / d16 (deck ports)", 3),
    ("HW-23", "Battery hold-down: hook-and-loop strap + foam blocks (76 mm pack in the 280 mm tray)", 1),
]

# charging dock hardware not modelled
DOCK_HARDWARE = [
    ("DH-01", "Mascot 3546135000 Li-ion charger, 3 cells, 12.6 V 2.2 A CC/CV, 90-264 VAC, with mains lead", 1),
    ("DH-02", "Heat-set insert M4 (housing floor)", 4),
    ("DH-03", "Heat-set insert M3 (housing back cover)", 4),
    ("DH-04", "M4 x 10 countersunk screw (base plate to housing, from below, flush with the floor face)", 4),
    ("DH-05", "M4 x 10 SHCS + washer + nyloc nut (tag upright foot to base plate)", 4),
    ("DH-06", "M3 x 8 SHCS (back cover to housing)", 4),
    ("DH-07", "Floor anchors: 4 x countersunk screw + plug to suit the floor, or 4 x VHB pads 25 x 25", 1),
    ("DH-08", "Cable grommet d10 (charger lead) and 2 x d6 (pole wires back into the bay)", 3),
    ("DH-09", "Silicone wire 18 AWG red + black, ~0.3 m each (pole PCBs to the bay)", 1),
    ("DH-10", "Magnet sensor for the robot magnet (reed or Hall): chosen in the electronics design", 1),
    ("DH-11", "5 mm LED + panel clip (power, charging): chosen in the electronics design", 2),
    ("DH-12", "Dock controller PCB / perfboard in the bay (power switch, sensing): electronics design", 1),
]


def props(doc):
    cpm = doc.Extension.CustomPropertyManager("")
    out = {}
    for k in ("PartNo", "Description", "Source", "Vendor", "VendorPN", "Material", "DimSource", "Mass_g"):
        try:
            r = cpm.Get6(k, False)
            out[k] = r[1] if isinstance(r, tuple) else ""
        except Exception:
            out[k] = ""
    m = cast(doc.Extension.CreateMassProperty(), "IMassProperty")
    out["mass_g"] = round(m.Mass * 1000, 1)
    return out


def main(which="100"):
    name = TOPS[which]
    hardware = HARDWARE if which == "100" else DOCK_HARDWARE
    sw = app()
    res = sw.OpenDoc6(os.path.join(ROOT, "Assemblies", f"{name}.SLDASM"), K.swDocASSEMBLY, K.swOpenDocOptions_Silent,
                      "", 0, 0)
    doc = cast(res[0] if isinstance(res, tuple) else res, "IModelDoc2")
    count, info = collections.Counter(), {}
    # a fresh SolidWorks may open the tree lightweight, and a lightweight component has no model doc to read
    cast(doc, "IAssemblyDoc").ResolveAllLightWeightComponents(False)
    for c in cast(doc, "IAssemblyDoc").GetComponents(False) or []:
        c = cast(c, "IComponent2")
        md = c.GetModelDoc2()
        if md is None or c.IsSuppressed():
            continue
        md = cast(md, "IModelDoc2")
        if md.GetType() != K.swDocPART:
            continue
        path = c.GetPathName()
        count[path] += 1
        if path not in info:
            info[path] = props(md)
    sw.CloseDoc(doc.GetTitle())
    rows = []
    for path, q in count.items():
        p = info[path]
        if p["Source"] in ("LAYOUT", "REFERENCE"):
            continue
        rows.append([GROUP.get(p["Source"], p["Source"]), p["PartNo"], os.path.splitext(os.path.basename(path))[0].split("_", 1)[1], p["Description"],
                     PURPOSE.get(p["PartNo"], ""), q, p["Vendor"], p["VendorPN"], p["Material"], p["mass_g"], round(p["mass_g"] * q, 1),
                     p["DimSource"]])
    rows.sort(key=lambda r: (r[0], r[1]))
    rows += [["HARDWARE (estimate, not modelled)", pn, "", desc, PURPOSE.get(pn, ""), q, "", "", "", "", "", "estimate"]
             for pn, desc, q in hardware]
    out = os.path.join(ROOT, "Drawings", f"{name.split('_')[0]}_BOM.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Group", "PartNo", "Name", "Description", "Purpose", "Qty", "Vendor", "VendorPN", "Material",
                    "Unit_mass_g", "Total_mass_g", "Notes / dimension source"])
        w.writerows(rows)
    by = collections.defaultdict(lambda: [0, 0, 0.0])
    for r in rows:
        by[r[0]][0] += 1
        by[r[0]][1] += r[5]
        by[r[0]][2] += r[10] or 0
    for g, (n, q, m) in sorted(by.items()):
        print(f"{g:38s} {n:3d} line items, {q:4d} pcs, {m / 1000:5.2f} kg")
    print(f"total modelled mass {sum(r[10] or 0 for r in rows) / 1000:.2f} kg -> {out}")
    missing = [r[1] for r in rows if not r[4]]
    if missing:
        print("WARNING: no Purpose text in bom_purpose.py for", ", ".join(missing))
    try:
        from bom_xlsx import write_xlsx
        print("->", write_xlsx(out))
    except ImportError:
        print("openpyxl not installed here: run `python bom_xlsx.py` from a Python that has it for the .xlsx")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "100")
