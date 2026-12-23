"""Write RV-532_netlist_check.txt from a kicadsexpr netlist.
Usage: python netlist_check.py NETLIST OUT.txt"""
import sys

import letter_layout
import sexpr
from sexpr import find, findall

HEAD = ("# RV-532 rev 1.0 netlist, US Letter pages, BQ40Z80 BMS (on-board parts only; off-board modules A*, M*, 6xx "
        "are in the schematic but not the PCB)")
t = sexpr.parse(open(sys.argv[1], encoding="utf8").read())
names = {}
for lp in findall(find(t, "libparts"), "libpart"):
    pins = find(lp, "pins")
    names[find(lp, "part")[1]] = {find(p, "num")[1]: find(p, "name")[1] for p in findall(pins, "pin")} if pins else {}
part = {find(c, "ref")[1]: find(find(c, "libsource"), "part")[1] for c in findall(find(t, "components"), "comp")}
files = {v[1]: v[0] for v in letter_layout.PAGES.values()}
rows = []
for n in findall(find(t, "nets"), "net"):
    nm = find(n, "name")[1]
    if nm.startswith("unconnected"):
        continue
    if nm.startswith("/"):
        sheet, _, net = nm[1:].rpartition("/")
        nm = files.get(sheet, "RoamView.kicad_sch") + ":" + net
    nodes = [(find(d, "ref")[1], find(d, "pin")[1]) for d in findall(n, "node")]
    rows.append("%s: %s" % (nm, ", ".join("%s.%s(%s)" % (r, p, names.get(part[r], {}).get(p, "") or "~") for r, p in nodes)))
open(sys.argv[2], "w", encoding="utf8", newline="\n").write("\n".join([HEAD] + sorted(rows)) + "\n")
print(len(rows), "nets")
