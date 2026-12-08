"""Geometry checks for the caster springs, the drawer latch and the XT60 funnel (mech_checks.py)."""
from mech_checks import capture_ok, cantilever_strain, spring_state


def test_spring_state_current_part():           # reference case: the earlier Lee Spring LC 032E 05 S
    s = spring_state(1.751, 19.05, 4.7, 23.34, 16.0, 10.0)
    assert round(s["preload_n"], 1) == 5.3
    assert round(s["force_full_n"], 1) == 22.9
    assert round(s["solid_margin"], 1) == 1.3
    assert s["ok"]


def test_spring_state_too_close_to_solid():     # LC 026EE 10S left in the current 16 mm seat
    s = spring_state(0.38, 28.58, 5.57, 8.72, 16.0, 10.0)
    assert s["solid_margin"] < 1.0
    assert not s["ok"]


def test_cantilever_strain():
    assert abs(cantilever_strain(2.0, 16.0, 1.5) - 0.01758) < 1e-4


def test_capture():
    assert capture_ok(2.0, 1.5)
    assert not capture_ok(1.8, 1.5)


def test_chosen_caster_spring():
    """The globals describe Lee Spring LC 026EE 10S (leespring.com: OD 9.53, wire 0.66, free 28.58, 0.38 N/mm,
    solid 5.57, 8.72 N at solid) and seat it so it keeps >= 4 N preload and >= 1 mm to solid at full travel."""
    from cots_data import RV554_SPRING
    from globals_file import read_globals
    G = read_globals()
    assert (G["SPRING_OD"], G["SPRING_WIRE"], G["SPRING_FL"], G["SPRING_SOLID"], G["SPRING_K"]) == \
        (9.53, 0.66, 28.58, 5.57, 0.38)
    s = spring_state(G["SPRING_K"], G["SPRING_FL"], G["SPRING_SOLID"], RV554_SPRING["max_load_n"],
                     G["SPRING_L"], G["SPRING_L"] - G["SPRING_SEAT"])
    assert G["SPRING_L"] - G["SPRING_SEAT"] == 10.0          # carriage travel unchanged
    assert s["ok"] and s["preload_n"] >= 4.0 and s["solid_margin"] >= 1.0
    assert G["SPRING_SEAT"] <= 7.5                            # leaves >= 2 mm roof in the 9.5 mm housing top


def test_latch_hook_sizing():
    """The drawer hook bends under the catch rib by its engagement (+0.3 mm margin) at <= 2 % strain in PETG,
    and engages at least 0.8 mm."""
    import build_300_printed as b
    engage = b.LATCH_LIP - b.LATCH_CLEAR
    assert engage >= 0.8
    assert cantilever_strain(b.LATCH_T, b.LATCH_L, engage + 0.3) <= 0.02


def test_latch_catch_clears_tray():
    """The catch rib hangs behind the rear skin but above the tray walls and the battery over the whole stroke."""
    import build_300_printed as b
    from globals_file import read_globals
    G = read_globals()
    rib_bottom = G["DRAWER_Z"] + b.LATCH_ARM_TOP + b.LATCH_CLEAR
    assert rib_bottom - (G["DRAWER_Z"] + b.TRAY_WALL) >= 1.0
    assert rib_bottom - (G["DRAWER_Z"] + G["SM_T"] + G["BAT_H"]) >= 1.0


def test_drawer_face_clears_opening_at_side_play():
    """The drawer can sit anywhere in its side play between the guides (guide wall at y 65, tray walls at
    62 + SM_T); the face plate must still clear the rear-skin opening by 0.25 mm."""
    import build_300_printed as b
    from globals_file import read_globals
    G = read_globals()
    play = 65.0 - (62.0 + G["SM_T"])
    assert b.OPENING_HALF_W - b.FACE_HALF_W >= play + 0.25


def test_xt60_float_and_capture():
    """The robot-side carrier floats at least +-1.5 mm in y and +-1 mm in z, and the sleeve mouth catches the
    drawer's +-1.5 mm side play plus the carrier sitting anywhere in its float, with 0.5 mm to spare."""
    import build_300_printed as b
    assert b.XT60_FLOAT_Y >= 1.5 and b.XT60_FLOAT_Z >= 1.0
    assert capture_ok(b.XT60_FUNNEL_HALF_Y, 1.5 + b.XT60_FLOAT_Y)
    assert capture_ok(b.XT60_FUNNEL_HALF_Z, b.XT60_FLOAT_Z)


def test_xt60_clear_of_caster():
    """Everything at the drawer's inner end stays above the front caster housing (top at z 90.5) with 1 mm spare,
    even with the carrier at the bottom of its float, and the sleeve stays above the tray floor."""
    import build_300_printed as b
    from globals_file import read_globals
    G = read_globals()
    lowest = b.XT60_AXIS_Z - max(b.XT60_NOSE[1], b.XT60_FLANGE[1]) / 2 - b.XT60_FLOAT_Z
    assert lowest >= 91.5
    floor = G["DRAWER_Z"] + G["SM_T"]
    assert b.XT60_AXIS_Z - b.XT60_SLEEVE_MOUTH[1] / 2 >= floor + 0.5


def test_latch_engages_after_seating():
    """Closing the drawer, the hook lip clears the catch rib only in the last 1 mm before the XT60 bottoms, when
    the plug is already at least XT60_ENGAGE - 1 mm in; the cap never stops the drawer before the XT60 does."""
    import build_300_printed as b
    from globals_file import read_globals
    G = read_globals()
    lip_rear_shut = -(G["RAIL_X"] + G["PROFILE"] / 2) + b.LATCH_LIP_X[0]
    gap_at_click = lip_rear_shut - b.LATCH_CATCH_X
    assert 0.0 < gap_at_click <= 1.0
    assert b.XT60_ENGAGE - gap_at_click >= b.XT60_ENGAGE - 1.0
    nose_front_shut = 144.0 - 25.0                       # carrier nose front, robot x (RV-318 face, RV-319 nose)
    cap_block_front = 125.0 + b.XT60_SLEEVE_X[0]
    assert nose_front_shut - cap_block_front > 0.0      # nose stops short of the cap block
    assert abs((b.XT60_SEAT_X - b.XT60_ENGAGE) - nose_front_shut) < 1e-6   # male mouth meets the female shoulder
