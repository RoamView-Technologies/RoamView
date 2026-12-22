"""Every build script as a step: what it runs, what it writes, and what it needs first."""
import glob
import importlib
import os

from rvbuild import video
from rvbuild.steps import Step

PART_MODULES = ["build_500_cots", "build_400_weldments", "build_430_sheetmetal", "build_300_printed", "build_600_dock"]
DEFAULT_DIR = {"build_500_cots": "COTS/**", "build_400_weldments": "SheetMetal_Weldments/**",
               "build_430_sheetmetal": "SheetMetal_Weldments/**", "build_300_printed": "3DPrinted",
               "build_600_dock": "Dock"}
FEA_CASES = {"bracket": ("RV-434", "motor_bracket"), "housing": ("RV-308", "caster_housing"),
             "guide": ("RV-433", "drawer_guide")}


def _rel(p, root):
    return os.path.relpath(p, root).replace("\\", "/")


def _part_file(root, module, key):
    """ROOT-relative path of the part's file if it exists, else a glob in the module's usual folder."""
    found = [p for d in ("3DPrinted", "SheetMetal_Weldments", "COTS", "Dock")
             for p in glob.glob(os.path.join(root, d, "**", f"RV-{key}_*.SLDPRT"), recursive=True)]
    if found:
        return _rel(sorted(found)[0], root)
    return f"{DEFAULT_DIR[module]}/RV-{key}_*.SLDPRT"


def _glob_or_name(rel):
    """Output pattern: keep the folder, wildcard the name after the part number (names can change)."""
    d, name = os.path.split(rel)
    pn = name.split("_")[0]
    ext = os.path.splitext(name)[1]
    return f"{d}/{pn}_*{ext}" if d else f"{pn}_*{ext}"


def build_steps(root):
    import export_all
    S = {}

    def add(sid, kind, action, outputs=(), deps=(), tags=(), touches=()):
        S[sid] = Step(sid, kind, action, list(outputs), list(deps), set(tags), list(touches))

    add("layout", "sw", ("script", "build_000_master_layout.py", ()), ["Layout/RV-000_*.SLDPRT"], tags={"robot"})

    part_files = {}
    for mod in PART_MODULES:
        for key in importlib.import_module(mod).PARTS:
            rel = _part_file(root, mod, key)
            part_files[key] = rel
            tags = {"dock"} if key.startswith("6") else {"robot"}
            add(f"part:RV-{key}", "sw", ("table", mod, "PARTS", key), [_glob_or_name(rel)], ["layout"], tags)
    parts = [f"part:RV-{k}" for k in part_files]

    add("masses", "sw", ("script", "set_masses.py", ()), ["Simulation/MassProps/mass_table.csv"], parts, {"robot"},
        touches=["3DPrinted/RV-*.SLDPRT", "SheetMetal_Weldments/*/RV-*.SLDPRT", "COTS/*/RV-*.SLDPRT", "Dock/RV-*.SLDPRT"])

    asm_keys = list(importlib.import_module("build_100_assemblies").BUILD)
    prev = None
    for key in asm_keys:
        deps = ["masses"] + parts + ([prev] if prev else [])
        tags = {"dock"} if key in ("600", "620", "190") else {"robot"}
        add(f"asm:RV-{key}", "sw", ("table", "build_100_assemblies", "BUILD", key),
            [f"Assemblies/RV-{key}_*.SLDASM"], deps, tags)
        prev = f"asm:RV-{key}"

    for key, rel in part_files.items():
        kinds = export_all.export_kinds(rel)
        pn = f"RV-{key}"
        outs = [f"Exports/STEP/{pn}_*.step"]
        outs += [f"Exports/STL/{pn}_*.stl"] if "STL" in kinds else []
        outs += [f"Exports/DXF/{pn}_*_flat.dxf"] if "DXF" in kinds else []
        tags = {"docs", "dock"} if key.startswith("6") else {"docs"}
        add(f"export:{pn}", "sw", ("table", "export_all", "EXPORT", rel), outs, [f"part:{pn}", "masses"], tags)
    for asm in export_all.ASSEMBLIES:
        pn = asm.split("_")[0]
        tags = {"docs", "dock"} if pn in ("RV-600", "RV-190") else {"docs"}
        add(f"export:{pn}", "sw", ("table", "export_all", "EXPORT", f"Assemblies/{asm}.SLDASM"),
            [f"Exports/STEP/{pn}_*.step"], [f"asm:{pn}"], tags)

    for key, rel in part_files.items():
        if rel.startswith(("3DPrinted", "SheetMetal_Weldments", "Dock")) and key != "606":
            pn = f"RV-{key}"
            add(f"drawing:{pn}", "sw", ("script", "drawings.py", (pn,)),
                [f"Drawings/{pn}_*.SLDDRW", f"Drawings/PDF/{pn}_*.pdf"], [f"part:{pn}", "masses"],
                {"docs", "dock"} if key.startswith("6") else {"docs"})
    add("drawing:RV-100", "sw", ("script", "drawings.py", ("RV-100",)),
        ["Drawings/RV-100_*.SLDDRW", "Drawings/PDF/RV-100_*.pdf"], ["asm:RV-100"], {"docs"})
    asms = [f"asm:RV-{k}" for k in asm_keys]
    add("bom", "sw", ("script", "bom.py", ()), ["Drawings/RV-100_BOM.csv", "Drawings/RV-100_BOM.xlsx"], asms, {"docs"})

    add("check:interference", "sw", ("script", "validate.py", ("interference",)),
        ["Simulation/Interference/rest_interference.txt"], ["asm:RV-100"], {"checks"})
    add("check:sweeps", "sw", ("script", "validate.py", ("sweeps",)),
        ["Simulation/Interference/collision_sweeps.txt"], ["asm:RV-100"], {"checks"})
    add("check:massprops", "sw", ("script", "validate.py", ("massprops",)),
        ["Simulation/MassProps/mass_com_tipover.txt", "Simulation/MassProps/mass_inertia.csv"], ["asm:RV-100"],
        {"checks"})
    add("check:dock", "sw", ("script", "validate.py", ("dock",)),
        ["Simulation/Docking/dock_interference.txt"], ["asm:RV-190"], {"checks", "dock"})
    add("check:bodies", "sw", ("script", "verify_bodies.py",
                               ("3DPrinted/RV-*.SLDPRT", "SheetMetal_Weldments/*/RV-*.SLDPRT", "Dock/RV-*.SLDPRT")),
        [], parts, {"checks"})
    add("check:cots", "sw", ("script", "verify_cots.py", ()), [],
        [p for p in parts if part_files[p[8:]].startswith("COTS")], {"checks"})
    add("check:dock_tolerance", "py", ("script", "dock_tolerance.py", ()),
        ["Simulation/Docking/dock_tolerance.txt", "Simulation/Docking/dock_tolerance.png"],
        [p for p in parts if p.startswith("part:RV-6")], {"checks", "dock"})

    add("calc:hand", "py", ("script", "hand_calcs.py", ()),
        ["Simulation/FEA/hand_calcs_structural.txt", "Simulation/Motion/hand_calcs_drivetrain.txt"],
        ["check:massprops"], {"checks", "fea"})
    for case, (pn, name) in FEA_CASES.items():
        add(f"fea:{case}", "py", ("script", "fea.py", (case,)),
            [f"Simulation/FEA/fea_{name}.txt", f"Simulation/FEA/fea_{name}.png"], [f"export:{pn}", "calc:hand"],
            {"fea"})

    add("fov:export", "sw", ("script", "export_fov_stl.py", ()), ["Simulation/FOV/parts/RV-100.STL"],
        ["asm:RV-100"], {"media", "checks"})
    add("fov:check", "py", ("script", "fov_check.py", ()), ["Simulation/FOV/fov_report.txt"], ["fov:export"],
        {"checks"})
    add("urdf", "py", ("script", "export_urdf.py", ()), ["../ros/src/roamview_sim/urdf/roamview_rv100.urdf"],
        ["fov:export", "bom"], {"media"})
    add("media:presentation", "py", ("script", "presentation_views.py", ()),
        ["Simulation/Presentation/RV-100_turntable.mp4"], ["fov:export"], {"media"})
    add("media:assembly_guide", "py", ("script", "assembly_guide.py", ()),
        ["Drawings/Assembly_Guide/RV-100_Assembly_Guide.md"], ["fov:export"], {"media"})
    dock_parts = [p for p in parts if p.startswith("part:RV-6")]
    chunked = {"bay": ("bay_video.py", "Simulation/Bay/RV-100_bay_tour.mp4", ["fov:export"], {"media"}),
               "drive": ("drive_video.py", "Simulation/Drive/RV-100_drive.mp4", ["fov:export", "check:massprops"],
                         {"media"}),
               "assembly_video": ("assembly_video.py", "Drawings/Assembly_Guide/RV-100_assembly.mp4", ["fov:export"],
                                  {"media"}),
               "dock_video": ("dock_video.py", "Simulation/Docking/RV-600_Docking_Presentation.mp4",
                              ["check:dock_tolerance"] + dock_parts, {"media", "dock"})}
    for name, (script, out, deps, tags) in chunked.items():
        parts_out = []
        for i in range(video.CHUNKS):
            part_rel = _rel(video.chunk_path(os.path.join(root, out), i), root)
            parts_out.append(part_rel)
            add(f"media:{name}#{i}", "py",
                ("script", script, ("--chunk", f"{i}/{video.CHUNKS}", "--out", os.path.join(root, part_rel))),
                [part_rel], deps, tags)
        add(f"media:{name}", "py", ("script", os.path.join("rvbuild", "video.py"),
                                    ("concat", os.path.join(root, out), *[os.path.join(root, p) for p in parts_out])),
            [out], [f"media:{name}#{i}" for i in range(video.CHUNKS)], tags)
    return S


def producers(steps, root):
    """ROOT-relative file -> id of the step whose outputs match it."""
    out = {}
    for sid, st in steps.items():
        for pat in st.outputs:
            for p in glob.glob(os.path.join(root, pat), recursive=True):
                out.setdefault(_rel(p, root), sid)
    return out


def apply_traced(steps, state, root):
    """Once an assembly has been built, its traced document references replace the declared catch-all deps
    (every part + the previous assembly), so a dock change no longer drags in the whole robot."""
    prod = None
    for sid, st in steps.items():
        e = state.entry(sid)
        if not sid.startswith("asm:") or not e or not e.get("inputs"):
            continue
        prod = prod if prod is not None else producers(steps, root)
        traced = {prod[p] for p in e["inputs"] if p in prod and prod[p] != sid}
        st.deps = sorted({"masses"} | traced)
