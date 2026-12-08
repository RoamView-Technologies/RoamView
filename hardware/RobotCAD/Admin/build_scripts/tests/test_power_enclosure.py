"""Power-board enclosure RV-321 (base) + RV-322 (lid) around the electrical team's RV-532 board."""
from globals_file import read_globals
from mech_checks import cantilever_strain

G = read_globals()


def test_enclosure_fills_the_reserved_volume_exactly():
    """Outer box = the PCB_L x PCB_W x PCB_H envelope at IF_Power, already clear in the interference checks."""
    import build_300_printed as b
    assert b.ENC_BASE_H + b.ENC_LID == G["PCB_H"]
    assert b.ENC_INNER == (G["PCB_L"] - 2 * b.ENC_WALL, G["PCB_W"] - 2 * b.ENC_WALL)


def test_neighbours_clear():
    """2 mm to the compute tray behind, 10 mm under the battery drawer, 5 mm to the motor-driver mounts."""
    x_rear = G["PCB_X"] - G["PCB_L"] / 2
    assert x_rear - (G["COMPUTE_X"] + G["COMPUTE_L"] / 2) >= 2.0
    assert G["DRAWER_Z"] - (G["PAN_TOP"] + G["PCB_H"]) >= 10.0
    assert (G["DRV_Y"] - 56 / 2) - G["PCB_W"] / 2 >= 5.0           # RV-312 plate is 56 x 56


def test_board_fits_inside_with_its_keep_ins():
    """The largest allowed board, its parts above and below, and the M3 pattern 4 mm in from its edges."""
    from cots_data import RV532_BOARD as B
    import build_300_printed as b
    ix, iy = b.ENC_INNER
    assert B["max_x"] + 2 * 2.5 <= ix and B["max_y"] + 2 * 2.5 <= iy
    assert B["max_x"] / 2 - B["holes_x"] / 2 >= 4.0 and B["max_y"] / 2 - B["holes_y"] / 2 >= 4.0
    assert b.STANDOFF_H - B["bottom_max"] >= 1.5
    top_of_parts = b.ENC_FLOOR + b.STANDOFF_H + B["t"] + B["top_max"]
    assert b.ENC_BASE_H - top_of_parts >= 2.0                        # air gap under the lid


def test_floor_screws_clear_board_and_walls():
    """The 4 M4 screw heads (d 7) sit in the strips past the board's short edges, clear of board and walls."""
    from cots_data import RV532_BOARD as B
    import build_300_printed as b
    for x, y in b.ENC_FLOOR_SCREWS:
        assert abs(y) - 3.5 - B["max_y"] / 2 >= 0.5
        assert b.ENC_INNER[1] / 2 - (abs(y) + 3.5) >= 0.0
        assert abs(x) + 3.5 <= b.ENC_INNER[0] / 2


def test_lid_hooks():
    """The lid prints plate-down, so its hooks stand along z and bend across the layer lines. Printed PETG is about
    2/3 as strong across layers (SY_PETG_Z 30 vs 45 MPa in hand_calcs), so the hooks stay at <= 1.2 % strain
    (2/3 of the 2 % used for the in-plane drawer latch) when bent by their engagement + 0.3 mm, and engage >= 0.6 mm.
    The base windows they click into stay clear of the side-wall vents."""
    import build_300_printed as b
    assert b.LID_HOOK_LIP >= 0.6
    assert cantilever_strain(b.LID_HOOK_T, b.LID_HOOK_L, b.LID_HOOK_LIP + 0.3) <= 0.012
    window_bottom = b.ENC_BASE_H - b.LID_HOOK_L - 0.5
    assert window_bottom - (b.ENC_FLOOR + 12) >= 2.0                 # side vents run z 5..15 in the base


def test_cable_notches_stay_above_the_board():
    """Harness notches are open at the top of the base walls and end above the board top surface."""
    from cots_data import RV532_BOARD as B
    import build_300_printed as b
    board_top = b.ENC_FLOOR + b.STANDOFF_H + B["t"]
    for w, d in (b.NOTCH_FRONT, b.NOTCH_REAR):
        assert b.ENC_BASE_H - d > board_top
        assert w <= b.ENC_INNER[1] - 20
