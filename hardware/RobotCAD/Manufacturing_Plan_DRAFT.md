# RoamView manufacturing plan (DRAFT v1, December 5, 2026)

This is a first draft, written to show the shape of the plan. Numbers come from the BOMs (`Drawings/RV-100_BOM.csv`, `Drawings/RV-600_BOM.csv`), the export folders and the assembly guide. Anything marked TBD is not in the CAD or the BOM yet and needs a decision, a quote or a measurement. No prices or lead times have been invented.

Scope: one robot (RV-100) and one dock (RV-600). Deadline: mechanical assembly finished by January 31, 2027 (the request said 2026, which has already passed, so 2027 is assumed). Version 1 reflects the power enclosure (RV-321, RV-322, RV-155), the regenerated BOMs and the December 5 exports.

## 1. What has to be made

| | Robot RV-100 | Dock RV-600 |
|---|---|---|
| 3D printed parts | 22 part numbers, 27 pieces (includes RV-321 and RV-322) | 4 part numbers, 5 pieces (RV-606 is a laminated paper tag) |
| Printed mass (CAD estimate) | about 1.36 kg, of which 0.16 kg is TPU | about 0.28 kg |
| Laser cut and bent sheet metal | 6 part numbers, 9 pieces: 7 pieces of 5052-H32 and 2 brass C260 charge pads | 2 pieces (5052-H32) |
| 2020 extrusion | frame about 4.9 m and tower about 1 m, from the 0.46 kg/m mass figure | none |
| Bought components | 18 part numbers, 27 pieces | 2 part numbers, 6 pieces, plus the charger |
| Fasteners and small hardware | 220 pieces, an estimate | 30 pieces, an estimate |
| Still to design | RV-532 power board (the electrical engineer designs it; its enclosure is done) | RV-612 pole boards, dock controller, magnet sensor, LEDs |

Finished robot mass from the CAD: 8.09 kg (BOM total 8.086 kg). Dock: 1.29 kg.

## 2. Before anything is sent to be made

These are blockers. Each one takes minutes, but skipping it wastes a print or a metal order.

1. Exports are current as of December 5: the printed-part STLs and sheet-metal DXFs are dated 12:47 to 12:49, RV-321 and RV-322 at 15:33, and RV-606 has an STL. Re-export anything the CAD changes after that, and check the file dates again before sending files out.
2. Delete or ignore `Exports/STEP/RV-554_Spring_LeeSpring_LC032E05S.step`. It is the old spring. The part in the BOM is the Lee Spring LC 026EE 10S.
3. Add the compute tray, driver mount and power enclosure (4 x M4) holes to the floor pan RV-431, or drill them at assembly. The enclosure uses 4 x M4 holes, with the screws going down from inside the box and the nuts underneath. The assembly guide says the pan model has none, so the laser file would cut a pan that the electronics cannot bolt to.
4. Measure the real XT60 connectors before printing RV-318, 319 and 320. The funnel and carrier sizes come from Amass's drawing, with 8 mm engagement assumed.
5. Measure the four interfaces the guide lists as approximate: the display hole pattern (RV-552), the ToF board (RV-513), the LiDAR holes (RV-512) and the ESP32 board holes (RV-522). They affect printed parts RV-304, 311 and 303.
6. Get the fabricator's inside bend radius for 3 mm 5052-H32. The motor bracket (RV-434) is modelled at R1.5 and clears the gearbox by 1.1 mm, so anything up to about R2.5 still works.
7. The MATLAB threshold sweep (December 5) shows the new 0.38 N/mm front spring crosses the 15 mm threshold forward and in reverse, so the spring stands. Re-run the FEA cross-check once the final STEP exports and masses are regenerated.
8. The written assembly guide (`Drawings/Assembly_Guide/RV-100_Assembly_Guide.md` and PDF) is dated December 2, before the latch, XT60 and power enclosure changes. Regenerate it with the docs target of `rebuild.py` before using it on the bench. The build sequence in section 8 follows its 16 steps.

## 3. 3D printed parts

Proposed defaults, to be confirmed against what printer you actually have: PETG for everything except the bumper, 0.2 mm layers, 3 perimeters, 20 % gyroid infill, and 4 perimeters with 40 % infill for parts that take screws or loads. The bumper is TPU 95A with 2 mm walls and 15 % gyroid, as modelled.

| Part | Qty | Size mm (x, y, z) | Mass g | Notes |
|---|---|---|---|---|
| RV-301 Head | 1 | 210 x 125 x 122 | 310 | Heat-set inserts for the bezel and tower posts |
| RV-302 HeadBezel | 1 | 210 x 125 x 3 | 90 | Print flat |
| RV-303 OAK_Wedge | 1 | 97 x 30 x 9 | 14 | M3 inserts |
| RV-304 LidarPedestal | 1 | 58 x 53 x 58 | 44 | M2.5 inserts, LiDAR holes unmeasured |
| RV-305 Bumper | 1 | 324 x 90 x 15 | 163 | TPU, needs a bed over 324 mm or a split |
| RV-306 ChargePadHolder | 1 | 64 x 76 x 16 | 51 | Magnet pocket, glue the N52 bar in |
| RV-307 CliffSensorMount | 4 | 46 x 23 x 13 | 5 each | |
| RV-308 FrontCasterHousing | 1 | 60 x 20 x 77 | 31 | Spring seat 7.5 mm, strong orientation matters |
| RV-309 FrontCasterCarriage | 1 | 48 x 6 x 44 | 6 | Slides on the guide pins, check fit |
| RV-310 RearCasterRiser | 1 | 60 x 24 x 77 | 73 | M4 inserts and a captive M8 nut |
| RV-311 ComputeTray | 1 | 180 x 9 x 66 | 26 | M4 inserts |
| RV-312 DriverMount | 1 | 56 x 8 x 56 | 7 | M3 inserts |
| RV-313 SkinSide | 2 | 2 x 142 x 416 | 95 each | 416 mm long, needs a large bed or a split |
| RV-314 SkinFront | 1 | 300 x 142 x 2 | 97 | Wider than a 256 mm bed |
| RV-315 SkinRear | 1 | 300 x 142 x 2 | 84 | Includes the latch catch rib |
| RV-316 DrawerFace | 1 | 130 x 50 x 14 | 22 | Carries the snap hook. Print so the layers run along the hook arm, never across it |
| RV-317 BumperSwitchBracket | 2 | 18 x 20 x 10 | 1 each | |
| RV-318 XT60Bracket | 1 | 50 x 27 x 64 | 12 | After measuring the real connectors (section 2, item 4) |
| RV-319 XT60Carrier | 1 | 44 x 20 x 25 | 3 | After measuring the real connectors; floats on two shoulder screws |
| RV-320 XT60TrayCap | 1 | 28 x 18 x 38 | 6 | After measuring the real connectors (section 2, item 4) |
| RV-321 PowerEnclosureBase | 1 | 95 x 120 x 37 | 77 | PETG. Print open side up. 4 M3 heat-set inserts in the standoffs. Bolts to the floor pan with 4 M4 screws and nyloc nuts, no inserts |
| RV-322 PowerEnclosureLid | 1 | 95 x 120 x about 19 | 35 | PETG. 3 mm plate with four 16 mm snap hooks. Print plate down, hooks up, with 3 or more perimeters. The hooks bend across layers, so test the first print |
| RV-602 DockHousing | 1 | 80 x 127 x 53 | 212 | Dock |
| RV-603 PoleCarrier | 2 | 30 x 28 x 37 | 18 each | Dock, spring loaded pole |
| RV-605 DockBackCover | 1 | 80 x 127 x 6 | 21 | Dock |
| RV-606 AprilTag | 1 | 150 x 150 | 8 | Matte print, laminate, glue to RV-604 |

### Printer requirement

One printer is enough if it meets all of these:
- Bed of at least 420 x 150 mm usable, for the five large pieces (side skins 416 x 142, front and rear skins 300 x 142, bumper 324 x 90). A 420 x 420 mm class machine is the practical choice. The two 416 mm side skins leave only a few millimetres of margin on a 420 mm bed, so a 450 mm bed is safer.
- Build height of at least 125 mm, for the head shell RV-301 (122 mm tall).
- Heated bed to 80 degrees C or more, for PETG. An enclosure is not needed.
- A direct drive extruder for the TPU 95A bumper, or a printer that is known to print TPU 95A reliably. This part can be printed alone later, or sent to a bureau.
- 0.4 mm nozzle, 0.2 mm layers (the defaults above).

Every other printed part fits a 220 x 220 mm bed. The largest of them is RV-301 and RV-302 at 210 x 125 mm. If the only printer available is that size, the plan needs a second source for the five large pieces: a print bureau with a 420 mm bed, a friend or lab machine, or a split design.

Fallback if no large printer is found: cut each side skin into two pieces of about 210 mm, each of the front and rear skins into two of 150 mm, and split the bumper. This needs CAD changes (joints, alignment tabs, glue or screw seams) and a rebuild, and TPU seams are hard to make strong. Do not choose it unless a large printer is not available by the first week of the schedule (section 11).

Print time is an estimate from typical rates of 25 to 40 g per hour at 0.2 mm: about 1.6 kg across the robot and dock is roughly 50 to 70 hours on one printer, plus failed prints and reprints. Allow for two printers or for printing only at night and on weekends.

Findings from the sizes:
- Five robot parts are wider than a typical 256 mm printer bed: the two side skins (416 mm), the front and rear skins (300 mm) and the bumper (324 mm). See the printer requirement above.
- Filament: the CAD masses total about 1.64 kg for the robot and dock, of which 0.16 kg is TPU. These are estimates, so buy about 2 kg of PETG and a 0.5 kg TPU spool.
- First prints should be the fit parts, in this order: RV-316 with RV-315 (hook and rib), RV-318 to 320 (after measuring), RV-308 and 309 (spring fit). Print these before the large skins.

## 4. Laser cut and bent sheet metal

All 5052-H32, one job to one shop if possible. Flat blank sizes are from the DXFs.

| Part | Thickness | Qty | Flat blank mm | Process | Notes |
|---|---|---|---|---|---|
| RV-430 DeckPlate | 2.0 | 1 | 420 x 340 | Laser cut | 357 holes, the 20 mm M4 interconnect grid |
| RV-431 FloorPan | 1.5 | 1 | 416 x 300 | Laser cut, bend | Needs tray and driver holes first (section 2, item 3) |
| RV-432 BatteryDrawerTray | 1.5 | 1 | 333 x 209 | Laser cut, bend (U) | |
| RV-433 DrawerGuide | 1.5 | 2 | 38 x 416 | Laser cut, bend (L) | Used left and right |
| RV-434 MotorBracket | 3.0 | 2 | 42 x 96 | Laser cut, bend (L) | Confirm inside bend radius |
| RV-601 DockBasePlate | 3.0 | 1 | 136 x 300 | Laser cut | Dock |
| RV-604 TagUpright | 2.0 | 1 | 220 x 574 | Laser cut, bend | Dock |
| RV-435 ChargePad | 1.0 brass C260 | 2 | 85 x 34 | Laser or shear, bend | Different material, may need a second supplier |

The 2 mm parts (deck and tag upright) can share one sheet, and the 1.5 mm parts another. Ask the shop to quote all three thicknesses and the brass as one order, with the DXFs and the STEP files together so they can check the bends against the model.

## 5. Aluminium extrusion (2020)

RV-410 chassis frame and RV-420 sensor tower. The CAD has no cut list yet: the weldment drawings are meant to carry one, but the PDFs in `Drawings/PDF/` do not show one. TBD: generate the cut list from the SolidWorks weldment (member lengths, count, and which ends are tapped or drilled), then order 2020 profile cut to length, with:
- 24 inside corner brackets and T-nuts (HW-04)
- about 90 M4 x 8 screws with slot 6 T-nuts (HW-05), many of which are loaded into the slots before the frame is closed
- the tower on its foot plates, from the same extrusion

Tower plates are 6061, per the BOM. TBD: confirm whether those are cut by the same sheet-metal shop.

## 6. Bought components

Prices and stock are not recorded in the BOM. TBD for every row.

| Group | Part | Vendor and part number | Qty |
|---|---|---|---|
| Drive | RV-501 gearmotor 37D 70:1 with encoder | Pololu 4754 | 2 |
| Drive | RV-502 hub | goBILDA 1309-0016-0006 | 2 |
| Drive | RV-503 wheel, Wasteland 144 x 52 | goBILDA / ServoCity 3616-0014-0144 | 2 |
| Drive | RV-504 caster | goBILDA 3621-0001-0001 | 2 |
| Drive | RV-554 caster spring | Lee Spring LC 026EE 10S | 2 |
| Sensing | RV-511 depth camera | Luxonis OAK-D-PRO-W | 1 |
| Sensing | RV-514 Y adapter | Luxonis OAK-Y-ADAPTER | 1 |
| Sensing | RV-512 LiDAR | LDROBOT STL-19P | 1 |
| Sensing | RV-513 ToF sensor | Adafruit 5396 | 4 |
| Sensing | RV-553 bumper switch | Omron D2F-01L-D via Aratas | 2 |
| Compute | RV-521 Pi 5 with active cooler | Raspberry Pi SC1112 and SC1148 | 1 |
| Compute | RV-522 ESP32 board | ProtoSupplies ESP32-S 38 pin expansion board | 1 |
| Compute | RV-552 touchscreen | Raspberry Pi SC1635 | 1 |
| Power | RV-541 battery 3S2P 5200 mAh | Only Batteries, Best Buy 14772851 | 1 |
| Power | RV-542 and RV-543 XT60 pair | Amass XT60-F and XT60-M | 1 each |
| Power | RV-551 emergency stop | Excel Cell ECS-22RE1RM2Q-020Q | 1 |
| Power | RV-531 motor driver | DFRobot DFR0601 | 1 |
| Power | RV-532 power board | TBD, a 60 g board-only placeholder in the BOM, designed by the electrical engineer | 1 |
| Dock | RV-611 pogo pin | Mill-Max 0845-0-15-20-52-14-11-0 | 4 |
| Dock | RV-613 pole spring | Lee Spring LP 018E 06 S316 | 2 |
| Dock | charger | Mascot 3546135000 | 1 |
| Dock | RV-612 pole boards | PCB fabrication, 2 pieces, FR4 1.6 mm, 2 oz copper | 2 |

Items to watch:
- The Omron D2F-01L-D was quoted at 26 weeks at Digi-Key earlier in the project. Confirm the Aratas stock before relying on it.
- Anything shipped from outside Canada needs duty and delivery time added.
- Order a hardware kit with spare screws, inserts and T-nuts. The BOM hardware counts are estimates and the guide notes that several screw groups are missing from them (the M2.5, M3 and M4 screws into inserts, the tray screws through the pan, the LiDAR screws).
- Power enclosure hardware (RV-155): 4 of the 14 M3 heat-set inserts (HW-02), 4 M3x6 screws for the board (HW-28), 4 M4x10 button-head screws and 4 M4 nyloc nuts (HW-27). The board outline and interface for the electrical engineer are in `Drawings/RV-532_PowerBoard_Interface.md` and `Drawings/RV-532_PowerBoard_Outline.dxf`.
- Parts to buy in the BOM text but still unspecified: the dock magnet sensor, the two dock LEDs and the dock controller board (DH-10 to DH-12).

## 7. Boards

- RV-532 power board: the CAD part is a board-only placeholder, and the electrical engineer designs the board (KiCad project in `hardware/KiCAD`). It sits in the printed RV-321 and RV-322 enclosure in the RV-155 PowerBay module. The robot cannot be powered from the battery until the board exists, so it is on the critical path. TBD: board status, fabrication house and turnaround.
- RV-612 dock pole boards: 22 x 20 mm, two pieces, with pogo-pin pads at 12 mm centre spacing.
- Dock controller: TBD in the electronics design.

## 8. Build sequence

The robot follows the 16 steps in `Drawings/Assembly_Guide/RV-100_Assembly_Guide.md`. Grouped into phases:

| Phase | Steps in the guide | Needs |
|---|---|---|
| A. Prepare parts | Before you start | Printed parts, heat-set inserts melted in, XT60 soldered to the battery leads |
| B. Chassis | 1 Frame, 2 Floor pan | Frame cut to length, RV-431 |
| C. Electronics bay | 3 Bay, 4 Casters | Pi, ESP32, driver, RV-308 to 311, and the power board in its RV-321 and RV-322 enclosure (RV-155 PowerBay) |
| D. Drive | 5 Drive module on the bench, 6 Drive modules, 10 Wheels | Motors, brackets, hubs, wheels |
| E. Drawer | 7 Guides, 8 Battery drawer | RV-432, 433, 316, 318 to 320, XT60 pair, battery |
| F. Skins and sensors | 9 Skins, 11 Cliff sensors, 12 Bumper switches, 13 Bumper and charge pads | Skins, bumper, ToF boards, D2F switches, brass pads |
| G. Head and deck | 14 Head, 15 Deck lid, 16 Close the lid | Display, camera, LiDAR, E-stop, RV-430 |

The dock is built separately: print the housing, carriers and cover, mount the pole boards and pins, cut the base plate and upright, fit the charger, then fix the AprilTag to the upright.

## 9. Checks during the build

| When | Check | Pass |
|---|---|---|
| First print of RV-316 and RV-315 | Hook clicks over the rib, releases with a firm pull | About 14 N plus the XT60 friction, no cracking after 20 cycles |
| After the XT60 parts | Female on the battery side mates with the male on the robot | Hook clicks only after the XT60 is fully seated |
| Front caster fitted | Carriage moves freely on the guide pins | 10 mm travel, springs return it |
| Drawer in the guides | Slides the full stroke | No rubbing on the rear skin opening at either side |
| Frame squared | Diagonals equal | Deck, pan and skins line up |
| Bumper fitted | Float of 4 mm and the switches trip | Both D2F switches click before the stop |
| Power enclosure | Lid snaps onto RV-321 and releases | Hooks click, no cracking after 20 cycles, board seated on the four standoffs |
| Docked | Pins land on the pads | About 0.36 N per pin, within the 8 mm fore and aft window in the validation report |
| Whole robot | Mass and centre of mass | Close to 8.09 kg with the centre of mass near the axle, drawer tilt over 20 degrees |

## 10. Risks

- Printer size: five large parts do not fit a normal bed (section 3).
- Power board not designed: the robot cannot run without it (section 7).
- Soft front spring: MATLAB confirms the 15 mm threshold is crossed, but the physical spring has not been tested on the built robot. Normal braking is capped at 0.5 m/s squared in the Nav2 settings, which do not exist yet. The cap protects the rear caster margin, not the springs.
- Estimated hardware counts and unmeasured interfaces (section 2, items 4 and 5).
- The RV-322 lid hooks print plate down and bend across the layers, so they are the weakest printed feature. Test the first print and use 3 or more perimeters.
- The docking check still shows one known interference, a 0.3 cubic mm lip on the caster. It is cosmetic in the CAD but confirm on the real dock.
- Nothing from this work is committed. On December 5 the dock sources vanished from the folder and were restored from the OneDrive recycle bin, so commit or copy the sources before relying on them.
- Long lead items: the pending D2F quote, the Pi 5 and display stock, PCB turnaround.

## 11. Schedule to January 31, 2027

Today is December 5, 2026, so there are 57 days, about 8 weeks. All dates are proposed targets worked back from the deadline. Supplier lead times are not in the project files and must be confirmed before any date is trusted: sheet-metal shop turnaround, Digi-Key, Pololu, goBILDA and Luxonis delivery, and the Pi 5 and display stock. The electronics (power board, firmware) are not part of the mechanical deadline, so the power enclosure is fitted with the placeholder board.

| Week | Dates | Goal |
|---|---|---|
| 1 | Dec 7 to Dec 13 | Clear the blockers in section 2: re-check exports, drop the old spring STEP, add the RV-431 holes, regenerate the assembly guide, measure the XT60 connectors, display, ToF, LiDAR and ESP32 holes, ask the shop for its bend radius. Fix the printer for the five large pieces. Send the sheet-metal quote request. Order every bought part, starting with the long lead items |
| 2 | Dec 14 to Dec 20 | Print the first articles: RV-316 with RV-315, RV-318 to 320, RV-308 and 309, RV-321 and 322. Fit check them against the real parts and fix any CAD error found. Place the sheet-metal order and the extrusion order once the cut list exists |
| 3 | Dec 21 to Dec 27 | Print the rest of the robot parts, including the large skins and the bumper. Receive the first bought parts and inspect them |
| 4 | Dec 28 to Jan 3 | Print the dock parts and reprint failures. Receive sheet metal and extrusion if the shop is on schedule. Start phase A: inserts melted in, XT60 soldered |
| 5 | Jan 4 to Jan 10 | Phases B to C: frame, floor pan, electronics bay, casters, power enclosure |
| 6 | Jan 11 to Jan 17 | Phases D to E: drive modules, wheels, battery drawer and latch |
| 7 | Jan 18 to Jan 24 | Phases F to G: skins, sensors, bumper, charge pads, head, deck. Build the dock |
| 8 | Jan 25 to Jan 31 | Checks in section 9, mass and centre of mass, fixes and the buffer. Mechanical assembly complete by Sunday, January 31 |

The two things most likely to break this schedule are the sheet-metal and extrusion lead times (the frame cannot start until they arrive) and a late decision on the large printer. Order the sheet metal and extrusion as early as the blockers allow, and treat week 2 as the last week in which they can be ordered.

## 12. Questions to settle

Answered:
- Printer: the requirement is in section 3 (420 x 150 mm bed or larger for the five large pieces, 125 mm height, heated bed, direct drive for TPU).
- Deadline: mechanical assembly by January 31, 2027.
- Scope: one robot and one dock, assumed.

Still open:
1. Which printer or printers do you have access to, and does any of them meet the requirement? If not, the week 1 decision is a print bureau or the split design.
2. Is there a sheet-metal shop chosen, or should the plan include a comparison of quotes?
3. Confirm one robot is the target.
4. Is there a budget? If so, I can add prices and a cost total once quotes are in.
