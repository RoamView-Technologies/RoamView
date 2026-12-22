import subprocess
import sys

import pytest

import hand_calcs
from cots_data import RV541_PACK
from hand_calcs import drivetrain, load_massprops, structural


def test_pack_data_is_the_3s_battery():
    assert RV541_PACK["cells_s"] == 3
    assert RV541_PACK["v_max"] == 12.6 and RV541_PACK["i_max_a"] == 7.0


def test_load_massprops_reads_csv(tmp_path):
    p = tmp_path / "mass_inertia.csv"
    p.write_text("quantity,value,unit\nmass,8.0870,kg\ncom_x,-1.34,mm\ncom_y,0.05,mm\ncom_z,147.23,mm\n")
    assert load_massprops(str(p)) == (8.087, -1.34, 147.23)


def test_structural_matches_last_report():
    s = structural(8.06, -2.1, 147.2)
    assert s["bracket_load_n"] == pytest.approx(77.6, abs=0.1)
    assert s["bracket_sigma"] == pytest.approx(40.0, abs=0.1)
    assert s["bracket_fs"] == pytest.approx(4.8, abs=0.05)
    assert s["bracket_sigma_worst"] == pytest.approx(52.4, abs=0.1)
    assert s["housing_sigma"] == pytest.approx(1.2, abs=0.05)
    assert s["guide_load_n"] == pytest.approx(5.8, abs=0.05)
    assert s["guide_sigma"] == pytest.approx(5.7, abs=0.05)
    assert s["guide_defl_mm"] == pytest.approx(0.08, abs=0.005)


def test_braking_unloads_rear_caster_before_springs_compress():
    """Braking moves load off the rigid rear caster first (moment balance about the axle); the front springs only
    compress once the rear caster is fully unloaded. MATLAB (rv_dynamics.slx, 8.06 kg) has the rear caster at
    0.1 N and the carriage 0.7 mm in at 1 m/s^2."""
    s = structural(8.06, -2.3, 147.5)
    assert s["brake_rear_lift_a"] == pytest.approx(1.0, abs=0.1)      # MATLAB: 1.0
    assert s["brake_spring_bottom_a"] > 1.5
    assert s["spring_travel_left_nav_mm"] == pytest.approx(10.0)       # Nav2 cap 0.5 m/s^2: springs untouched
    assert s["spring_travel_left_estop_mm"] == pytest.approx(9.3, abs=1.0)  # 1 m/s^2: rear just unloads (MATLAB dip 0.7 mm)
    text = "\n".join(s["lines"])
    assert "rides rigid" not in text and "FLAG" not in text
    assert "rear caster unloads" in text


def test_no_4s_anywhere():
    text = "\n".join(drivetrain(8.06, -2.1, 147.2)["lines"])
    assert "4S" not in text and "16.8" not in text
    assert "3S" in text


def test_pack_current_check_present():
    d = drivetrain(8.06, -2.1, 147.2)
    text = "\n".join(d["lines"])
    assert "7.0 A pack limit" in text
    assert d["peak_current_a"] > 7.0 and d["pack_ok"] is False
    assert "CHECK" in text


def test_cli_without_args_uses_cad_mass(tmp_path, monkeypatch):
    out = subprocess.run([sys.executable, hand_calcs.__file__], capture_output=True, text=True,
                         cwd=str(tmp_path)).stdout
    assert "mass from CAD mass properties" in out


def test_cli_with_args_still_works():
    out = subprocess.run([sys.executable, hand_calcs.__file__, "8.06", "-2.1", "147.2"], capture_output=True,
                         text=True).stdout
    assert "mass from the command line" in out
    assert "sigma = 40.0 MPa" in out
