# RoamView robot CAD

The mechanical design of the RoamView robot, modelled in SOLIDWORKS 2026 (MMGS units). This folder holds every part, assembly, drawing and export, plus the scripts that generate them.

The CAD files are stored with Git LFS. Run `git lfs install` once on your machine before you clone or pull. Without it you get small pointer files instead of parts.

## Folder structure

```
RobotCAD/
├── Admin/
│   ├── RV_globals.txt          every design dimension, in one file
│   └── build_scripts/          Python scripts that build, check and export the model
├── Layout/
│   └── RV-000_MasterLayout.SLDPRT
├── Assemblies/                 RV-100 robot and its modules, RV-600 charging dock
├── Dock/                       RV-601 to RV-606, the charging dock's own parts
├── 3DPrinted/                  RV-301 to RV-322, printed parts
├── SheetMetal_Weldments/
│   ├── Weldments/              RV-410 chassis frame, RV-420 sensor tower
│   └── SheetMetal/             RV-430 to RV-435
├── COTS/                       bought parts (RV-5xx)
│   ├── Motors/  Wheels_Casters/  Sensors/  Compute/  Electronics/  Hardware/
│   └── vendor/                 vendor STEP files and datasheets
├── Drawings/                   .SLDDRW files, PDF/ copies, BOM
├── Exports/                    STEP/, STL/, DXF/
└── Simulation/                 checks and results (gitignored, local only)
```

## Part numbering

Every part and assembly is named `RV-<number>_<Name>`. The hundreds digit says what kind of item it is.

| Range | What it is |
|---|---|
| RV-000 | master layout |
| RV-100 to RV-190 | assemblies. RV-100 is the whole robot |
| RV-600s | the charging dock: RV-600 assembly, RV-601 to RV-606 dock parts, RV-611 to RV-613 bought dock parts, RV-620 pole contact module |
| RV-300s | 3D printed parts (PETG, bumper in TPU) |
| RV-400s | 2020 frame, sensor tower and sheet metal |
| RV-500s | purchased parts, plus the power PCB keep-in (RV-532), which the electrical team designs to `Drawings/RV-532_PowerBoard_Interface.md` |
| HW-01 to HW-26, DH-01 to DH-12 | fasteners and small hardware for the robot (HW) and the dock (DH). Listed in the BOMs, not modelled |

Each part carries four custom properties: `PartNo`, `Description`, `Source` and `Revision`. `Source` is one of LAYOUT, REFERENCE, COTS, PRINT, SHEET, WELD or ENVELOPE, and the BOM groups parts by it.

## Files relationship

**Globals.** `Admin/RV_globals.txt` holds every dimension (wheel size, caster position, deck height, sensor angles and so on). Parts link to it through SOLIDWORKS equations (Tools > Equations). Change a value there, rebuild, and every linked part follows. A global can only refer to globals above it in the file.

**Master layout.** `Layout/RV-000_MasterLayout.SLDPRT` is a skeleton part with no solid geometry. It holds the planes, axes, coordinate systems and layout sketches the rest of the model is built on. Dimensions in it come from the globals.

**Interface frames.** Each module has an `IF_*` coordinate system in the layout. Each module's own parts have an `IF_Mount` frame at their mounting point. RV-100 mates the two frames together. Modules never mate to each other's geometry, so a component can be swapped for another that uses the same frame names.

**Coordinates.** The model uses ROS axes (REP-103): x forward, y left, z up, origin on the floor under the drive axle. SOLIDWORKS stores these as +Z forward, +X left, +Y up. Named ROS frames (`base_footprint`, `base_link`, `laser`, `oak_link` and others) live in the layout.

**Paths.** Parts store an absolute link to the globals file. If you move the folder, re-link with `update_from_globals.py`. Assemblies and drawings use relative paths, so they survive a move as long as the folder moves as a whole.

## Folders descriptions

### Layout
- RV-000 master layout. Planes (`PL_Floor`, `PL_Axle`, `PL_Deck`, `PL_Scan` and others), axes, ROS frames and the side, top and front layout sketches (`SK_Side_Chassis`, `SK_Top_Footprint` and others).

The charging dock replaced the RV-001 reference dock in December 2026. Its design is written up in `hardware/Docking/RoamView_Docking_System.md`.

### Assemblies
RV-100 is the top-level robot. It fixes RV-000 (hidden, excluded from the BOM) and mates each module to its frame.

| Assembly | Contents |
|---|---|
| RV-110 | drive module, used on both sides |
| RV-120 | sprung front caster: housing, carriage, caster, two springs. The springs are soft enough to cross a 15 mm threshold both ways (MATLAB, December 2026). Keep Nav2 braking at or under 0.5 m/s² so the rear caster stays loaded; at the 1 m/s² of an emergency stop it just unloads |
| RV-125 | rigid rear caster |
| RV-130 | battery drawer, with the battery's XT60 in its tray cap |
| RV-140 | sensor tower |
| RV-150 | compute bay |
| RV-155 | power bay: printed enclosure, power PCB keep-in, snap lid |
| RV-160 | motor driver bay |
| RV-170 | LiDAR module |
| RV-180 | cliff sensor, used four times |
| RV-182 | bumper switch, used twice |
| RV-185 | front charge pads: bracket through the bumper window, + pad over - pad |
| RV-187 | battery connector: bracket on the front MidCross and the floating carrier for the robot's XT60 |
| RV-190 | the robot docked on RV-600, for the docking check |
| RV-600 | charging dock, shown docked. Its origin is the robot's `base_footprint` when docked |
| RV-620 | dock pole contact: sprung carrier, PCB and two spring pins, used twice |

`RV-100_RoamView.urdf.json` sits beside the top assembly. It is the data export for the ROS URDF.

### 3DPrinted
| Part | What it is |
|---|---|
| RV-301 to RV-303 | head shell, head bezel, OAK camera wedge |
| RV-304 | LiDAR pedestal |
| RV-305 | bumper (TPU 95A; print with 2 mm walls, 2 mm top and bottom and 15 % gyroid infill, about 165 g) |
| RV-306 | charge pad bracket, through the bumper |
| RV-307 | cliff sensor mount, used four times |
| RV-308, RV-309, RV-310 | front caster housing, front caster carriage, rear caster riser |
| RV-311, RV-312 | compute tray, motor driver mount |
| RV-313 to RV-315 | side, front and rear skins |
| RV-316 | drawer face, with the snap hook that catches a rib on the rear skin; pull the handle firmly to release it |
| RV-317 | bumper switch bracket, used twice |
| RV-318 | XT60 bracket, bolted to the top of the front MidCross |
| RV-319 | XT60 carrier, floats 1.5 mm sideways and 1 mm up and down in the bracket |
| RV-320 | XT60 tray cap at the front of the drawer tray, with a funnel that guides the battery connector onto the robot's |
| RV-321 | power board enclosure base: 4 M3 standoffs, 4 M4 screws to the pan, harness notches front and rear, side vents |
| RV-322 | power board enclosure lid: vent slots, four snap hooks, comes off by hand |

### Dock
RV-601 base plate (3 mm 5052), RV-602 housing (PETG), RV-603 pole carrier (PETG, used twice), RV-604 tag upright (2 mm 5052), RV-605 back cover (PETG), RV-606 AprilTag print. Built by `build_600_dock.py`; `dock_tolerance.py` checks the docking stack-up.

### SheetMetal_Weldments
- `Weldments/`: RV-410 chassis frame (2020 aluminium extrusion, members kept as separate bodies) and RV-420 sensor tower.
- `SheetMetal/`, 5052-H32: RV-430 deck plate, RV-431 floor pan, RV-432 battery drawer tray, RV-433 drawer guide, RV-434 motor bracket, RV-435 charge pad (1 mm brass U, used twice).

### COTS
Simplified models of bought parts, with real mounting interfaces. The `DimSource` property on each part records where its dimensions came from (datasheet, vendor STEP or approximate).

| Folder | Parts |
|---|---|
| `Motors/` | RV-501 Pololu 37D gearmotor |
| `Wheels_Casters/` | RV-502 goBILDA hub, RV-503 goBILDA wheel, RV-504 goBILDA caster |
| `Sensors/` | RV-511 OAK-D Pro W, RV-512 LiDAR STL-19P, RV-513 ToF sensor, RV-514 OAK Y-adapter |
| `Compute/` | RV-521 Raspberry Pi 5, RV-522 ESP32 board, RV-552 touch display |
| `Electronics/` | RV-531 motor driver, RV-532 power PCB keep-in (board outline, holes and part height), RV-541 battery (11.1 V 5200 mAh 3S2P pack), RV-551 E-stop, RV-553 bumper microswitch, RV-542 XT60 female (battery side), RV-543 XT60 male (robot side), RV-611 Mill-Max 0845 Omniball dock pin (Mill-Max's own model), RV-612 dock pole PCB envelope |
| `Hardware/` | RV-554 caster spring (Lee Spring LC 026EE 10S, 0.38 N/mm), used twice; RV-613 dock pole spring (Lee Spring LP 018E 06 S316), used twice |
| `vendor/` | vendor STEP and SOLIDWORKS files and datasheets the models are based on (`MillMax_0845/` holds the dock pin) |

### Drawings
One `.SLDDRW` per manufactured part (RV-301 to RV-322, RV-410, RV-420, RV-430 to RV-435, and the dock's RV-601 to RV-605) on ISO A3, third-angle projection. `RV-100_RoamView.SLDDRW` is the assembly drawing on A2, with a BOM table and balloons. `PDF/` holds a PDF of each drawing.

`Assembly_Guide/` explains how the robot goes together in 16 steps, one exploded image per step, and how to take it apart for service. The same guide comes as Markdown (`RV-100_Assembly_Guide.md`) and as a PDF. `assembly_guide.py` writes it from the CAD meshes. To change the wording, edit the step text in that script and rerun it. `RV-100_assembly.mp4` animates the same steps, then shows the common service jobs and a full teardown. `assembly_video.py` makes it from the same step list, so the video and the guide stay in step.

The BOM is `RV-100_BOM.csv`, with an `.xlsx` copy. The dock has its own, `RV-600_BOM.csv`. It groups items into purchased, manufactured, reserved and hardware. `RV-100_Electrical_BOM.md` lists the electrical parts with their supply, current and connector data.

### Exports
- `STEP/`: every part, RV-100, RV-600 and RV-190.
- `STL/`: the printed parts, including the dock's housing, carrier and cover, in mm.
- `DXF/`: flat patterns of the sheet-metal parts, including the dock's base plate and tag upright.

### Simulation
Checks and their results, local only (not in git). `Validation_Report.md` summarises them and `HOW_TO_RUN_SIMULATIONS.md` shows how to rerun each one. `MassProps/`, `Interference/`, `FEA/`, `Motion/` and `FOV/` hold the robot checks, `Docking/` the docking stack-up, the dock interference pass and the dock presentation video, and `MATLAB/` the Simscape dynamics and arena runs.

## The build scripts

`Admin/build_scripts/` rebuilds the model from `RV_globals.txt`. Every script runs in one Python 3.11 venv, `Admin/.venv`, built from `requirements.txt`.

After a design change, run `rebuild.py`. It works out which parts, assemblies, exports, checks and videos the change affects and reruns only those. It starts its own hidden SolidWorks sessions, four by default, and builds parts side by side while the FEA, sight-line checks and videos run on the other cores. Videos render on the GPU and encode with NVENC.

```powershell
cd "hardware\RobotCAD\Admin\build_scripts"
..\.venv\Scripts\python rebuild.py --dry-run
..\.venv\Scripts\python rebuild.py
```

The dry run lists each step it would run and why, for example a global that changed or an upstream part that was rebuilt. `--only dock` limits the run to the dock and what it needs (other targets are `robot`, `fea`, `media`, `docs`, `checks`, or a part number such as `RV-306`). `--skip media` leaves the videos out, `--all` rebuilds everything, and `--sw-jobs 3` changes the number of SolidWorks sessions. `run_all.ps1` does the same thing from PowerShell.

The runner never touches a SolidWorks window you have open, but it cannot rewrite a file you have open, so close those parts first. It also refuses to overwrite a part or assembly that was edited by hand in SolidWorks since it last wrote it, because the next build would lose that edit. Move the change into the build script or the globals, or pass `--force`. What was built from which inputs is kept in `Admin/build_state.json`, and each run's logs go to `Admin/logs/`.

The scripts it runs can still be run on their own:

| Group | Scripts | Output |
|---|---|---|
| Build, in this order | `build_000_master_layout.py`, `build_500_cots.py`, `build_400_weldments.py`, `build_430_sheetmetal.py`, `build_300_printed.py`, `build_600_dock.py`, `set_masses.py`, `build_100_assemblies.py` | the parts and assemblies above |
| Update | `update_from_globals.py` | re-links parts to the globals file after a folder move |
| Documents | `drawings.py`, `bom.py`, `bom_xlsx.py`, `bom_purpose.py` | drawings, BOM and the Purpose text for each part |
| Export | `export_all.py`, `export_fov_stl.py`, `export_urdf.py`, `export_views.py` | STEP, STL, DXF, URDF data and review images |
| Checks | `validate.py`, `hand_calcs.py`, `fea.py`, `fov_check.py`, `dock_tolerance.py`, `verify_bodies.py`, `verify_cots.py` | interference, mass, hand calcs, FEA, sensor sight lines, docking stack-up |
| Media | `bay_video.py`, `drive_video.py`, `dock_video.py`, `presentation_views.py`, `assembly_guide.py`, `assembly_video.py` | videos, presentation images, the assembly guide and its video |
| Shared code | `rv_sw.py`, `cots.py`, `cots_data.py`, `asm.py`, `rvbuild/` | SolidWorks API helpers, the COTS part builder and its datasheet numbers, assembly helpers, the runner |

A script run on its own attaches to the SolidWorks you have open. To rebuild one item, pass its number, for example `python build_300_printed.py 307` or `python drawings.py RV-307`. `hand_calcs.py` reads the mass and centre of mass from `Simulation/MassProps/mass_inertia.csv` when you give it no arguments, and `fea.py` takes its loads from the same calculation.

The tests for the runner are in `build_scripts/tests`. Run them with `..\.venv\Scripts\python -m pytest`; add `-m sw` to include the test that starts a real SolidWorks session.