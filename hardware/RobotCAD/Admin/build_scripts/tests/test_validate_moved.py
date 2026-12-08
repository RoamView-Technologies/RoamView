"""validate.moved(): placing a free copy of a moving part for the collision sweeps."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from validate import moved  # noqa: E402

I = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0.01, 0.02, 0.03, 1.0, 0, 0, 0]


def test_dy_moves_along_ros_y_which_is_model_x():
    T = moved(I, dy=1.5)
    assert abs(T[9] - (0.01 + 0.0015)) < 1e-12
    assert T[10] == 0.02 and T[11] == 0.03


def test_dx_and_dy_combine():
    T = moved(I, dx=-10, dy=-1.5)
    assert abs(T[9] - (0.01 - 0.0015)) < 1e-12
    assert abs(T[11] - (0.03 - 0.010)) < 1e-12


def test_sweep_groups_default_all_and_subset():
    from validate import SWEEP_GROUPS, sweep_groups
    assert sweep_groups([]) == list(SWEEP_GROUPS)
    assert sweep_groups(["drawer"]) == ["drawer"]
    assert sweep_groups(["casterR", "drawer"]) == ["drawer", "casterR"]      # always run in the fixed order
    import pytest
    with pytest.raises(SystemExit):
        sweep_groups(["wheels"])
