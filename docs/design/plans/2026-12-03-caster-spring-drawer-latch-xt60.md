# Caster springs, drawer latch and XT60 mount: implementation plan

**Goal:** Softer front caster springs, a printed snap latch on the battery drawer, and a floating blind-mate XT60 at the drawer's inner end, all in the RV-100 build scripts.

**Architecture:** Every change goes into the Python build scripts and `Admin/RV_globals.txt`, never into SolidWorks files by hand. Pure geometry checks live in a new `mech_checks.py` with pytest tests; CAD correctness is proven by `validate.py` (interference, sweeps, massprops) and the MATLAB caster sweep. `rebuild.py` regenerates whatever each change touches.

**Tech Stack:** Python 3 + pywin32 driving SolidWorks 2026 (`rv_sw.py`, `cots.py`, `asm.py`), pytest, MATLAB R2024a Simscape (`Simulation/MATLAB`).

**Spec:** `docs/design/specs/2026-12-03-caster-spring-drawer-latch-xt60-design.md`

Paths below are relative to `hardware/RobotCAD/Admin/build_scripts/` unless they start with `hardware/` or `docs/`.

## Global Constraints

- No commits. The user has said "not yet" for the whole RobotCAD tree; leave all changes in the working tree.
- Change parts only through the build scripts and globals. `rebuild.py` refuses to overwrite hand-edited files; never pass `--force` without asking.
- Rebuilding any part breaks the mates of every assembly that uses it: always finish with `rebuild.py` (or `build_100_assemblies.py <sub>` then `100`), then `set_masses.py`, and confirm RV-100 rebuilds with no errors.
- Part numbers are `RV-xxx`; never write "Rev C". Docs are plain prose: no bold labels, no dashes in README text.
- Python: `..\.venv\Scripts\python` for `rebuild.py` and pytest; `%LOCALAPPDATA%\rvcv` for pyvista/trimesh scripts.
- Spring acceptance (from the spec, rate window widened to 0.38 N/mm because the only confirmed catalogue part near the target is 0.38): preload 4 to 7 N per spring installed; at full 10 mm travel at least 1 mm above solid and under the catalogue maximum load; MATLAB crosses a 15 mm square threshold both ways with at least 4 mm of bump travel left under 1 m/s² braking.
- Latch: PETG, bending strain at full deflection at most 2 %; engages only in the last 1 mm of drawer travel.
- XT60 float: at least ±1.5 mm in y and ±1 mm in z; funnel capture at least ±2 mm.
- XT60 polarity (my call, reason: the live side must have recessed contacts, and a male plug on the battery could short on the aluminium tray): female XT60 on the battery leads, male XT60 on the robot side. This replaces the BOM text of HW-22 (male on the battery).

## Review Focus

1. Drawer pushed home at the edge of its side play (±1.5 mm): the funnel must catch the plug before the pins touch, and the drawer must not bind. Owned by Task 4 (sweep at y offsets).
2. Latch clicking before the XT60 is fully seated: the hook must reach its catch only after the plug's full engagement. Owned by Task 3/Task 4 integration test in Task 5.
3. Spring near solid on a hard bump plus braking: margin at full travel must hold with the chosen part's real solid height, not the nominal. Owned by Task 2 (`spring_state` test on the datasheet numbers).
4. Drawer stroke with the new hook and catch rib: the catch must clear the tray walls and battery over the whole 250 mm pull. Owned by Task 3 (sweeps).
5. Robot-side male pins live while the drawer is out (charger on the dock can back-feed the bus): flag in the BOM and the docking doc as an electronics requirement (reverse-block on the charge input). Owned by Task 5 (docs).

---

### Task 1: Geometry checks module

**Files:**
- Create: `mech_checks.py`
- Test: `tests/test_mech_checks.py`

**Interfaces:**
- Produces: `spring_state(rate_n_mm: float, free_len: float, solid_len: float, max_load_n: float, installed_len: float, travel: float) -> dict` with keys `preload_n`, `force_full_n`, `len_full`, `solid_margin`, `load_margin_n`, `ok` (ok = solid_margin >= 1.0 and force_full_n <= max_load_n and installed_len < free_len).
- Produces: `cantilever_strain(thickness: float, length: float, deflection: float) -> float` (rectangular section, root-fixed: 1.5 · t · y / L²).
- Produces: `capture_ok(funnel_half_width: float, play: float, margin: float = 0.5) -> bool`.

- [ ] **Step 1: Write the failing tests**

```python
from mech_checks import spring_state, cantilever_strain, capture_ok

def test_spring_state_current_part():           # LC 032E 05 S as built
    s = spring_state(1.751, 19.05, 4.7, 23.34, 16.0, 10.0)
    assert round(s["preload_n"], 1) == 5.3
    assert round(s["force_full_n"], 1) == 22.9
    assert round(s["solid_margin"], 1) == 1.3
    assert s["ok"]

def test_spring_state_too_close_to_solid():
    s = spring_state(0.38, 28.58, 5.57, 8.72, 16.0, 10.0)   # LC 026EE 10S in the current seat
    assert s["solid_margin"] < 1.0 and not s["ok"]

def test_cantilever_strain():
    assert abs(cantilever_strain(2.0, 16.0, 1.5) - 0.01758) < 1e-4

def test_capture():
    assert capture_ok(2.0, 1.5) and not capture_ok(1.8, 1.5)
```

- [ ] **Step 2: Run, expect failure** — `..\.venv\Scripts\python -m pytest tests/test_mech_checks.py -v` → FAIL, module not found.
- [ ] **Step 3: Implement the three functions** in `mech_checks.py` (plain arithmetic, mm and N).
- [ ] **Step 4: Run, expect pass**, then the whole suite: `..\.venv\Scripts\python -m pytest -q` → 116 passed (112 + 4), 1 skipped.

### Task 2: Softer caster springs

**Files:**
- Modify: `hardware/RobotCAD/Admin/RV_globals.txt` (`SPRING_OD`, `SPRING_WIRE`, `SPRING_FL`, `SPRING_SOLID`, `SPRING_K`, `SPRING_SEAT`, `SPRING_L` if the seat changes)
- Modify: `cots_data.py:16-17` (`RV554_SPRING` max load and total coils)
- Modify: `build_500_cots.py:307-321` (`p554_caster_spring` name, vendor PN, DimSource)
- Modify: `build_100_assemblies.py` (`P["spring"]` path if the file name changes), `bom_purpose.py` (RV-554 text if needed)
- Modify: `hardware/RobotCAD/Simulation/MATLAB/rv_params.m:112-114` (`P.spring.k`, `P.spring.F0`)
- Test: `tests/test_mech_checks.py`

**Interfaces:**
- Consumes: `spring_state` (Task 1).
- Produces: globals `SPRING_*` for the chosen part; RV-554 file `COTS\Hardware\RV-554_Spring_LeeSpring_<PN>.SLDPRT`.

- [ ] **Step 1: Pick the part.** First candidate: Lee Spring LC 026EE 10S (stainless, squared and ground): OD 9.53, wire 0.66, free length 28.58, rate 0.38 N/mm, solid 5.57, max load 8.72 N, 8.19 total coils (leespring.com product page). It fits the Ø10 seats. In the current 16 mm installed length it is 0.43 mm from solid at full travel, so deepen the seat: `SPRING_SEAT` 8 gives installed 18, full-travel length 8, preload 3.99 N. If preload under 4 N fails the MATLAB step, look for a stiffer neighbour on leespring.com (OD 8.5 to 9.9, rate 0.40 to 0.55, free length 24 to 34) with the built-in browser.
- [ ] **Step 2: Add a test pinning the chosen part** (`test_chosen_caster_spring`) with its datasheet numbers and the new installed length; assert `ok`, `preload_n >= 4.0`, `solid_margin >= 1.0`. Run → FAIL until the values are right, then PASS.
- [ ] **Step 3: MATLAB check.** Set `P.spring.k = 2 * rate*1e3` and `P.spring.F0 = 2 * preload` in `rv_params.m`, then run `matlab -batch "cd('hardware/RobotCAD/Simulation/MATLAB'); T = sweep_caster_spring(rv_params(), <rate>, <preload>); disp(T)"`. Expected: crosses the 15 mm threshold forward and reverse, at least 4 mm bump travel left under braking, rear caster stays on the floor.
- [ ] **Step 4: Update globals, `cots_data.py`, `p554_caster_spring`** with the chosen part.
- [ ] **Step 5: Rebuild** — `..\.venv\Scripts\python rebuild.py --dry-run` (expect RV-554, RV-308, RV-120, RV-100, masses), then `rebuild.py --skip media`. Expected: no failed steps.
- [ ] **Step 6: Verify** — `python validate.py sweeps` shows no spring-travel interference beyond the known rigid-spring pairs; `python validate.py massprops` still passes ≥ 20°.

### Task 3: Drawer snap latch

**Files:**
- Modify: `build_300_printed.py:395` (`DRAWER_TOP` margin if the opening rises), `:445-456` (`p315_skinrear` catch rib, `p316_drawerface` hook arm, lip and thumb tab)
- Test: `tests/test_mech_checks.py`

**Interfaces:**
- Consumes: `cantilever_strain` (Task 1); globals `DRAWER_Z`, `SM_T`, `BAT_H`, `SKIN_T`, `RAIL_X`, `PROFILE`.
- Produces: module constants in `build_300_printed.py`: `LATCH_T`, `LATCH_L`, `LATCH_LIP`, `LATCH_W`, and the closed-position catch face location `LATCH_CATCH_X` (mm, robot frame), for Task 5's timing check.

- [ ] **Step 1: Test the hook sizing** — `test_latch_strain`: import the constants from `build_300_printed` (guard the SolidWorks import if needed) and assert `cantilever_strain(LATCH_T, LATCH_L, LATCH_LIP + 0.3) <= 0.02` and `LATCH_LIP >= 0.8`. Run → FAIL (constants missing).
- [ ] **Step 2: Implement.** One hook, centred in y, `LATCH_W` about 20 mm wide, on top of RV-316 running forward through the opening above the tray walls; 30° lead-in ramp, square retaining face; thumb tab on top of the handle. On RV-315 (opening=True only), a catch rib on the inner face above the opening hanging down to at least 1 mm above the tray walls, its rear face at `LATCH_CATCH_X`. Raise the opening and plate top by up to 3 mm if the hook does not fit. Run the test → PASS.
- [ ] **Step 3: Rebuild** — `rebuild.py --only RV-316 --skip media`, then `--only RV-315 --skip media`.
- [ ] **Step 4: Verify** — `python validate.py sweeps`: drawer closed, 150 and 250 mm with no new interference; `python validate.py interference` at rest: none from RV-315/RV-316.

### Task 4: Floating XT60 blind mate

**Files:**
- Modify: `build_500_cots.py` + `cots_data.py`: new COTS `p542_xt60_f` (RV-542, Amass XT60-F: 8.1 × 15.5, 20.2 long, nose 7.7 long) and `p543_xt60_m` (RV-543, Amass XT60-M: 8.1 × 15.5, 20.5 long, shroud 16.0), chamfered corner per the Amass V1.2 drawing, male modelled hollow so the mated pair does not overlap.
- Modify: `build_300_printed.py`: new `p318_xt60_bracket` (bolts into the T-slot of the front MidCross, rear face x 188), `p319_xt60_carrier` (holds RV-543, funnel, slotted holes for shoulder screws), `p320_xt60_traycap` (holds RV-542 at the tray's inner end, x 125).
- Modify: `build_430_sheetmetal.py` (`p432_tray`: add `IF_End` frame at x1 = 125 and 2 holes for the cap), `build_000_master_layout.py` (new `IF_XT60` frame), `build_100_assemblies.py` (`P` entries; drawer gets the cap and RV-542; RV-100 gets bracket, carrier and RV-543 at `IF_XT60`).
- Modify: `bom_purpose.py` (RV-318 to RV-320, RV-542, RV-543), BOM HW-15 and HW-22 lines retired.
- Test: `tests/test_mech_checks.py`

**Interfaces:**
- Consumes: `capture_ok` (Task 1).
- Produces: module constants `XT60_FLOAT_Y`, `XT60_FLOAT_Z`, `XT60_FUNNEL_HALF`, `XT60_ENGAGE` (seated engagement length, mm) and the seated plug position `XT60_SEAT_X` (robot frame), for Task 5.

- [ ] **Step 1: Test** — `test_xt60_float_and_capture`: `XT60_FLOAT_Y >= 1.5`, `XT60_FLOAT_Z >= 1.0`, `capture_ok(XT60_FUNNEL_HALF, 1.5)`. Run → FAIL.
- [ ] **Step 2: Implement the parts and frames.** Mating plane about x 130 to 140; everything above z 92 (caster housing top 90) and inside y ±45. Run the test → PASS.
- [ ] **Step 3: Rebuild** — `rebuild.py --dry-run` (expect layout, tray, new parts, RV-130, RV-100, masses), then `rebuild.py --skip media`.
- [ ] **Step 4: Verify** — interference at rest: only zero-volume contact between RV-542 and RV-543; sweeps: drawer stroke clean; one extra sweep step with the drawer offset ±1.5 mm in y at the last 10 mm of travel (add to `cmd_sweeps`): the plug touches the funnel, not the carrier face.

### Task 5: Integration, LED-strip removal and docs

**Files:**
- Modify: `build_300_printed.py` (`skin_end`: drop `LightSlot` for RV-314; description "Front skin panel"), `bom.py`/BOM sources (drop HW-17)
- Modify: `hardware/RobotCAD/README.md`, `hardware/RobotCAD/Simulation/Validation_Report.md`, `hardware/Docking/RoamView_Docking_System.md`
- Test: `tests/test_mech_checks.py`

**Interfaces:**
- Consumes: `LATCH_CATCH_X`, `LATCH_L` (Task 3); `XT60_SEAT_X`, `XT60_ENGAGE` (Task 4).

- [ ] **Step 1: Timing test** — `test_latch_engages_after_seating`: the drawer position where the hook lip passes the catch is within the last 1 mm before `XT60_SEAT_X` and after the plug has `XT60_ENGAGE - 1.0` mm of engagement. Run → FAIL or PASS; fix the catch position until PASS.
- [ ] **Step 2: Remove the front-skin light slot and HW-17.** Rebuild `--only RV-314 --skip media`.
- [ ] **Step 3: Full regenerate** — `rebuild.py --skip media`; then `python validate.py interference`, `python validate.py sweeps`, `python validate.py massprops`; `bom.py`. Expected: RV-100 rebuilds with no errors, no new interference, tip angles ≥ 20°.
- [ ] **Step 4: Docs.** README part table (RV-318 to RV-320, RV-542, RV-543, new RV-554 part), validation report (spring, recommendations 1 and 4 done, MATLAB result), docking doc (charge input must block back-feed to the robot-side XT60 while the drawer is out).
- [ ] **Step 5: Refresh media** — `rebuild.py --only media` (or `presentation_views.py`) so renders show the new parts.
