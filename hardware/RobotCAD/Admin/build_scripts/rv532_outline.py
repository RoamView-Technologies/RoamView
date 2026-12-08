"""RV-532 power board outline for the electrical team, as an R12 DXF to import into KiCad (Edge.Cuts + a user layer).

Board coordinates, mm, origin at the board centre: x toward the robot front (the enclosure's front harness notch),
y toward the robot's left. Layers: OUTLINE (largest allowed board), HOLES (4 x M3 mounting holes), KEEPOUT (no
copper or parts inside these circles). Values come from RV532_BOARD in cots_data.py.

    python rv532_outline.py            writes Drawings/RV-532_PowerBoard_Outline.dxf
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cots_data import RV532_BOARD as B  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Drawings", "RV-532_PowerBoard_Outline.dxf")


def entities():
    hx, hy = B["max_x"] / 2, B["max_y"] / 2
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    out = [dict(type="LINE", layer="OUTLINE", x=a[0], y=a[1], x2=b[0], y2=b[1])
           for a, b in zip(corners, corners[1:] + corners[:1])]
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = sx * B["holes_x"] / 2, sy * B["holes_y"] / 2
            out.append(dict(type="CIRCLE", layer="HOLES", x=x, y=y, r=B["hole_d"] / 2))
            out.append(dict(type="CIRCLE", layer="KEEPOUT", x=x, y=y, r=B["keepout_r"]))
    return out


def write(path=OUT):
    lines = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
             "0", "SECTION", "2", "ENTITIES"]
    for e in entities():
        lines += ["0", e["type"], "8", e["layer"], "10", f"{e['x']:.4f}", "20", f"{e['y']:.4f}", "30", "0.0"]
        if e["type"] == "LINE":
            lines += ["11", f"{e['x2']:.4f}", "21", f"{e['y2']:.4f}", "31", "0.0"]
        else:
            lines += ["40", f"{e['r']:.4f}"]
    lines += ["0", "ENDSEC", "0", "EOF"]
    with open(path, "w", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")
    return path


def read_entities(path):
    """Minimal reader for the entities this module writes (used by the test)."""
    tok = [t.strip() for t in open(path).read().splitlines()]
    pairs = list(zip(tok[0::2], tok[1::2]))
    ents, cur = [], None
    keys = {"8": "layer", "10": "x", "20": "y", "11": "x2", "21": "y2", "40": "r"}
    for code, val in pairs:
        if code == "0":
            if cur:
                ents.append(cur)
            cur = {"type": val} if val in ("LINE", "CIRCLE") else None
        elif cur is not None and code in keys:
            cur[keys[code]] = val if code == "8" else float(val)
    return ents


if __name__ == "__main__":
    print("wrote", write())
