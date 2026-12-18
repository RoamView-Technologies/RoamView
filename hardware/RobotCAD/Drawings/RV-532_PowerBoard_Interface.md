# RV-532 power board: mechanical interface

This note is for whoever designs the power board. The mechanical side fixes only the space the board lives in. The circuit, the parts and the connectors are yours to choose.

The board sits in a printed enclosure (RV-321 base and RV-322 snap lid, module RV-155) on the floor pan, under the battery drawer, between the compute tray behind it and the motor drivers on either side. The enclosure is 95 × 120 × 40 mm outside and 90 × 115 mm inside.

## Board outline and holes

Import `RV-532_PowerBoard_Outline.dxf` (same folder) into KiCad. Put the OUTLINE layer on Edge.Cuts and keep the other two layers as a user layer for reference. Units are millimetres, with the origin at the board centre, x toward the front of the robot and y toward its left.

| Item | Value |
|---|---|
| Largest board | 84 × 98 mm (x × y), 1.6 mm thick. A smaller board is fine as long as the holes stay where they are. |
| Mounting holes | 4 × 3.2 mm for M3, on a 76 × 90 mm rectangle centred on the board (4 mm in from each edge) |
| Keep-out | no copper and no parts within 3.5 mm of each hole centre; the standoff and the screw head sit there |
| Parts above the board | up to 25 mm tall; that leaves 2.4 mm of air under the lid |
| Parts below the board | up to 3 mm; the board sits on 5 mm standoffs |
| Mass estimate used in the CAD | 60 g |

The board screws down with 4 × M3 × 6 screws into brass heat-set inserts in the standoffs.

## Where the wires leave

The base has two notches open at the top of its walls, so a finished harness drops in before the lid goes on. Each notch has a pair of cable-tie slots in the wall just below it for strain relief.

| Wall | Opening | Height above the board's top surface | Meant for |
|---|---|---|---|
| Front (+x) | 40 mm wide, centred | 13.4 mm up to the lid | battery XT60 lead, dock charge input, both motor drivers |
| Rear (−x) | 30 mm wide, centred | 17.4 mm up to the lid | Raspberry Pi and ESP32 power, E-stop loop, signals |

Placing the matching connectors along the front and rear edges of the board keeps the wire runs short. The battery connector sits about 60 mm ahead of the enclosure and 30 mm above the lid, the motor drivers about 40 mm out from each side wall, and the E-stop on the deck behind the enclosure to the right.

## Cooling and access

Vent slots run across the lid over the board, and four more sit low in each side wall, so air rises through the board by natural convection. Nothing forces air through the box. If a part needs more cooling than that, raise it with the mechanical side early, because the enclosure height is fixed by the battery drawer 16.5 mm above the lid.

The lid clips on with four snap hooks and pulls off by hand once the battery drawer is out. The base bolts to the floor pan with 4 × M4 screws in the strips past the board's two short edges. The board comes out on its own, by its four M3 screws, while the base stays in the robot.

## Source of these numbers

The values live in `RV532_BOARD` in `Admin/build_scripts/cots_data.py`, and `rv532_outline.py` writes the DXF from them. The enclosure tests in `tests/test_power_enclosure.py` check that the largest board, its parts and the screws all fit. If any of these change, the DXF and the CAD change with them.
