import glob
import os
import re
import subprocess
import sys

import pytest

import rv_sw

BUILD = os.path.dirname(os.path.abspath(rv_sw.__file__))
# modules other scripts or rebuild.py import; plain command-line tools (verify_*, export_views,
# update_from_globals) are only ever run as scripts
IMPORTED = ["asm", "cots", "cots_data", "bom", "bom_purpose", "bom_xlsx", "build_000_master_layout", "build_100_assemblies",
            "build_300_printed", "build_400_weldments", "build_430_sheetmetal", "build_500_cots", "build_600_dock",
            "dock_tolerance", "drawings", "export_all", "export_fov_stl", "export_urdf", "hand_calcs", "set_masses",
            "validate", "bay_video", "fea", "assembly_guide"]


def test_no_dispatch_outside_rv_sw():
    bad = []
    for p in glob.glob(os.path.join(BUILD, "*.py")) + glob.glob(os.path.join(BUILD, "rvbuild", "*.py")):
        if os.path.basename(p) in ("rv_sw.py", "sw_session.py"):
            continue
        for i, line in enumerate(open(p, encoding="utf-8"), 1):
            if re.search(r"\bDispatch(Ex)?\(", line):
                bad.append(f"{os.path.basename(p)}:{i}")
    assert bad == []


def src(name):
    return open(os.path.join(BUILD, name), encoding="utf-8").read()


def test_one_globals_parser():
    owners = [os.path.basename(p) for p in glob.glob(os.path.join(BUILD, "*.py"))
              if re.search(r"^def read_globals\(", open(p, encoding="utf-8").read(), re.M)]
    assert owners == ["globals_file.py"]           # rv_sw and the offline tools import it


def test_motor_constants_single_source():
    import hand_calcs
    from cots_data import RV501_MOTOR
    assert hand_calcs.T_STALL == pytest.approx(RV501_MOTOR["stall_nm"])
    assert hand_calcs.IS == RV501_MOTOR["stall_a"]
    assert "0.98, 2.45, 2.65" not in src("drive_video.py")
    assert "27 * 0.0981" not in src("hand_calcs.py")


def test_spring_max_load_single_source():
    from cots_data import RV554_SPRING
    assert "8.72" not in src("hand_calcs.py") and "8.72" not in src("build_500_cots.py")
    assert RV554_SPRING["max_load_n"] == 8.72          # Lee Spring LC 026EE 10S, load at solid


def test_masses_from_cad_mass_table(tmp_path):
    import hand_calcs
    assert "0.310 + 0.090" not in src("hand_calcs.py") and "0.280" not in src("hand_calcs.py")
    p = tmp_path / "mass_table.csv"
    p.write_text("PartNo,Name,Source,Volume_cm3,Mass_g,Basis,Saved\nRV-301,Head,PRINT,1,309.9,x,True\n"
                 "RV-432,BatteryDrawerTray,SHEET,1,279.8,x,True\n")
    assert hand_calcs.load_part_masses(str(p)) == {"RV-301": 0.3099, "RV-432": 0.2798}


def test_drive_video_reads_cad_mass_properties():
    s = src("drive_video.py")
    for stale in ("MASS = 8.67", "[-2.0, 0.1, 145.9]", "IZZ = 0.2145", "N_WHEEL = 41.9", "TIP_ANGLE = 33.2"):
        assert stale not in s, stale


def test_min_tip_angle_parses_validate_report(tmp_path):
    import hand_calcs
    p = tmp_path / "mass_com_tipover.txt"
    p.write_text("  [drawer closed] COM x = -1.3 mm\n      minimum tip angle 33.1 deg  (PASS >= 20 deg)\n"
                 "  [drawer out 150 mm] COM x = -12.3 mm\n      minimum tip angle 29.0 deg  (PASS >= 20 deg)\n")
    assert hand_calcs.min_tip_angle(str(p)) == 33.1


def test_fea_and_fov_use_globals():
    assert "198" not in src("fea.py") and ">= 188" not in src("fea.py")
    assert "79.5" not in src("fov_check.py") and "72.0)" not in src("fov_check.py")


@pytest.mark.parametrize("mod", IMPORTED)
def test_scripts_import_without_side_effects(mod):
    code = ("import sys; sys.path.insert(0, r'%s'); import rv_sw\n"
            "def boom(*a, **k):\n    raise SystemExit('app() called on import')\n"
            "rv_sw.app = boom\nimport %s\nprint('clean')") % (BUILD, mod)
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=BUILD)
    assert r.stdout.strip().endswith("clean"), r.stdout + r.stderr
