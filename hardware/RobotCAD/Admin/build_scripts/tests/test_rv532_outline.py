"""The DXF board outline handed to the electrical team matches RV532_BOARD."""
from cots_data import RV532_BOARD as B


def test_outline_dxf(tmp_path):
    import rv532_outline
    p = tmp_path / "o.dxf"
    rv532_outline.write(str(p))
    ents = rv532_outline.read_entities(str(p))
    holes = [e for e in ents if e["type"] == "CIRCLE" and e["layer"] == "HOLES"]
    assert len(holes) == 4
    assert {(round(abs(e["x"]), 2), round(abs(e["y"]), 2), round(e["r"] * 2, 2)) for e in holes} == \
        {(B["holes_x"] / 2, B["holes_y"] / 2, B["hole_d"])}
    keep = [e for e in ents if e["type"] == "CIRCLE" and e["layer"] == "KEEPOUT"]
    assert len(keep) == 4 and all(abs(e["r"] - B["keepout_r"]) < 1e-9 for e in keep)
    edge = [e for e in ents if e["type"] == "LINE" and e["layer"] == "OUTLINE"]
    xs = {round(v, 3) for e in edge for v in (e["x"], e["x2"])}
    ys = {round(v, 3) for e in edge for v in (e["y"], e["y2"])}
    assert len(edge) == 4 and xs == {-B["max_x"] / 2, B["max_x"] / 2} and ys == {-B["max_y"] / 2, B["max_y"] / 2}
