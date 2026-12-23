"""Module and fuse-clip footprints for RV-532, drawn from the makers' files.

All views are from above (component side of the module up, module on the top side of RV-532).
Usage: python make_footprints.py OUT.pretty   (then: kicad-cli fp upgrade --force OUT.pretty)

Sources
- D36V50F5:  Pololu drawing/STEP reg24d (holes) + pictures 0J10742, 0J10735 (pin labels)
- #5382:     Pololu drawing/STEP rvp01a (slots) + picture 0J12958 (pin labels)
- INA260:    Adafruit-INA260-PCB "Adafruit INA260.brd" (pads, signals, outline)
- Fuse clip: Littelfuse 01000057 mounting pattern
- ESP32:     DevKitC V4 pin order; two right-hand rows for 22.86 or 25.4 mm boards
"""
import os
import sys

OUT = sys.argv[1]


def n(v):
    return ("%.4f" % v).rstrip("0").rstrip(".") if v else "0"


class FP:
    def __init__(self, name, descr, tags):
        self.name = name
        self.b = ['(footprint "%s" (version 20240108) (generator "rv532_make_footprints") (layer "F.Cu")' % name,
                  '(descr "%s")' % descr, '(tags "%s")' % tags, "(attr through_hole)"]

    def fields(self, x, yref, yval):
        for k, v, y, lay in (("Reference", "REF**", yref, "F.SilkS"), ("Value", self.name, yval, "F.Fab")):
            self.b.append('(property "%s" "%s" (at %s %s 0) (layer "%s") (effects (font (size 1 1) (thickness 0.15))))'
                          % (k, v, n(x), n(y), lay))

    def pad(self, num, x, y, size, drill, shape="circle"):
        d = "oval %s %s" % (n(drill[0]), n(drill[1])) if isinstance(drill, tuple) else n(drill)
        w, h = size if isinstance(size, tuple) else (size, size)
        self.b.append('(pad "%s" thru_hole %s (at %s %s) (size %s %s) (drill %s) (layers "*.Cu" "*.Mask"))'
                      % (num, shape, n(x), n(y), n(w), n(h), d))

    def hole(self, x, y, d):
        self.b.append('(pad "" np_thru_hole circle (at %s %s) (size %s %s) (drill %s) (layers "*.Cu" "*.Mask"))'
                      % (n(x), n(y), n(d), n(d), n(d)))

    def rect(self, x0, y0, x1, y1, layer, w):
        self.b.append('(fp_rect (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (fill none) (layer "%s"))'
                      % (n(x0), n(y0), n(x1), n(y1), w, layer))

    def outline(self, x0, y0, x1, y1, court=0.5):
        self.rect(x0, y0, x1, y1, "F.Fab", 0.1)
        self.rect(x0 - 0.12, y0 - 0.12, x1 + 0.12, y1 + 0.12, "F.SilkS", 0.12)
        self.rect(x0 - court, y0 - court, x1 + court, y1 + court, "F.CrtYd", 0.05)

    def text(self, s, x, y, layer="F.SilkS", size=0.8, rot=0):
        self.b.append('(fp_text user "%s" (at %s %s %d) (layer "%s") (effects (font (size %s %s) (thickness %s))))'
                      % (s, n(x), n(y), rot, layer, size, size, n(size * 0.15)))

    def save(self):
        open(os.path.join(OUT, self.name + ".kicad_mod"), "w", encoding="utf8", newline="\n").write(
            "\n  ".join(self.b) + "\n)\n")


P = 2.54

# Pololu D36V50F5: 25.4 x 25.4 mm. Pin 1 = EN (edge row). Odd pads edge row, even pads inner row.
f = FP("Pololu_D36V50Fx_2x06", "Pololu D36V50Fx regulator (reg24d), 25.4 x 25.4 mm, 2x6 2.54 mm. Pad 1 EN, 2 PG, "
       "3-4 VRP, 5-6 VIN, 7-10 GND, 11-12 VOUT. Parts 1.8 mm high under the module: use a socket or spacers",
       "Pololu 4091 D36V50F5")
for c in range(6):
    for r in range(2):
        num = 2 * c + r + 1
        f.pad(num, -c * P, -r * P, 1.75, 1.05, "rect" if num == 1 else "circle")
for c, s in enumerate(("PG", "VRP", "VIN", "GND", "GND", "VOUT")):
    f.text(s, -c * P, -3.75 - 0.42 * len(s), rot=90)
f.text("EN", 1.95, 0.2, size=0.7)
for x, y in ((-16.891, -0.889), (4.191, -0.889), (4.191, -21.971)):
    f.hole(x, y, 2.2)
f.outline(-19.05, -24.13, 6.35, 1.27)
f.fields(-6.35, -25.4, 2.8)
f.text("Pololu D36V50F5", -6.35, -13)
f.save()

# Pololu #5382: 12.7 x 7.62 mm, four plated slots. Origin = module centre.
f = FP("Pololu_5380-5383_RVP01A", "Pololu 10A/12A reverse voltage protector (rvp01a), 12.7 x 7.62 mm, 4 slots. "
       "Pad 1 VIN, 2 GND, 3 VOUT, 4 GND. Bottom side is flat", "Pololu 5382 ideal diode")
for num, x, y, s in ((1, -5.08, -1.905, "IN"), (2, -5.08, 1.905, "GND"), (3, 5.08, -1.905, "OUT"), (4, 5.08, 1.905, "GND")):
    f.pad(num, x, y, (2.0, 3.2), (1.15, 2.42), "rect" if num == 1 else "oval")
    f.text(s, -2.6 if x < 0 else 2.6, y)
f.outline(-6.35, -3.81, 6.35, 3.81)
f.fields(0, -5.1, 5.1)
f.save()

# Adafruit 4226 INA260: 22.86 x 22.86 mm. Pad numbers = schematic pins (1 V+, 2 V- appear twice).
f = FP("Adafruit_4226_INA260", "Adafruit INA260 breakout 4226, 22.86 x 22.86 mm. 1x8 header VCC GND SCL SDA ALERT VBUS "
       "VIN+ VIN- plus two 5.08 mm terminal holes that carry the current (fit wire posts)", "Adafruit 4226 INA260")
for i, (num, s) in enumerate(((3, "VCC"), (4, "GND"), (5, "SCL"), (6, "SDA"), (7, "ALR"), (8, "VB"), (1, "V+"), (2, "V-"))):
    f.pad(num, i * P, 0, 1.75, 1.05, "rect" if i == 0 else "circle")
    f.text(s, i * P, -1.9)
f.pad(1, 6.35, -16.51, 2.8, 1.4)
f.pad(2, 11.43, -16.51, 2.8, 1.4)
f.text("VIN+", 6.35, -14.3)
f.text("VIN-", 11.43, -14.3)
f.hole(0, -17.78, 2.7)
f.hole(17.78, -17.78, 2.7)
f.outline(-2.54, -20.32, 20.32, 2.54)
f.fields(8.89, -21.6, 4)
f.text("Adafruit INA260", 8.89, -8)
f.save()

# Littelfuse 01000057 clips: two clips per ATO fuse, each with two legs.
f = FP("Fuse_ATO_2xClip_Littelfuse_01000057", "ATO/ATC blade fuse in two Littelfuse 01000057 PCB clips (order 2 per fuse, "
       "15 A). Mounting pattern 5.1 / 4.25 / 5.1 mm, holes 2.45 mm", "ATO blade fuse clip Littelfuse")
for num, x in ((1, 0), (1, 5.1), (2, 9.35), (2, 14.45)):
    f.pad(num, x, 0, 3.4, 2.45, "rect" if x == 0 else "circle")
f.outline(-2.4, -2.75, 16.85, 2.75)
f.fields(7.225, -4.1, 4.1)
f.save()

# 38-pin ESP32 dev board, soldered or socketed. Right row twice: 22.86 mm and 25.4 mm from the left row.
f = FP("ESP32_DevKit38_P22.86_or_25.4", "38-pin ESP32 dev board, DevKitC V4 pin order. Left row 1-19 (3V3 to 5V), right row "
       "20-38 (GND to CLK) drilled twice: use the row your board reaches, leave the other empty. Antenna end at top",
       "ESP32 DevKitC 38 pin")
for i in range(19):
    y = i * P
    f.pad(1 + i, 0, y, 1.7, 1.0, "rect" if i == 0 else "circle")
    f.pad(20 + i, 22.86, y, 1.7, 1.0)
    f.pad(20 + i, 25.4, y, 1.7, 1.0)
f.outline(-2.5, -5, 27.9, 49.5)
f.text("ANTENNA END", 11.43, -3.6)
f.text("USB END", 11.43, 48.2)
f.text("use ONE right row", 11.43, 20)
f.text("3V3", 2.2, 0)
f.text("5V", 2.0, 45.72)
f.text("GND", 20.6, 0)
f.fields(11.43, -6.3, 50.8)
f.save()
print("5 footprints written")
