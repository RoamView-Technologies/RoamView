# RoamView charging dock: mechanical design

This document defines how RoamView docks and the mechanical parts on both sides: what the robot carries, what the dock is made of, how the robot approaches, how it meets the contacts, and how charging starts. The charging electronics (the dock's switching board, the magnet sensor and the robot's charge input) are a separate piece of work that follows; this document only fixes the space, the wiring paths and the numbers that work will need.

Everything here is driven by the globals in `RobotCAD/Admin/RV_globals.txt` and built by scripts, like the rest of the robot. The dock parts are RV-601 to RV-613, the dock assembly is `RV-600_ChargingDock.SLDASM`, and `RV-190_DockingCheck.SLDASM` shows the robot sitting on it. The old reference dock RV-001 is retired.

## Requirements

The hardware verification plan sets the targets the dock is designed to:

| Item | Target |
|---|---|
| Lateral error the dock must accept | ±10 mm |
| Heading (yaw) error the dock must accept | ±5° |
| Approach speed | at most 0.1 m/s |
| Success rate | at least 90 % |
| Demo | robot starts on the dock and returns to it on its own |

The lateral and yaw targets are read the strict way: yaw is taken about the robot's centre (`base_footprint`), not about its nose. Five degrees of yaw at the robot's centre moves the nose about 20 mm sideways, so the contacts have to accept close to 30 mm of sideways error. The design meets that.

The charger is a Mascot 3546135000: a UL listed Li-ion charger for 3 cells, 12.6 V and 2.2 A, constant current then constant voltage, 90 to 264 VAC. It charges the 5.2 Ah pack in about 3 hours.

## How it works

The robot drives nose first into the dock. Two brass pads on its nose, plus on top and minus below, meet two sprung contact carriers in the dock. Each carrier has two spring pins with rolling ball tips. The dock's front face is the hard stop, and the robot's bumper is what touches it, so if the robot drives too far its bump switches stop it. A bar magnet behind the robot's pads tells the dock the robot is there. Until the dock senses it, the dock's contacts stay switched off.

![Dock concept, side section and robot front](dock_concept.png)

| The robot docked (RV-190) | The dock seen from the robot (RV-600) |
|---|---|
| ![RV-190 docked](RV-190_docked.png) | ![RV-600 from the robot side](RV-600_robot_side.png) |
| ![RV-190 side view](RV-190_side.png) | ![RV-600 front view](RV-600_front.png) |

### On the robot

The pads sit on RV-306, a printed PETG bracket bolted through the front skin into the frame's MidCross T-slot with two M4 screws. It passes through a window in the floating bumper (RV-305), which clears it by 5 mm at each side and 2 mm top and bottom. Because the bracket is fixed to the frame, the dock's push goes into the frame, never into the bumper, and the bump switches stay quiet in a normal dock.

The two pads (RV-435, used twice) are 1 mm C260 brass, 66 mm wide and 34 mm tall. Each is a U that wraps the bracket's sides and is held by one M3 low-head screw in each side flange, so the face the pins run on is clean from edge to edge. The positive pad is centred 19 mm above `CONTACT_Z` (85 mm off the floor) and the negative pad 19 mm below, with a 4 mm gap between them. The pad faces sit 2 mm behind the bumper's front face (`CONTACT_X` = 227 mm), so a person brushing past touches the bumper first.

A 30 × 10 × 5 mm N52 bar magnet (HW-14) is glued into a pocket behind the pad gap. Brass is not magnetic, so the field passes through. A bar rather than a disc keeps the magnet sensed when the robot stops off centre.

Each pad's wire is soldered to its back, passes through the bracket and drops through a slot in the front skin between the bottom ring and the MidCross into the bay.

### The dock

| Part | What it is | Material |
|---|---|---|
| RV-601 base plate | 3 mm plate, 136 × 300 mm, front edge under the housing face | 5052-H32 aluminium |
| RV-602 housing | holds the two pole chambers, the magnet sensor pocket, the electronics bay and two LED windows; its front face is the bumper stop | PETG, printed |
| RV-603 pole carrier (x2) | sliding block, 26 × 24 mm nose in a 4 mm lip, 30 × 28 mm guide block in the chamber, 20 mm of travel | PETG, printed |
| RV-604 tag upright | 2 mm L bracket, 220 mm wide, 517 mm tall, foot bolted to the plate | 5052-H32 aluminium |
| RV-605 back cover | closes the chambers and the bay, seats the springs, passes the wires and the charger lead | PETG, printed |
| RV-606 AprilTag | tag36h11 id 0, 150 mm black square, matte laminated print on the upright | print |
| RV-611 contact pin (x4) | Mill-Max 0845-0-15-20-52-14-11-0 Omniball, SMT, 10.4 A: a d3.97 ball in a d4.37 barrel, 9.76 mm tall free and 8.23 mm at full stroke. Modelled from Mill-Max's own SOLIDWORKS file | brass, gold plated |
| RV-612 pole PCB (x2) | 22 × 20 mm FR4 carrying two pins 12 mm apart, one above the other | FR4 |
| RV-613 pole spring (x2) | Lee Spring LP 018E 06 S316 (Lite Pressure, stock part): OD 9.14 mm, wire 0.46 mm, free length 31.75 mm, 0.069 N/mm, solid at 5.16 mm, 1.84 N maximum load | 316 stainless |

The dock's origin is the robot's `base_footprint` when docked, so every dock dimension reads directly against the robot's globals. The base plate must be screwed down or held with VHB pads (DH-07): the robot pushes on the dock every time it docks.

The housing is 80 mm wide on purpose. A narrow face means that under yaw the bumper corner reaches the housing later, which keeps the fore-aft window open.

## Approach, contact and charge start

1. Return to the dock. When the battery is low, or the mission ends, Nav2 drives the robot on the saved map to a staging pose 0.7 m in front of the dock, facing it.
2. Final approach. The OAK-D Pro W reads the AprilTag. At the staging pose the 150 mm tag covers about 50 pixels, enough for a steady pose. The robot creeps in on the tag pose at no more than 0.1 m/s, steering the nose onto the dock's centreline.
3. First contact. About 6 mm before the nominal docked position, the ball tips of the pins touch the pads. The pins compress first, then the carriers start to move back against their springs. Because both poles sit on the centreline, a sideways error is only a slide along the pad, and yaw does not load one pole before the other.
4. Seated. Once each pin presses on its pad with at least 0.3 N (about 2 mm before nominal) the robot is seated. The magnet is then within about 18 mm of the dock's sensor.
5. Power on. The dock senses the magnet, waits about half a second and switches 12.6 V onto the pins. The robot sees charge current on its charge input and stops driving. That current, not the robot's pose, is what tells the robot it has docked.
6. Over-travel. If the robot keeps going, its bumper reaches the housing face 10 mm past nominal. After about 2 mm more the bump switches trip, and at that same point the pads, which sit 2 mm behind the bumper face, meet the housing's plastic face: that is the rigid stop, 12 mm past nominal. The carriers still have travel left there and the pins are short of full stroke, so nothing in the contact path bottoms out.
7. Undock. The robot reverses slowly (0.05 m/s or less). As it backs off, the magnet moves away from the sensor and the dock switches the contacts off while the pins are still on the pads, so the contacts never break under current. The carriers follow the robot until they reach their front stop, and only then do the pins leave the pads.

At the nominal docked position each carrier is about 5 mm into its travel and each pin presses on its pad with about 0.36 N. The carrier's guide block sets the spring's preload: 0.38 N per pole with the carrier on its front stop, so the carriers sit firmly forward when no robot is there.

## Tolerances

`build_scripts/dock_tolerance.py` checks the stack-up from the globals and writes `Simulation/Docking/dock_tolerance.txt` (copied here as `dock_tolerance.txt`, since Simulation is not in git). Current result: PASS.

| Check | Result |
|---|---|
| Sideways, worst case (dy ±10 mm and yaw ±5° about the robot centre) | pin lands 29.9 mm off centre on a pad whose flat face runs to ±31 mm: 1.1 mm to spare |
| Vertical, with ±3 mm of height error | 6 mm from the ball's edge to the pad edge; 4 mm gap between poles |
| Fore-aft window, seated to bumper stop | 11.6 mm straight on, 8.1 mm at the worst yaw and offset corner |
| Carrier travel used at the rigid stop | 16.2 of 20 mm |
| Pin stroke used at the rigid stop | 0.83 of 1.53 mm |
| Spring force per pole | 0.38 N on the front stop, 0.71 N docked, 1.76 N at the end of travel (rated 1.84 N); spring 6.2 mm long there, 1 mm above solid |
| Magnet to sensor gap | 14.5 mm nominal, 17.9 mm at the first seated point, 2.5 mm at the rigid stop; up to 30 mm off centre in the strict worst case |
| Front cliff sensors | rays end on the base plate or the upright foot, at most 13 mm above the floor: a step up, never a drop |

The CAD checks agree. `validate.py dock` finds no interference between the dock and the robot's nose (frame, front skin, bumper, pad module, bump switches, front cliff sensors, front caster) in the docked position. The one overlap it reports, 0.3 mm³ between the front caster carriage and the caster's vendor model, was there before this work. `fov_check.py` sees all of the 150 mm tag from the OAK when docked, 252 to 289 mm away and well inside the mono camera's field of view, and the four cliff sensors stay unblocked. The robot's minimum static tip angle is 28.6° with the drawer fully out.

The dock weighs 1.28 kg as modelled, 0.68 kg of it the aluminium upright. The robot's pad bracket and pads add about 0.1 kg to its nose.

![Fore-aft docking window](dock_tolerance.png)

## Building the dock

1. Melt the inserts into the housing: four M4 in the floor, four M3 in the back.
2. Solder two pins to each pole PCB, one above the other, and an 18 AWG lead to the pad in the middle. Seat each PCB in its carrier's front pocket and run the lead back through the carrier's centre hole.
3. Slide each carrier into its chamber from the back, nose first through the lip. Slip a spring over each carrier's rear pilot and thread the lead through it.
4. Pass the leads through the back cover's pilot holes, fit the cover over the spring ends and screw it on with four M3. The carriers should spring forward onto the lip.
5. Screw the housing to the base plate from below with four countersunk M4, and bolt the tag upright's foot on with four M4 and nyloc nuts.
6. Stick the laminated tag on the upright, centred, black square 400 mm up.
7. Fix the base plate to the floor with screws or VHB pads where the robot can drive straight in, with at least 0.7 m clear in front.

## Notes for the electronics design

The mechanical side leaves these numbers and spaces for the electronics:

- Dock bay: 68 × 42 mm and 49 mm deep, under the pole chambers, reached through the back cover. Two 5.2 mm LED windows in the front wall, a 10 mm grommet hole in the back cover for the charger lead.
- Magnet sensor pocket: 12 × 5 mm on the centreline between the chambers, behind 1.5 mm of PETG, facing the robot's magnet. The sensor must turn on at a gap of 18 mm or less and off above that with some hysteresis, across up to 30 mm of sideways offset in the worst case. A Hall sensor with an adjustable threshold suits that better than a reed switch.
- Pole wires: 18 AWG silicone from each pole PCB through the centre of its carrier and spring, out of the back cover and back into the bay through a 6 mm grommet.
- Robot side: the pad wires reach the bay through the front-skin slot; the charge input (fuse, reverse block, current sense) is to be designed.
- Back-feed: the battery now plugs in through a blind-mate XT60 at the front of the drawer (RV-187), with the female on the battery and the male pins on the robot. With the drawer out and the robot on the dock, nothing may drive those exposed male pins, so the charge input's reverse block must sit between the pads and the robot bus, and the bus must not be powered from the dock when no battery is present.
- Known risk: if the robot keeps drawing power while docked, the charger may never see the current drop it needs to finish, and it will hold the pack at 12.6 V. The robot should drop to a low-power state on the dock.

## Open items

- The pole spring is Lee Spring's catalogue part LP 018E 06 S316. If it is swapped for another, change `SPR_*` in `build_600_dock.py` and rerun `dock_tolerance.py`; the build refuses a spring that would go solid or past its rated load inside the carrier travel.
- The AprilTag grew from 80 mm to 150 mm (`DOCK_TAG_SIZE`) so it reads well from the staging pose; the Gazebo dock (200 mm tag, 250 mm up) still needs to be matched to the CAD (150 mm, 400 mm up) when the docking software is set up.
- The older explainer `RoamView_Docking_System.mp4` in `Simulation/Docking` shows the earlier underbody concept and the 4S pack; `RV-600_Docking_Presentation.mp4` replaces it.

## Verifying it

On the bench: place the robot by hand at the corners of the tolerance box (±10 mm, ±5°), push it in at 0.1 m/s and confirm both poles seat, then measure contact resistance per pole. For the success rate, run 20 docking attempts from the staging pose with random offsets within ±0.1 m and ±10°, record the final pose from the tag and whether charging started; pass at 18 or more. Log approach speed from odometry during each run.

## Files

| What | Where |
|---|---|
| Dock parts | `RobotCAD/Dock/`, built by `build_scripts/build_600_dock.py` |
| Robot pad bracket, bumper window, front skin holes | `build_scripts/build_300_printed.py` (RV-306, RV-305, RV-314) |
| Pads | `build_scripts/build_430_sheetmetal.py` (RV-435) |
| Assemblies | `RV-185_ChargePads`, `RV-620_PoleContact`, `RV-600_ChargingDock`, `RV-190_DockingCheck` |
| Globals | `PAD_*`, `CONTACT_X/Z/DZ`, `DOCK_NOM`, `DOCK_TRAVEL`, `DOCK_OVER`, `DOCK_TAG_*` |
| Tolerance check | `build_scripts/dock_tolerance.py` |
| Interference check | `python validate.py dock`, result in `Simulation/Docking/dock_interference.txt` |
| Drawings | `Drawings/` and `Drawings/PDF/`: RV-305, RV-306, RV-314, RV-435, RV-601 to RV-605 |
| Dock BOM | `Drawings/RV-600_BOM.csv` and `.xlsx` (`python bom.py 600`) |
| Presentation video | `build_scripts/dock_video.py` writes `Simulation/Docking/RV-600_Docking_Presentation.mp4` |
