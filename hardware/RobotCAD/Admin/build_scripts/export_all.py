"""Manufacturing exports into Exports.

STEP (AP214): every part + RV-100 + RV-600 + RV-190         -> Exports/STEP
STL (binary, mm, fine): every 3D-printed part          -> Exports/STL
DXF flat patterns (geometry + bend lines): sheet metal -> Exports/DXF
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from rv_sw import K, ROOT, app, cast  # noqa: E402

EXP = os.path.join(ROOT, "Exports")


def open_doc(sw, path):
    typ = K.swDocASSEMBLY if path.upper().endswith("ASM") else K.swDocPART
    res = sw.OpenDoc6(path, typ, K.swOpenDocOptions_Silent, "", 0, 0)
    doc = cast(res[0] if isinstance(res, tuple) else res, "IModelDoc2")
    sw.ActivateDoc3(doc.GetTitle(), False, 0, None)
    return doc


def save_copy(doc, out):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        os.remove(out)
    doc.SaveAs3(out, 0, K.swSaveAsOptions_Silent | K.swSaveAsOptions_Copy)
    return os.path.exists(out) and os.path.getsize(out) > 0


ASSEMBLIES = ("RV-100_RoamView", "RV-600_ChargingDock", "RV-190_DockingCheck")


def export_kinds(rel):
    """Which exports a document gets, from its path relative to RobotCAD: STEP always, STL for printed parts,
    DXF flat patterns for sheet metal."""
    rel = rel.replace("/", "\\")
    pn = os.path.basename(rel).split("_")[0]
    kinds = {"STEP"}
    if rel.upper().endswith(".SLDPRT"):
        if rel.startswith("3DPrinted") or pn in ("RV-602", "RV-603", "RV-605"):
            kinds.add("STL")
        if rel.startswith("SheetMetal_Weldments\\SheetMetal") or pn in ("RV-601", "RV-604"):
            kinds.add("DXF")
    return kinds


def _set_prefs(sw):
    sw.SetUserPreferenceIntegerValue(K.swExportStlUnits, 0)                 # mm
    sw.SetUserPreferenceIntegerValue(K.swSTLQuality, K.swSTLQuality_Fine)
    sw.SetUserPreferenceToggle(K.swSTLBinaryFormat, True)


def export_doc(sw, path):
    """Export one part or assembly; returns [(base, kind, ok), ...]."""
    _set_prefs(sw)
    base = os.path.splitext(os.path.basename(path))[0]
    kinds = export_kinds(os.path.relpath(path, ROOT))
    doc = open_doc(sw, path)
    rows = [(base, "STEP", save_copy(doc, os.path.join(EXP, "STEP", base + ".step")))]
    if "STL" in kinds:
        rows.append((base, "STL", save_copy(doc, os.path.join(EXP, "STL", base + ".stl"))))
    if "DXF" in kinds:
        out = os.path.join(EXP, "DXF", base + "_flat.dxf")
        if os.path.exists(out):
            os.remove(out)
        pd = cast(doc, "IPartDoc")
        r = pd.ExportToDWG2(out, path, K.swExportToDWG_ExportSheetMetal, True, None, False, False, 1 | 4, None)
        rows.append((base, "DXF", bool(r) and os.path.exists(out)))
    sw.CloseDoc(doc.GetTitle())
    return rows


class _Exporter:
    """EXPORT["3DPrinted/RV-306_ChargePadHolder.SLDPRT"](sw): the per-document entry point rebuild.py calls."""

    def __getitem__(self, rel):
        def run(sw):
            rows = export_doc(sw, os.path.join(ROOT, rel))
            for base, kind, ok in rows:
                print(f"{'OK  ' if ok else 'FAIL'} {kind:4s} {base}")
            if not all(ok for _, _, ok in rows):
                raise RuntimeError(f"export failed for {rel}")
            return rows
        return run


EXPORT = _Exporter()


def main():
    sw = app()
    rows = []
    parts = sorted(p for d in ("3DPrinted", "SheetMetal_Weldments", "COTS", "Dock")
                   for p in glob.glob(os.path.join(ROOT, d, "**", "RV-*.SLDPRT"), recursive=True))
    for path in parts:
        rows += export_doc(sw, path)
    for asm in ASSEMBLIES:
        rows += export_doc(sw, os.path.join(ROOT, "Assemblies", asm + ".SLDASM"))
    for base, kind, ok in rows:
        print(f"{'OK  ' if ok else 'FAIL'} {kind:4s} {base}")
    print(f"\n{sum(1 for r in rows if r[2])}/{len(rows)} exports written to {EXP}")


if __name__ == "__main__":
    main()
