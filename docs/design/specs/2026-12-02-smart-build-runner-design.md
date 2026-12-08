# RoamView smart build runner and script audit: design

Date: 2026-12-02. Scope: `hardware/RobotCAD/Admin/build_scripts` (33 scripts, ~9,300 lines).

## Why

A design change today means running scripts one by one, in an order only the README knows, with SolidWorks
redrawing every feature. A rebuild of three stages took ~27 min; the full chain with FEA and videos is longer.
Results also go stale silently: values are copied by hand between scripts (mass and COM typed into
`hand_calcs.py`, a 4S battery hardcoded where the CAD has a 3S pack, old hand-calc numbers printed by `fea.py`).
The owner wants one command, run after any design change, that brings every output up to date as fast as the
machine allows (i7-14700F 20 cores / 28 threads, RTX 5060, 32 GB RAM).

## Goals

1. `python rebuild.py` reruns exactly the steps whose inputs changed, and everything downstream of them.
2. Use the hardware: several hidden SolidWorks sessions building parts at once; the Python-only steps
   (FEA cases, sight-line checks, videos) in parallel processes; video encoding on the GPU.
3. No more hand-copied numbers: each script reads its inputs from the source of truth (globals, CAD-derived
   files, COTS data), so a rerun is always self-consistent.
4. Audit and update every script in `build_scripts` so they all run under the one venv and the runner.

## Non-goals

- Changing any part geometry or design decision. The audit fixes plumbing and stale numbers only; where it
  finds a real engineering issue (e.g. the 7 A pack limit) it reports it, it does not redesign.
- A GUI or file-watcher. A watch mode can be added later on top of `rebuild.py`.
- GPU solvers for FEA. The meshes are small; running the cases side by side is enough.

## Anti-goals (failure even if it "works")

- A stale output reported as fresh, or a failed step whose dependents still run on old inputs.
- Touching the owner's own open SolidWorks session (closing it, saving into it, attaching to it).
- Silently overwriting a part or assembly someone edited by hand in SolidWorks.
- Results that differ from a plain sequential run of the same scripts.

## Constraints

- SolidWorks 2026 through pywin32 COM. `Dispatch`/`DispatchEx` attach to the first running session, so a
  private session is started with `SLDWORKS.exe` and found in the Running Object Table under the moniker
  `SolidWorks_PID_<pid>` (proven in the spike).
- Spike results (RV-308, 15 rebuilds): visible 0.113 s, hidden + graphics off 0.037 s; two hidden sessions in
  parallel 0.033 s each, no slowdown, alongside the owner's open session. ~430 MB and ~10 s start-up per session.
  The licence allowed 3 concurrent sessions.
- Python 3.11 venv at `Admin/.venv`, requirements pinned to 3.11 (`requirements.txt`).
- Generated `.SLDPRT/.SLDASM/.STEP` files are committed to git and synced by OneDrive; a file open in the
  owner's SolidWorks is locked.
- Existing CLIs stay valid (`build_300_printed.py 306`, `fea.py all`, ...) so the README still works.

## Approaches considered

- **A. Smart runner with safe speedups** (chosen): change detection, hidden/no-graphics SolidWorks, Python
  steps in parallel, NVENC encoding. No licence risk.
- **B. A + parallel SolidWorks sessions**: the spike showed the licence and COM allow it with no slowdown, so
  it is folded into A as the SolidWorks worker pool (default 4 sessions, `--sw-jobs` to change).
- **C. A + watch mode** (auto-run on save): convenience, not speed. Deferred.

The owner picked A plus a two-session test; the test passed, so the design is A with B's worker pool.

## Design

### 1. The step graph

Every unit of work is a *step* with declared outputs. Steps (in README order where it matters):

| Stage | Steps | Runs in |
|---|---|---|
| Layout | `build_000_master_layout` | SW pool |
| Parts | one step per part: 5xx COTS, 410/420 weldments, 43x sheet metal, 3xx printed, 6xx dock | SW pool, parallel |
| Masses | `set_masses` | SW pool |
| Assemblies | one step per assembly in `build_100_assemblies` (RV-110 ... RV-100, RV-190, RV-600) | SW pool, in dependency order |
| Exports | `export_all` per document, `export_fov_stl`, `export_urdf --export` | SW pool |
| Documents | `drawings` per part, `bom` (+ `bom_xlsx`) | SW pool / Python |
| Checks | `validate interference`, `validate sweeps`, `validate massprops`, `verify_bodies`, `verify_cots`, `dock_tolerance` | SW pool / Python |
| Analysis | `hand_calcs`, `fea` (one step per case), `fov_check` | Python pool |
| Media | `bay_video`, `drive_video`, `dock_video`, `assembly_video`, `assembly_guide`, `presentation_views`, `export_views` | Python pool, GPU |

Edges come from two places:
- **Declared** in a step table in the runner (stage order above, e.g. FEA needs the STEP exports).
- **Traced** at run time (below): which globals each part builder read and which documents each step opened.
  Traced edges replace the declared ones once a step has run once, so the graph tightens with use.

### 2. Change detection (fingerprints)

Each step's fingerprint = hash of: the script file and the shared modules it imports (`rv_sw`, `cots`, `asm`,
...), the values of the globals it read, the fingerprints of the documents it opened, and its arguments.
Stored after a successful run in `Admin/build_state.json` (committed, so a pull carries it with the files).

A step is stale when its fingerprint differs or an output file is missing. Stale propagates downstream.

**Tracing.** While a step runs, `read_globals()` returns a recording dict and `OpenDoc6`/`NewDocument` calls
are wrapped, so the runner learns per part which globals and documents it depends on. Example: changing
`DOCK_POLE_H` rebuilds only the dock parts that read it, then RV-600, RV-190, their exports, `dock_tolerance`
and `dock_video`; it does not touch the 300-series.

**Hand-edit guard.** The runner stores the file hash it wrote for every `.SLDPRT/.SLDASM`. If the file on disk
no longer matches (someone edited it in SolidWorks), the runner stops before overwriting it and names the file;
`--force` overrides.

### 3. SolidWorks worker pool

- `N` worker processes (default 4; 32 GB allows more for parts, assemblies are heavier). Each launches its own
  hidden `SLDWORKS.exe`, attaches by `SolidWorks_PID_<pid>`, and stays up for the whole run.
- Fast mode on every session: `Visible = False`, `CommandInProgress = True`, `EnableGraphicsUpdate = False`,
  feature tree updates off. `rv_sw.app()` gains this mode and accepts an injected session, so the existing
  scripts run unchanged under a worker and still run standalone.
- Part steps are calls into the existing `PARTS[key](sw)` tables, so one part = one job.
- Never attaches to a session it did not start; on exit it calls `ExitApp` on its own sessions and kills any
  that hang. Before saving, it checks the target file is not locked and reports "close X in SolidWorks" if it is.
- If the licence refuses another session, the pool runs with however many started.

### 4. Python pool and GPU

- A process pool (default: physical cores minus the SolidWorks workers) runs analysis and media steps as soon as
  their inputs are ready, overlapping with SolidWorks work still in progress.
- FEA cases run as separate processes, BLAS threads capped per process to avoid oversubscription.
- Videos: frames rendered by pyvista/VTK off-screen on the RTX; long videos split into frame ranges across
  processes and joined with ffmpeg. Encoding uses `h264_nvenc`, falling back to `libx264` when NVENC is missing.

### 5. The command

```
python rebuild.py                 # run everything stale, in parallel
python rebuild.py --dry-run       # list what would run and why (which global / file changed)
python rebuild.py --only dock     # limit to a target and what it needs (dock, robot, fea, media, part RV-306 ...)
python rebuild.py --all           # ignore fingerprints, rebuild everything
python rebuild.py --skip media    # leave a stage out
python rebuild.py --sw-jobs 3 --jobs 12 --force
```

Output: a live line per step (queued / running / done / failed / skipped because X failed), then a summary table
with times, and the slowest steps. Each step's full output goes to `Admin/logs/<run>/<step>.log`. A failure stops
only its dependents; independent branches finish. Exit code is non-zero if anything failed. `run_all.ps1`
becomes a two-line wrapper that activates the venv and calls `rebuild.py`.

### 6. Script audit (every script in `build_scripts`)

Fixes known now:
- `hand_calcs.py`: battery from RV-541 data (3S, 11.1 V nominal, 12.6 V peak, 7 A max discharge) instead of the
  hardcoded 4S; add a check of peak current (both motors + compute) against the 7 A limit; read mass and COM from
  `Simulation/MassProps` when no arguments are given.
- `fea.py`: loads and the printed "hand calc" comparison computed from the same functions as `hand_calcs.py`,
  not pasted numbers.
- `dock_video.py`: uses the ffmpeg from `imageio-ffmpeg` instead of one on PATH; `pycairo` added to
  `requirements.txt`.
- Docstrings and the README that point at `rvcv`, `C:\rv-venv` or "the normal Python" updated to the one venv;
  references to the removed `build_001_reference_dock.py` removed; `HOW_TO_RUN_SIMULATIONS.md` updated.

Then a sweep of all 33 scripts for the same class of problem: hardcoded engineering numbers that duplicate a
global or a COTS datasheet value, inputs copied from another script's output, missing requirements, broken
imports, and CLIs. Each finding is fixed or, if it is a design question, listed for the owner.

## Decided by the owner

- Approach A, with a test of parallel SolidWorks sessions (passed; folded in).
- Priority is speed on the existing hardware.

## Calls made in this design (owner to check)

1. One command, `rebuild.py`, in `build_scripts`; `run_all.ps1` kept as a wrapper.
2. Media and FEA run by default when stale (they only rerun when their inputs change); `--skip` to leave out.
3. `build_state.json` is committed with the CAD files.
4. A globals change regenerates the affected parts with their builders rather than using
   `update_from_globals.py`, because builders also place geometry from Python-side globals.
5. Default 4 SolidWorks sessions, measured and tuned in the first real run.
6. The hand-edit guard refuses to overwrite manually changed CAD files without `--force`.

## Left to the builder

- Exact assembly dependency order inside `build_100_assemblies.py` (use the traced opens).
- Whether the parts series really are independent of each other (the tracer will show any part that opens another).
- NVENC availability in the bundled ffmpeg and the frame-split size per video.
- Worker count and BLAS thread caps after measuring a real full run.

## Done when

- `python rebuild.py --all` produces the same CAD, BOM, checks and reports as the sequential scripts, faster,
  with timings recorded.
- Changing one dock global and running `python rebuild.py` rebuilds only the dock chain.
- `--dry-run` explains every step it would run.
- `hand_calcs.py` and `fea.py` agree with each other and with the current CAD mass, and every script runs in the
  `Admin/.venv` with `requirements.txt`.
