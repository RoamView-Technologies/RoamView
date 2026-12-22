import pytest

import fea
from hand_calcs import structural

HC = structural(8.06, -2.1, 147.2)


def test_bracket_load_from_hand_calcs():
    c = fea.case_inputs("bracket", HC)
    assert c["load_n"] == pytest.approx(77.6, abs=0.1)
    assert c["moment_nmm"] == pytest.approx(77.6 * 7.5, abs=1)


def test_housing_and_guide_loads_from_hand_calcs():
    assert fea.case_inputs("housing", HC)["load_n"] == pytest.approx(HC["housing_load_n"])
    assert fea.case_inputs("guide", HC)["load_n"] == pytest.approx(5.8, abs=0.05)


def test_compare_text_not_stale():
    b = fea.case_inputs("bracket", HC)["compare"]
    assert "40.0" in b and "43.5" not in b
    gd = fea.case_inputs("guide", HC)["compare"]
    assert f"{HC['guide_sigma']:.1f}" in gd and "11.7" not in gd


def test_no_literal_loads_left():
    src = open(fea.__file__, encoding="utf-8").read()
    for stale in ("84.4", "633", "43.5-56.9", "11.7 MPa", "8.67", "42.2", "0.280 + 0.290"):
        assert stale not in src, stale
