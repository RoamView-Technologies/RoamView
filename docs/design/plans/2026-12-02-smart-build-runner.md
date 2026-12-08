# Smart Build Runner and Script Audit Implementation Plan

**Goal:** One command, `python rebuild.py`, that reruns only the RoamView CAD/analysis/media steps whose inputs changed, in parallel across private hidden SolidWorks sessions and CPU/GPU processes, plus an audit that removes hand-copied numbers from every build script.

**Architecture:** A small package `build_scripts/rvbuild/` holds the step table, dependency graph, fingerprint state, tracing, a SolidWorks worker pool (one private `SLDWORKS.exe` per worker, attached through its ROT moniker) and a subprocess pool for Python-only steps. Existing scripts keep their CLIs; the runner calls their `PARTS`/`BUILD` tables and `main()`s directly inside workers by injecting the session into `rv_sw.app()`.

**Tech Stack:** Python 3.11 (`Admin/.venv`), pywin32 COM to SolidWorks 2026, pytest, multiprocessing, imageio-ffmpeg (NVENC), pyvista/VTK.

**Spec:** `docs/design/specs/2026-12-02-smart-build-runner-design.md`

All paths below are relative to `hardware/RobotCAD/Admin/build_scripts/` unless they start with `hardware/` or `docs/`.

## Global Constraints

- Python 3.11 only; every new dependency goes in `requirements.txt` with `; python_version == "3.11"`.
- Never attach to, save into, or close a SolidWorks session the runner did not start. `Dispatch`/`DispatchEx` attach to the first running session, so private sessions are started with `C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe` and found in the ROT under `SolidWorks_PID_<pid>`.
- Fast mode per session: `Visible = False`, `CommandInProgress = True`, `ModelView.EnableGraphicsUpdate = False`, `FeatureManager.EnableFeatureTree = False`.
- Default 4 SolidWorks workers (`--sw-jobs`); Python pool default = physical cores (20) minus SW workers (`--jobs`).
- State file `hardware/RobotCAD/Admin/build_state.json`, committed, all paths stored relative to `ROOT` (`hardware/RobotCAD`).
- Logs to `hardware/RobotCAD/Admin/logs/<YYYYmmdd-HHMMSS>/<step id with : replaced by _>.log`; `Admin/logs/` is git-ignored.
- Existing CLIs stay valid: `build_300_printed.py 306`, `build_100_assemblies.py 100`, `fea.py all`, `validate.py massprops`, `drawings.py RV-307`, `hand_calcs.py <mass> <com_x> <com_z>`.
- No geometry or design changes. Real engineering problems found by the audit are reported, not redesigned.
- Battery RV-541: 3S2P, 11.1 V nominal, 12.6 V peak, 7 A max discharge (from `build_500_cots.py` RV-541 metadata).
- Known SolidWorks quirks to respect: rebuilding a part breaks mates in every assembly using it and drops its mass override (so assemblies and `set_masses` depend on parts); call `CloseAllDocuments(True)` between jobs; after "server threw an exception" or RPC failure the session is poisoned and must be relaunched; `SaveAs3` can transiently fail on an OneDrive lock and succeed on retry.
- Commits: stage only the files a task lists. Never stage `.SLDPRT/.SLDASM/.SLDDRW`, exports, or `Admin/.venv`.

## Review Focus

1. A target `.SLDPRT/.SLDASM` is open (locked) in the owner's own SolidWorks: the step fails with `close <file> in SolidWorks`, its dependents are skipped with that reason, independent steps finish. (Task 5 test `test_locked_output_fails_step`.)
2. A SolidWorks session dies mid-job (RPC failure, "server threw an exception"): the worker relaunches its session and retries the job once; a second failure marks the step failed, the pool keeps running. (Task 5 test `test_poisoned_session_relaunch_and_retry`.)
3. `build_state.json` missing, corrupt, or written on another machine: missing/corrupt means every step is stale (with a warning, never a crash); relative paths make a teammate's file valid. (Task 2 test `test_corrupt_state_means_all_stale`.)
4. Ctrl+C during a run: every private SolidWorks process is exited or killed, and state is kept only for steps that finished. (Task 7 test `test_interrupt_kills_sessions_and_keeps_finished_state`.)
5. A global is renamed, removed, or becomes unresolvable in `RV_globals.txt`: a part that read a now-missing global is stale; an unresolvable file stops the runner before any session starts, with the `read_globals` error. (Task 2 test `test_removed_global_marks_reader_stale`, Task 7 test `test_bad_globals_stops_before_sessions`.)

---

### Task 1: Step model, dependency graph and scheduler

**Files:**
- Create: `rvbuild/__init__.py` (empty), `rvbuild/steps.py`, `rvbuild/graph.py`
- Create: `tests/conftest.py` (adds `build_scripts` to `sys.path`), `tests/test_graph.py`
- Modify: `requirements.txt` (add `pytest==8.4.2 ; python_version == "3.11"`), `hardware/RobotCAD/.gitignore` (add `Admin/logs/`)

**Interfaces:**
- Produces (`rvbuild/steps.py`):
  ```python
  @dataclass
  class Step:
      id: str                    # "part:RV-306", "asm:RV-100", "export:RV-306", "fea:bracket", ...
      kind: str                  # "sw" (needs a SolidWorks session) or "py" (subprocess)
      action: tuple              # ("table", module, table_name, key) | ("script", script_file, args_tuple)
      outputs: list[str]         # paths relative to ROOT
      deps: list[str]            # declared upstream step ids
      tags: set[str]             # "dock", "robot", "fea", "media", "docs", "checks"
  ```
- Produces (`rvbuild/graph.py`):
  - `topo_order(steps: dict[str, Step]) -> list[str]` — raises `ValueError("cycle: a -> b -> a")`.
  - `downstream(steps, ids: set[str]) -> set[str]` — the ids plus everything that depends on them.
  - `select(steps, only: list[str] | None, skip: list[str], stale: set[str]) -> set[str]` — with `only`, the matching steps (by id, tag, or part number such as `RV-306`) plus their stale upstream; minus steps tagged/ids in `skip` and everything downstream of skipped stale steps.
  - `class Scheduler(steps, todo: set[str])`: `ready() -> list[str]` (todo steps whose todo-deps all succeeded, not yet handed out), `finish(id: str, ok: bool, reason: str = "")`, `skipped: dict[str, str]` (id → "skipped: <failed id> failed"), `done() -> bool`.

- [ ] **Step 1: Write failing tests in `tests/test_graph.py`**
  - `test_topo_order_respects_deps`: steps a←b←c → order `["a","b","c"]`.
  - `test_cycle_raises`: a↔b → `ValueError` whose message contains `"cycle"`.
  - `test_downstream_includes_transitive`: a←b←c, `downstream({"a"}) == {"a","b","c"}`.
  - `test_select_only_tag_pulls_stale_upstream`: `part:RV-601`(tag dock)←`asm:RV-600`(dock); `layout` stale and upstream of `part:RV-601`; `select(only=["dock"], skip=[], stale={"layout","part:RV-601","asm:RV-600"}) == {"layout","part:RV-601","asm:RV-600"}`.
  - `test_select_part_number`: `only=["RV-306"]` selects `part:RV-306`, `export:RV-306`, `drawing:RV-306` when stale.
  - `test_skip_media`: `skip=["media"]` removes every `media`-tagged step.
  - `test_failure_skips_dependents_only`: a←b, c independent; `finish("a", False)` → `ready()` never returns b, `skipped["b"] == "skipped: a failed"`, c still ready.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_graph.py -v` — expect FAIL (`ModuleNotFoundError: rvbuild`).
- [ ] **Step 3: Implement `Step`, `topo_order`, `downstream`, `select`, `Scheduler`.** Kahn's algorithm for `topo_order`; `Scheduler` keeps an in-flight set so `ready()` never returns the same id twice.
- [ ] **Step 4: Run** the same command — expect PASS.
- [ ] **Step 5: Commit** `rvbuild/__init__.py rvbuild/steps.py rvbuild/graph.py tests/ requirements.txt hardware/RobotCAD/.gitignore` — `feat(build): step graph and scheduler for rebuild runner`.

### Task 2: Fingerprints, state file and hand-edit guard

**Files:**
- Create: `rvbuild/state.py`, `tests/test_state.py`

**Interfaces:**
- Consumes: `Step` (Task 1).
- Produces (`rvbuild/state.py`):
  - `file_hash(path: str, cache: dict) -> str` — sha1 hex of the bytes; `cache` keyed by `(abs path, size, mtime_ns)`.
  - `fingerprint(step: Step, scripts: list[str], globals_read: dict[str, float], input_hashes: dict[str, str]) -> str` — sha1 over the step's `action`, the content hashes of `scripts` (its script plus the project modules it imports), the sorted `globals_read` items, and the sorted `input_hashes` items.
  - `class BuildState`: `load(path) -> BuildState` (missing or invalid JSON → empty state and `.warning` set), `save()` (atomic: write `.tmp` then `os.replace`), `entry(step_id) -> dict | None`, `record(step_id, fp: str, globals_read: dict[str, float], inputs: list[str], outputs: dict[str, str])`. Entry JSON: `{"fp", "globals", "inputs", "outputs", "t"}`; all paths relative to ROOT.
  - `is_stale(step, state, current_globals: dict[str, float], fp_now: str, root: str) -> tuple[bool, str]` — reason strings: `"never built"`, `"output missing: <path>"`, `"global changed: NAME a -> b"`, `"global removed: NAME"`, `"input changed: <path>"`, `"script changed"`.
  - `hand_edited(step, state, root, cache) -> list[str]` — outputs whose current hash differs from the recorded one.

- [ ] **Step 1: Write failing tests in `tests/test_state.py`** (use `tmp_path` files):
  - `test_unchanged_step_is_fresh`: record then `is_stale` → `(False, "")`.
  - `test_changed_global_reason`: recorded `{"DOCK_POLE_H": 40.0}`, current 42.0 → `(True, "global changed: DOCK_POLE_H 40.0 -> 42.0")`.
  - `test_removed_global_marks_reader_stale`: recorded global absent now → reason `"global removed: DOCK_POLE_H"`.
  - `test_unread_global_change_ignored`: a global the step never read changes → fresh.
  - `test_missing_output_is_stale`: delete an output → reason starts `"output missing:"`.
  - `test_corrupt_state_means_all_stale`: file contains `{not json` → `BuildState.load` does not raise, `.warning` mentions the file, every step stale with `"never built"`.
  - `test_hand_edit_detected`: change an output's bytes after `record` → `hand_edited` returns its relative path.
  - `test_paths_relative`: saved JSON contains no drive letter.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_state.py -v` — FAIL.
- [ ] **Step 3: Implement `rvbuild/state.py`.**
- [ ] **Step 4: Run** — PASS.
- [ ] **Step 5: Commit** `rvbuild/state.py tests/test_state.py` — `feat(build): fingerprints, build_state.json and hand-edit guard`.

### Task 3: Tracing globals and document dependencies

**Files:**
- Create: `rvbuild/trace.py`, `tests/test_trace.py`

**Interfaces:**
- Produces (`rvbuild/trace.py`):
  - `class RecordingGlobals(dict)` — records every key read through `[]`, `.get`, `in` into `.read: dict[str, float]`; `reset()` clears `.read`.
  - `instrument(modules: list[ModuleType]) -> RecordingGlobals` — one shared recorder: replaces any module-level `G` dict and any module-level `read_globals` name (including `rv_sw.read_globals`) so later calls return the shared recorder. Only modules whose `__file__` is inside `build_scripts`.
  - `doc_dependencies(sw, path: str) -> list[str]` — absolute paths from `sw.GetDocumentDependencies2(path, False, True, False)`, which returns a flat `[name, path, name, path, ...]` array (verify on first live run; if empty, fall back to `IModelDocExtension` traversal of components for assemblies).

- [ ] **Step 1: Write failing tests in `tests/test_trace.py`**
  - `test_recording_globals_tracks_reads`: `g = RecordingGlobals({"A": 1.0, "B": 2.0}); g["A"]; g.get("B")` → `g.read == {"A": 1.0, "B": 2.0}`.
  - `test_instrument_replaces_module_G_and_read_globals`: build two fake modules (`types.ModuleType`, `__file__` set inside `build_scripts`) with `G = {...}` and `read_globals = lambda: {...}`; after `instrument`, reading `mod.G["X"]` and `mod.read_globals()["Y"]` both land in the shared recorder's `.read`.
  - `test_instrument_ignores_foreign_modules`: a module whose `__file__` is in site-packages is untouched.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_trace.py -v` — FAIL.
- [ ] **Step 3: Implement `rvbuild/trace.py`.**
- [ ] **Step 4: Run** — PASS.
- [ ] **Step 5: Commit** `rvbuild/trace.py tests/test_trace.py` — `feat(build): trace globals reads and document dependencies`.

### Task 4: Private SolidWorks sessions and fast mode in `rv_sw`

**Files:**
- Create: `rvbuild/sw_session.py`, `tests/test_sw_session.py`
- Modify: `rv_sw.py:47-51` (`app()`)

**Interfaces:**
- Produces (`rvbuild/sw_session.py`):
  - `SLDWORKS_EXE = r"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"`
  - `launch_private(timeout: float = 240) -> tuple[subprocess.Popen, object]` — Popen the exe, poll `pythoncom.GetRunningObjectTable()` for a moniker display name containing `SolidWorks_PID_<proc.pid>`, return `(proc, cast(w32.Dispatch(obj), "ISldWorks"))`; on timeout kill the process and raise `RuntimeError`. This is the working code from the spike (`sw_spike.py`, `launch_own`).
  - `set_fast(sw, on: bool) -> None` — the four fast-mode settings from Global Constraints (view-level ones applied to the active doc when one is open).
  - `shutdown(proc, sw, grace: float = 20) -> None` — `ExitApp`, wait, then kill.
  - `is_locked(path: str) -> bool` — `True` when `open(path, "r+b")` raises `PermissionError`.
  - `is_poisoned(exc: Exception) -> bool` — `True` for `pywintypes.com_error` with hresult in `{-2147023170, -2147023174, -2147417851, -2147418111}` or message containing `"server threw an exception"`.
- Produces (`rv_sw.py`): module-level `_SESSION = None`; `app()` returns `_SESSION` when set (no Visible change), otherwise today's behaviour (attach to the running session, `Visible = True`).

- [ ] **Step 1: Write failing tests in `tests/test_sw_session.py`**
  - `test_app_returns_injected_session`: set `rv_sw._SESSION = sentinel` → `rv_sw.app() is sentinel`; reset after.
  - `test_is_locked_false_for_free_file` and `test_is_locked_true_while_held` (hold the file open with `msvcrt.locking` or a second `open` with Windows share-deny via `win32file.CreateFile(..., 0 share mode)`).
  - `test_is_poisoned_classifies`: fake `com_error(-2147417851, ...)` → True; `ValueError` → False.
  - `test_launch_private_live` marked `@pytest.mark.sw` (skipped unless `-m sw`): launches, asserts `sw.GetProcessID() == proc.pid`, a PID not seen before the call, then `shutdown`; afterwards the owner's pre-existing SolidWorks PIDs are unchanged.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_sw_session.py -v` — FAIL. Register the `sw` marker in `tests/conftest.py`, skipped by default.
- [ ] **Step 3: Implement `rvbuild/sw_session.py` and the `rv_sw.app()` change.**
- [ ] **Step 4: Run** `... -m pytest tests/test_sw_session.py -v` — PASS; then `... -m pytest tests/test_sw_session.py -m sw -v` with SolidWorks installed — PASS, and `tasklist /FI "IMAGENAME eq SLDWORKS.exe"` afterwards shows only the PIDs that existed before.
- [ ] **Step 5: Commit** `rvbuild/sw_session.py rv_sw.py tests/test_sw_session.py tests/conftest.py` — `feat(build): private hidden SolidWorks sessions`.

### Task 5: SolidWorks worker pool

**Files:**
- Create: `rvbuild/swpool.py`, `tests/test_swpool.py`

**Interfaces:**
- Consumes: `Step` (T1), `instrument`, `doc_dependencies` (T3), `launch_private`, `set_fast`, `shutdown`, `is_locked`, `is_poisoned` (T4).
- Produces:
  ```python
  @dataclass
  class JobResult:
      step_id: str
      ok: bool
      seconds: float
      globals_read: dict[str, float]
      inputs: list[str]          # ROOT-relative docs the outputs depend on (doc_dependencies of each output)
      error: str | None          # e.g. "close 3DPrinted/RV-306_ChargePadHolder.SLDPRT in SolidWorks"
  class SwPool:
      def __init__(self, n: int, log_dir: str, session_factory=launch_private): ...
      def start(self) -> int          # sessions actually started (licence may refuse some); 0 raises RuntimeError
      def submit(self, step: Step) -> concurrent.futures.Future[JobResult]
      def close(self) -> None          # shutdown every private session; idempotent
  ```
- Worker process loop (one `multiprocessing.Process` per session, job queue in, result queue out): `CoInitialize`; start session via `session_factory`; `set_fast(sw, True)`; `rv_sw._SESSION = sw`. Per job: if any output `is_locked` → fail with the "close … in SolidWorks" message, no SW call; `sw.CloseAllDocuments(True)`; redirect stdout/stderr to the step log; for `("table", module, table, key)` import the module, `instrument` all project modules, call `getattr(module, table)[key](sw)`; for `("script", file, args)` set `sys.argv` and `runpy.run_path(file, run_name="__main__")` (catch `SystemExit(0)`); then `doc_dependencies` of each output. On an exception where `is_poisoned` → `shutdown`, relaunch, retry the job once.

- [ ] **Step 1: Write failing tests in `tests/test_swpool.py`** using a fake `session_factory` returning a fake process and a `FakeSw` (records calls; `CloseAllDocuments`, `GetDocumentDependencies2`, `GetProcessID`, `ExitApp`), and a fake project module `fake_build.py` written to `tmp_path` with `PARTS = {"1": fn}` that reads `G["A"]` and writes an output file:
  - `test_table_job_records_globals_and_success`: result `ok`, `globals_read == {"A": ...}`.
  - `test_locked_output_fails_step`: output held locked → `ok is False`, `error == "close <rel path> in SolidWorks"`, `FakeSw` saw no build call.
  - `test_poisoned_session_relaunch_and_retry`: job raises a poisoned `com_error` first time, succeeds second → `ok`, factory called twice; raises twice → `ok is False` and the pool still runs the next job.
  - `test_start_with_fewer_sessions`: factory fails on the 3rd call with `n=4` → `start() == 2`; all-fail → `RuntimeError`.
  - `test_close_shuts_every_session`: every fake process got `ExitApp` or kill.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_swpool.py -v` — FAIL.
- [ ] **Step 3: Implement `rvbuild/swpool.py`.**
- [ ] **Step 4: Run** — PASS.
- [ ] **Step 5: Commit** `rvbuild/swpool.py tests/test_swpool.py` — `feat(build): SolidWorks worker pool with retry on poisoned sessions`.

### Task 6: The step table (all scripts as steps) and per-document export

**Files:**
- Create: `rvbuild/table.py`, `tests/test_table.py`
- Modify: `export_all.py` — extract `export_doc(sw, path: str) -> list[tuple[str, str, bool]]` from the loop in `main()` (STEP for all, STL for 3DPrinted + RV-602/603/605, DXF for sheet metal + RV-601/604); `main()` keeps its output, calling `export_doc` per file.

**Interfaces:**
- Consumes: `Step` (T1).
- Produces: `build_steps(root: str) -> dict[str, Step]`, built by importing the build modules and reading their tables:

| Steps | action | outputs (glob under ROOT) | declared deps | tags |
|---|---|---|---|---|
| `layout` | table `build_000_master_layout` (its main entry; wrap if it has no table) | `Layout/RV-000*` | — | robot |
| `part:RV-<k>` for each key in `PARTS` of `build_500_cots`, `build_400_weldments`, `build_430_sheetmetal`, `build_300_printed`, `build_600_dock` | `("table", module, "PARTS", k)` | `**/RV-<k>_*.SLDPRT` | `layout` | robot, or dock for 6xx |
| `masses` | script `set_masses.py` | `Simulation/MassProps/mass_table.csv` | all `part:*` | robot |
| `asm:RV-<k>` for each key in `BUILD` of `build_100_assemblies` | `("table", "build_100_assemblies", "BUILD", k)` | `Assemblies/RV-<k>_*.SLDASM` | `masses`, all `part:*`, and the previous `asm:` in `BUILD` order (fallback chain until traced) | dock for 600/620/190 |
| `export:RV-<k>` per part and for asm 100/600/190 | `("table", "export_all", "EXPORT", path)` — `EXPORT` is a dict-like adapter calling `export_doc` | `Exports/STEP/RV-<k>_*.step` (+STL/DXF per rule) | its `part:`/`asm:` (+`masses` for parts) | docs |
| `drawing:RV-<k>` | script `drawings.py RV-<k>` | `Drawings/RV-<k>*.SLDDRW` | its `part:` | docs |
| `bom` | script `bom.py` | `Drawings/RV-100_BOM.csv`, `.xlsx` | all `asm:*` | docs |
| `check:interference`, `check:sweeps`, `check:massprops`, `check:dock` | script `validate.py <cmd>` | `Simulation/Interference/*`, `Simulation/MassProps/mass_inertia.csv`, ... | `asm:RV-100` (`check:dock` → `asm:RV-190`) | checks |
| `check:bodies`, `check:cots` | `verify_bodies.py`, `verify_cots.py` (with the same globs their README usage shows) | log only | all `part:*` | checks |
| `check:dock_tolerance` (py) | `dock_tolerance.py` | `Simulation/Docking/*tolerance*` | all `part:RV-6*` | dock, checks |
| `calc:hand` (py) | `hand_calcs.py` (no args after Task 9) | `Simulation/FEA/hand_calcs_structural.txt`, `Simulation/Motion/hand_calcs_drivetrain.txt` | `check:massprops` | checks |
| `fea:bracket`, `fea:housing`, `fea:guide` (py) | `fea.py <case>` | `Simulation/FEA/fea_<motor_bracket|caster_housing|drawer_guide>.*` | `export:RV-434` / `RV-308` / `RV-433`, `calc:hand` | fea |
| `fov:export` | `export_fov_stl.py` | `Simulation/FOV/parts/*.stl` | `asm:RV-100` | media |
| `fov:check` (py) | `fov_check.py` | `Simulation/FOV/fov_report.txt` | `fov:export` | checks |
| `urdf` (py) | `export_urdf.py` (never `--export`; the runner already ran `fov:export`) | the URDF package files | `fov:export`, `bom` | media |
| `media:bay`, `media:drive`, `media:presentation`, `media:assembly_guide`, `media:assembly_video` (py) | the scripts with default args | their `.mp4`/images | `urdf` (assembly ones: `fov:export`) | media |
| `media:dock_video` (py) | `dock_video.py` | `Simulation/Docking/*.mp4` | `check:dock_tolerance` | dock, media |
| `media:views` | `export_views.py` | its images | `asm:RV-100` | media |

`bom_purpose.py`, `bom_xlsx.py`, `asm.py`, `cots.py`, `rv_sw.py` are libraries, not steps. `update_from_globals.py` stays a manual tool (spec call 4).

- [ ] **Step 1: Write failing tests in `tests/test_table.py`**
  - `test_every_parts_key_has_a_step`: for each module above, every key in `PARTS` maps to `part:RV-<key>`; every `BUILD` key maps to `asm:RV-<key>`.
  - `test_graph_is_acyclic`: `topo_order(build_steps(ROOT))` does not raise.
  - `test_dock_tag_covers_dock_chain`: `select(only=["dock"], ...)` with all stale contains `part:RV-601`, `asm:RV-600`, `asm:RV-190`, `check:dock_tolerance`, `media:dock_video`, and no `part:RV-3*`.
  - `test_no_step_runs_export_urdf_with_export_flag`.
  - `test_export_doc_rules` with a `FakeSw` doc: a `3DPrinted` path yields STEP+STL, a `SheetMetal` path yields STEP+DXF, `COTS` yields STEP only.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_table.py -v` — FAIL.
- [ ] **Step 3: Implement `rvbuild/table.py` and the `export_all.py` refactor.**
- [ ] **Step 4: Run** — PASS; then `..\.venv\Scripts\python export_all.py` behaviour unchanged (manual, SolidWorks open: same `82/82` line).
- [ ] **Step 5: Commit** `rvbuild/table.py export_all.py tests/test_table.py` — `feat(build): step table covering every build script`.

### Task 7: `rebuild.py` command, Python pool, logging and summary

**Files:**
- Create: `rebuild.py`, `rvbuild/pypool.py`, `rvbuild/runner.py`, `tests/test_runner.py`
- Modify: `run_all.ps1` (replace body: activate `..\.venv` and run `python rebuild.py @args`, exit with its code)

**Interfaces:**
- Consumes: everything above.
- Produces:
  - `rvbuild/pypool.py`: `class PyPool(n: int, log_dir: str)`: `submit(step) -> Future[JobResult]` runs `[sys.executable, script, *args]` with cwd `build_scripts`, env `OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=2`, output to the step log; `close()` kills running children.
  - `rvbuild/runner.py`: `run(opts: Options, sw_pool_factory=SwPool, py_pool_factory=PyPool) -> int` (exit code: 0 all ok, 1 any failure, 2 refused by hand-edit guard, 3 bad globals). `Options` dataclass mirrors the CLI.
  - `rebuild.py` CLI: `--dry-run`, `--only TARGET...`, `--skip TARGET...`, `--all`, `--force`, `--sw-jobs N` (4), `--jobs N` (20 − sw-jobs).
- Flow: `read_globals()` (error → print it, exit 3, no sessions); load state; build steps; compute stale + reasons; `select`; hand-edit guard on selected sw steps (any hit without `--force` → list files, exit 2); `--dry-run` prints `step id  reason` per selected step in topo order and exits 0 without starting pools; otherwise start pools lazily (no SolidWorks if no sw step is selected), feed `Scheduler.ready()` to the matching pool, on each result `state.record(...)` and `state.save()` immediately (so finished work survives a crash), print one live line per state change (`RUN`, `OK 12.3s`, `FAIL <error>`, `SKIP <reason>`), then a summary table (counts, total wall time, 5 slowest steps, log folder). `KeyboardInterrupt` → close both pools, save state, exit 130.

- [ ] **Step 1: Write failing tests in `tests/test_runner.py`** with fake pools (return canned `JobResult`s after a short sleep) and a tiny fake step table:
  - `test_dry_run_lists_reasons_and_starts_nothing`: output contains `part:RV-601  global changed: DOCK_POLE_H 40.0 -> 42.0`; pool factories never called.
  - `test_fresh_steps_not_run`: second run with unchanged inputs runs 0 steps.
  - `test_no_solidworks_when_only_py_steps`: `--only fea` with only `fea:*` stale → `SwPool` factory not called.
  - `test_hand_edit_guard_exit_2` and `test_force_overrides_guard`.
  - `test_bad_globals_stops_before_sessions`: unresolvable globals file → exit 3, no pool created.
  - `test_failure_exit_1_and_dependents_skipped`.
  - `test_interrupt_kills_sessions_and_keeps_finished_state`: fake pool raises `KeyboardInterrupt` after one result → both pools' `close()` called, state file holds exactly the finished step, exit 130.
  - `test_state_saved_after_each_step`.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_runner.py -v` — FAIL.
- [ ] **Step 3: Implement `rvbuild/pypool.py`, `rvbuild/runner.py`, `rebuild.py`, `run_all.ps1`.**
- [ ] **Step 4: Run** the whole suite `..\.venv\Scripts\python -m pytest tests -v` — PASS. Then `..\.venv\Scripts\python rebuild.py --dry-run` — every step listed with reason `never built`, no SolidWorks started.
- [ ] **Step 5: Commit** `rebuild.py rvbuild/pypool.py rvbuild/runner.py tests/test_runner.py run_all.ps1` — `feat(build): rebuild.py smart runner`.

### Task 8: GPU video encoding and parallel frame rendering

**Files:**
- Create: `rvbuild/video.py`, `tests/test_video.py`
- Modify: `bay_video.py`, `drive_video.py`, `assembly_video.py`, `presentation_views.py` (video writer only), `dock_video.py:1042-1043`
- Modify: `rvbuild/table.py` (media steps become chunked), `rvbuild/runner.py` (concat step)

**Interfaces:**
- Produces (`rvbuild/video.py`):
  - `ffmpeg_exe() -> str` — `imageio_ffmpeg.get_ffmpeg_exe()`.
  - `has_nvenc() -> bool` — `h264_nvenc` listed by `ffmpeg -hide_banner -encoders` and a 1-frame test encode to `NUL` succeeds; cached.
  - `encoder_args(quality: str = "high") -> list[str]` — NVENC: `["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "20", "-pix_fmt", "yuv420p"]`; fallback: `["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]`.
  - `concat(parts: list[str], out: str) -> None` — ffmpeg concat demuxer, `-c copy`, `-movflags +faststart`.
- Each video script gains `--frames START:END` (render only that frame range, write to `--out`) and uses `encoder_args()` for its writer (`imageio.get_writer(..., codec=..., ffmpeg_params=...)` or the raw ffmpeg pipe in `dock_video.py`, which also switches from `"ffmpeg"` on PATH to `ffmpeg_exe()`).
- Table: a video with total frames `F` becomes `media:<name>#i` chunk steps (`i` in `0..k-1`, `k = min(4, jobs)`, frame ranges split evenly) plus `media:<name>` concat step depending on all chunks. Each script exposes `frame_count(args) -> int` used by the table.

- [ ] **Step 1: Write failing tests in `tests/test_video.py`**
  - `test_encoder_args_fallback` (monkeypatch `has_nvenc` False) → contains `libx264`.
  - `test_encoder_args_nvenc` (True) → contains `h264_nvenc`.
  - `test_concat_joins_chunks`: generate two 10-frame clips with `ffmpeg_exe()` (`testsrc`), concat → `ffprobe`-free check via `imageio.get_reader(out).count_frames() == 20`.
  - `test_chunk_ranges_cover_all_frames`: table split of 1001 frames into 4 → contiguous, no overlap, union = 0..1000.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_video.py -v` — FAIL.
- [ ] **Step 3: Implement `rvbuild/video.py`, the `--frames` option and writer change in each video script, and the chunked media steps.**
- [ ] **Step 4: Run** the tests — PASS. Then manual: `..\.venv\Scripts\python bay_video.py --frames 0:48 --out %TEMP%\bay_chunk.mp4` renders 48 frames; log line names the encoder used.
- [ ] **Step 5: Commit** the listed files — `feat(media): NVENC encoding and chunked parallel rendering`.

### Task 9: `hand_calcs.py` from the real battery and the CAD mass

**Files:**
- Modify: `hand_calcs.py` (module-level code → functions; CLI unchanged)
- Create: `tests/test_hand_calcs.py`

**Interfaces:**
- Produces (`hand_calcs.py`):
  - `PACK = {"cells_s": 3, "v_nom": 11.1, "v_max": 12.6, "i_max_a": 7.0}` — sourced from the RV-541 metadata in `build_500_cots.py` (import the constant there: add `RV541_PACK` dict next to `p541_battery` and use it in both places).
  - `load_massprops(path=ROOT/Simulation/MassProps/mass_inertia.csv) -> tuple[float, float, float]` — `(mass, com_x, com_z)` from the `quantity,value,unit` rows `mass`, `com_x`, `com_z`.
  - `structural(M: float, CX: float, CZ: float) -> dict` — keys used by `fea.py`: `bracket_sigma`, `bracket_sigma_worst`, `bracket_fs`, `bracket_fs_worst`, `bracket_load_n`, `bracket_moment_nmm`, `housing_sigma`, `housing_fs`, `housing_load_n`, `guide_sigma`, `guide_defl_mm`, `guide_fs`, `guide_load_n`; plus `lines: list[str]` (today's report text).
  - `drivetrain(M: float, CZ: float) -> dict` — today's cases plus `peak_current_a` (both motors at the 15 mm threshold torque, plus `COMPUTE_A = 2.5` A at pack voltage for Pi 5 + sensors, stated as an estimate in the report) and `pack_ok = peak_current_a <= PACK["i_max_a"]`; `lines`.
  - CLI: no args → `load_massprops()`; 3 args → as today. Report prints the mass source (`CAD mass properties` or `command line`).
- The supply note is rewritten for the 3S pack (12.6 V peak into 12 V motors: no PWM cap needed beyond 95 %), and a `PACK CURRENT` line prints `peak X.X A vs 7.0 A pack limit -> PASS/CHECK`. It reports `CHECK`, never changes the design.

- [ ] **Step 1: Write failing tests in `tests/test_hand_calcs.py`**
  - `test_load_massprops_reads_csv`: temp CSV with mass 8.087, com_x -1.34, com_z 147.23 → `(8.087, -1.34, 147.23)`.
  - `test_structural_matches_last_report`: `structural(8.06, -2.1, 147.2)` → `bracket_load_n == pytest.approx(77.6, abs=0.1)`, `bracket_sigma == pytest.approx(40.0, abs=0.1)`, `bracket_fs == pytest.approx(4.8, abs=0.05)`, `guide_load_n == pytest.approx(5.8, abs=0.05)` (values from the 2026-12-02 run).
  - `test_no_4s_anywhere`: `"4S"` and `16.8` absent from `"\n".join(drivetrain(8.06, 147.2)["lines"])`; `"3S"` present.
  - `test_pack_current_check_present`: the lines contain `"7.0 A pack limit"`.
  - `test_cli_without_args_uses_cad_mass` (subprocess, temp ROOT via env `RV_ROOT` override if needed, or monkeypatch path) → report contains `CAD mass properties`.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_hand_calcs.py -v` — FAIL.
- [ ] **Step 3: Refactor `hand_calcs.py` and add `RV541_PACK` in `build_500_cots.py`.**
- [ ] **Step 4: Run** — PASS. Manual: `..\.venv\Scripts\python hand_calcs.py` prints the CAD mass source and the pack-current line; `..\.venv\Scripts\python hand_calcs.py 8.06 -2.1 147.2` matches today's structural numbers.
- [ ] **Step 5: Commit** `hand_calcs.py build_500_cots.py tests/test_hand_calcs.py` — `fix(calcs): 3S pack, current check, mass from CAD`.

### Task 10: `fea.py` loads and comparisons from `hand_calcs`

**Files:**
- Modify: `fea.py:172-226` (the three cases)
- Create: `tests/test_fea_inputs.py`

**Interfaces:**
- Consumes: `hand_calcs.load_massprops`, `hand_calcs.structural` (Task 9).
- Produces (`fea.py`): `case_inputs(case: str, hc: dict) -> dict` with `load_n`, `moment_nmm` (bracket only) and `compare: str` (the printed "hand calc: …" line built from `hc`). Cases use these instead of literals (84.4 N, 633 N·mm, 30 N, 5.8 N and the three pasted comparison strings).

- [ ] **Step 1: Write failing tests in `tests/test_fea_inputs.py`**
  - `test_bracket_load_from_hand_calcs`: `case_inputs("bracket", structural(8.06, -2.1, 147.2))["load_n"] == pytest.approx(77.6, abs=0.1)`.
  - `test_compare_text_not_stale`: bracket `compare` contains `"40.0"` and not `"43.5"`; guide `compare` contains the `guide_sigma` value and not `"11.7"`.
  - `test_no_literal_loads_left`: `fea.py` source contains none of `84.4`, `633`, `"43.5-56.9"`, `"11.7 MPa"`.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_fea_inputs.py -v` — FAIL.
- [ ] **Step 3: Implement `case_inputs` and use it in the three cases.**
- [ ] **Step 4: Run** — PASS. Manual: `..\.venv\Scripts\python fea.py bracket` — header shows the load and hand-calc line from current CAD mass; result still PASS.
- [ ] **Step 5: Commit** `fea.py tests/test_fea_inputs.py` — `fix(fea): loads and hand-calc comparison from hand_calcs`.

### Task 11: Environment and documentation cleanup

**Files:**
- Modify: `requirements.txt` (add `pycairo==1.28.0 ; python_version == "3.11"`; fix header so it lists the current scripts, drop `docking_video`)
- Modify: docstrings in `bay_video.py`, `drive_video.py`, `presentation_views.py`, `assembly_video.py`, `dock_video.py`, `fov_check.py`, `fea.py`, `export_urdf.py` that point to `%LOCALAPPDATA%\rvcv`, `C:\rv-venv`, or "the normal Python"
- Modify: `hardware/RobotCAD/README.md` (build-scripts section: `rebuild.py` first, build order includes 600, remove `build_001_reference_dock.py` mentions), `hardware/RobotCAD/Simulation/HOW_TO_RUN_SIMULATIONS.md` (section B: one venv `Admin\.venv`, `python rebuild.py --only fea`, `hand_calcs.py` without args), `hardware/RobotCAD/Simulation/MATLAB/README.md` line 17 (`rebuild.py` instead of the manual sequence)
- Create: `tests/test_env.py`

README prose follows the owner's rule: plain sentences, no bold labels, no dashes (humanizer style).

- [ ] **Step 1: Write failing tests in `tests/test_env.py`**
  - `test_every_third_party_import_in_requirements`: parse imports of every `*.py` in `build_scripts` (ast), drop stdlib (`sys.stdlib_module_names`) and project modules, map import names to distributions (`PIL→pillow`, `skfem→scikit-fem`, `win32com/pythoncom→pywin32`, `cairo→pycairo`, `imageio_ffmpeg→imageio-ffmpeg`), assert each is in `requirements.txt`.
  - `test_no_stale_venv_paths`: no `*.py` in `build_scripts` and none of the three docs mention `rvcv`, `rv-venv`, `build_001_reference_dock`.
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_env.py -v` — FAIL (pycairo missing, rvcv mentions).
- [ ] **Step 3: Make the edits; `pip install -r requirements.txt` in `Admin/.venv`.**
- [ ] **Step 4: Run** — PASS; `..\.venv\Scripts\python -c "import cairo"` succeeds.
- [ ] **Step 5: Commit** the listed files — `docs(build): one venv, rebuild.py in README and simulation guide`.

### Task 12: Audit sweep of every script for hand-copied numbers

**Files:**
- Create: `hardware/RobotCAD/Admin/audit_2026-12.md`
- Modify: whichever scripts the sweep fixes

For each of the 33 scripts, check: (a) engineering numbers that duplicate a global in `RV_globals.txt` or a COTS value defined in `build_500_cots.py`/`build_600_dock.py` (search each numeric literal ≥ 2 significant digits against the evaluated globals and COTS metadata); (b) values read from another script's printed output or typed by hand; (c) CLI/imports that break under the runner (module-level code that runs on import, `Dispatch` calls bypassing `rv_sw.app()`, writes outside `ROOT`). Fix (a)–(c) when the fix is a pure substitution of the source value; list anything else in `audit_2026-12.md` as a question for the owner, one line each: file:line, what, why it matters, suggested source. The 7 A pack-current result from Task 9 goes in that file as an engineering finding.

- [ ] **Step 1: Write `tests/test_audit.py::test_no_dispatch_outside_rv_sw`**: no `w32.Dispatch(`/`DispatchEx(` in any script except `rv_sw.py` and `rvbuild/sw_session.py`; and `test_scripts_import_without_side_effects`: importing each build module (not running `__main__`) does not call `app()` (monkeypatch `rv_sw.app` to raise).
- [ ] **Step 2: Run** `..\.venv\Scripts\python -m pytest tests/test_audit.py -v` — record failures (they seed the audit).
- [ ] **Step 3: Sweep all scripts, fix substitutions, write `audit_2026-12.md`.**
- [ ] **Step 4: Run** the full suite `..\.venv\Scripts\python -m pytest tests -v` — PASS.
- [ ] **Step 5: Commit** the audit file and fixed scripts — `chore(build): audit hand-copied values across build scripts`.

### Task 13: End-to-end verification on the real model

**Files:**
- Create: `hardware/RobotCAD/Admin/rebuild_benchmark.md` (timings and results)

- [ ] **Step 1: Baseline.** Note the sequential timings from the 2026-12-02 run (500: 518 s, 300: 606 s, 100: 490 s) in `rebuild_benchmark.md`.
- [ ] **Step 2: Full run.** Close part files in the owner's SolidWorks. `..\.venv\Scripts\python rebuild.py --all`. Expected: exit 0; summary shows all steps OK; record wall time, per-stage times and peak RAM (Task Manager) in the benchmark file. Owner's SolidWorks PID unchanged before and after.
- [ ] **Step 3: Equivalence.** Compare with the sequential run: `RV-100_BOM.csv` identical except timestamps; `mass_com_tipover.txt` mass and COM within 0.01 kg / 0.1 mm; every `validate.py` report free of new interferences; FEA results equal to the sequential `fea.py all` within 1 %.
- [ ] **Step 4: Second run is a no-op.** `rebuild.py` → `0 steps to run`, no SolidWorks started.
- [ ] **Step 5: Dock-only change.** Change one dock global (e.g. the pole height) by +1 mm, `rebuild.py --dry-run` → only dock-chain steps listed, each with `global changed: …`; run it; revert the global; run again to restore. Record times.
- [ ] **Step 6: Tune.** Try `--sw-jobs 3/4/6`; keep the fastest that stays under 24 GB RAM as the default in `rebuild.py`.
- [ ] **Step 7: Commit** `rebuild_benchmark.md` (and the default change if any) — `docs(build): rebuild benchmark and tuned worker count`.
