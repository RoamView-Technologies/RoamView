# RoamView validation report

Result: all checks pass. The MATLAB dynamics model (December 5, 2026) shows the new front springs getting over a 15 mm threshold both ways, which the previous springs could not (recommendation 1). Seven recommendations are at the end. To re-run a check, see `HOW_TO_RUN_SIMULATIONS.md`.

## Tools and limits
- SolidWorks 2026 runs interference detection, collision sweeps and mass properties through the API.
- This install has only the SimulationXpress engine (no full Simulation API) and no Motion add-in.
- Substitutes:
  - Closed-form checks (`build_scripts/hand_calcs.py`) with conservative inputs. Every number is printed with its inputs.
  - A 3D FEA of the three most loaded parts (`build_scripts/fea.py`).
  - A ray-traced sensor sight-line check (`build_scripts/fov_check.py`).

## Pass criteria
| Check | Criterion |
|---|---|
| Static tip-over | ≥ 20° in every direction, drawer closed and open |
| Strength | FS ≥ 3 aluminium/steel, FS ≥ 2 printed PETG |
| Clearance | no interference at rest; no collision through the drawer stroke, caster swivel (360°) and spring travel (10 mm) |
| Drivetrain | ≤ continuous motor torque for normal driving; ≤ instantaneous limit for thresholds |
| Cliff sensors | floor spot far enough ahead of the casters to stop before a drop |
| Docking | pins land on the pads across ±10 mm and ±5°; nothing in the contact path bottoms out before the hard stop; no interference between the dock and the robot |

## 1. Masses (`MassProps/mass_table.csv`)
| Source | Basis |
|---|---|
| Bought parts | datasheet masses; battery 290 g from the seller listing |
| 2020 frame and tower | 0.46 kg/m plus hardware allowance |
| Sheet metal | 5052 at 2.68 g/cm³ |
| PETG prints | 1.15 g/cm³ for shells and skins, 0.70 for infilled blocks |
| TPU bumper | 0.60 g/cm³ (2 mm walls, 15 % gyroid) |

Robot total: 8.09 kg. Centre of mass: x −2.2, y 0.1, z 147.3 mm (ROS, floor under the axle). The total includes the vendor Y-adapter (5 g), the Excel Cell E-stop (60 g, estimated), two goBILDA casters (105 g each), two Omron D2F bumper switches, two Lee Spring caster springs, the two XT60 connectors with their printed mount, and the power bay (December 5, 2026): the printed enclosure base and lid (77 g and 35 g) and a 60 g estimate for the power board, which the electrical team designs.

## 2. Interference at rest (`Interference/rest_interference.txt`)
No interferences that matter. The check runs in two passes (RV-100 with the tower hidden, then RV-140 alone) because a single full pass with the vendor STEP bodies crashes SolidWorks. Of the 21 hits, 19 are 0.0 mm³ face contacts. Five are drawer face/tray, bracket/gearbox face (×2), drawer face/guide and front skin/guide. Ten are between the Y-adapter's own bodies in the vendor STEP, and four between the bodies of the vendor wheel model, which appeared after the December 4 part rebuild. None involve the power bay (RV-321, RV-322, RV-532). The last two are 0.3 mm³ each, at the carriage and the rear riser. In the vendor caster model, a 0.07 mm lip at the root of the stud sits just proud of the hex face.

## 3. Collision sweeps (`Interference/collision_sweeps.txt`), 34 positions
| Motion | Positions | Result |
|---|---|---|
| Battery drawer stroke, passing under the E-stop contact block and over the power enclosure lid | 0 / 100 / 200 / 333 mm | CLEAR |
| Drawer pushed home at its ±1.5 mm side play | 10, 4 and 0 mm out | expected contacts only (below) |
| Front caster swivel, spring at rest | 0–315° every 45° | CLEAR |
| Front caster swivel, spring +10 mm | 0–315° every 45° | CLEAR |
| Rear caster swivel | 0–315° every 45° | CLEAR |

With the drawer at the edge of its side play, the sweep model holds the robot's XT60 carrier (RV-319) rigid at its centre, so the funnel on the tray cap (RV-320) and the female connector overlap it. On the robot the carrier floats 1.5 mm and follows. In the last 10 mm the latch hook (RV-316), also rigid here, rides over its catch rib on the rear skin, which it does by bending. Nothing else is touched, and shut at full side play the face clears the rear-skin opening, which was widened to ±67 mm for this.

The two RV-554 springs are modelled rigid at their 17.5 mm installed length. At +10 mm the lifted carriage overlaps them by design, so those pairs are ignored. Section 5 checks their compression instead. The sensor tower and the two drive modules are hidden during the sweeps. They sit out of reach of these parts, the tower above the deck and the wheels more than 60 mm to the sides, and their vendor STEP bodies make the passes heavy. Full runs crashed SolidWorks twice on December 5, 2026, so the sweeps now run in three groups (drawer, front caster, rear caster), each in a fresh session.

## 4. Static tip-over (`MassProps/mass_com_tipover.txt`)
The support polygon is the two wheel contacts plus both caster contacts, with each caster's trail turned inward (worst case).

| Case | COM x | Min tip angle | Result |
|---|---|---|---|
| Drawer closed | −2.2 mm | 32.9° | PASS |
| Drawer out 150 mm | −13.4 mm | 30.2° | PASS |
| Drawer out 250 mm | −20.9 mm | 28.3° | PASS |

Forward tip under braking would need 0.76 g, so even an emergency stop at 1 m/s² (0.1 g) is safe. Normal Nav2 braking is capped at 0.5 m/s² (recommendation 1).

## 5. Structural hand checks (`FEA/hand_calcs_structural.txt`), 2 g bump unless noted
| Item | Stress | FS | Result |
|---|---|---|---|
| Motor bracket leg (3 mm 5052), worst-case pivot at bolt line | 56.9 MPa | 3.4 | PASS |
| Motor bracket leg, pivot at rail edge | 43.5 MPa | 4.4 | PASS |
| 2× M4 rail bolts, prying | 137 N each | 44 | PASS |
| Gearmotor Ø6 output shaft, 15 mm overhang | 59.7 MPa | 5.9 | PASS |
| Tower posts, 1 g lateral on 0.785 kg head stack | 1.6 MPa | 92 | PASS |
| Front caster housing plate (PETG, Z strength) | 1.2 MPa | 26 | PASS |
| Front springs, 2 × Lee Spring LC 026EE 10S at full 10 mm travel | 8.0 N each against an 8.72 N vendor maximum; 7.5 mm long, 1.9 mm above solid | – | PASS |
| Drawer guides (1.5 mm L), span 396 mm | 11.7 MPa, 0.17 mm deflection | 17 | PASS |

### 5a. 3D FEA (`build_scripts/fea.py`, `FEA/fea_*.txt` + PNG)
A linear static analysis on the exported STEP geometry, using quadratic (P2) tetrahedra (gmsh + scikit-fem). Loads and fixtures are the same 2 g cases as above.
- Peak is the single highest element. It includes stress spikes at the fixtures, a meshing artefact, so it overstates the real stress.
- 99.5 % is the value 99.5 % of the part stays below. It is the representative stress level.

| Part | Mesh | Peak | 99.5 % | Max deflection | FS (peak) | Hand calc | Result |
|---|---|---|---|---|---|---|---|
| RV-434 motor bracket (5052, 84.4 N + overhang moment) | 1.2 mm | 62.2 MPa | 36.7 MPa | 0.37 mm | 3.1 | 56.9 MPa | PASS |
| RV-308 caster housing (PETG, 30 N up; longer top plate for `CASTER_X` 136.5) | 1.5 mm | 5.1 MPa | 1.6 MPa | 0.25 mm | 5.8 | 1.2 MPa | PASS |
| RV-433 drawer guide (5052, 11.8 N) | 1.2 mm | 19.5 MPa | 4.3 MPa | 0.12 mm | 9.9 | 11.7 MPa, 0.17 mm | PASS |

Against the hand calcs, typical FEA stress matches or sits below them. Drawer-guide deflection is lower in FEA because the real L-section with bolted ends is stiffer than the simple-beam model. The peaks sit where the part is held.

## 6. Drivetrain hand checks (`Motion/hand_calcs_drivetrain.txt`)
Motor: Pololu 4754 at 12 V. Stall 2.65 N·m, continuous limit 0.98 N·m, instantaneous limit 2.45 N·m, no-load 150 rpm.

| Case | Torque per motor | % of limit | Current |
|---|---|---|---|
| Flat cruise 0.5 m/s | 0.07 N·m | 7 % continuous | 0.34 A |
| Flat, 0.5 m/s² | 0.24 N·m | 25 % continuous | 0.68 A |
| 5° ramp, 0.3 m/s | 0.36 N·m | 37 % continuous | 0.93 A |
| 5° ramp + 0.5 m/s² | 0.54 N·m | 55 % continuous | 1.28 A |
| 15 mm threshold (drive wheel) | 1.86 N·m | 76 % instantaneous | brief |

- Top speed is about 1.0–1.1 m/s under load, well above Nav2's 0.3–0.5 m/s.
- The 15 mm threshold at the front caster passes, with little to spare. The springs give 8.4 N of preload, so the caster needs about 18 N of push against 54 N of traction. A 2-inch caster still meets a 15 mm edge at a steep 65°.
- The MATLAB dynamics model (`MATLAB/results/matlab_dynamics.txt`, December 5, 2026) agrees: with the new springs the robot crosses a square 15 mm edge at 0.3 m/s forward and in reverse, with peak motor torque of 1.84 and 1.64 N·m (75 % and 67 % of the instantaneous limit). The previous 1.5 N/mm springs stall in the same model.

## 7. Sensor sight lines (`FOV/fov_report.txt`, PNG plots)
| Sensor | Result |
|---|---|
| LiDAR STL-19P | 17.3° of the 360° scan blocked, by the two tower posts (rear) |
| OAK-D Pro W | 0 % self-occlusion for the depth and RGB fields of view; depth sees the floor from 452 mm ahead of the lens |
| Dock AprilTag (150 mm) | in view and unobstructed when docked, 252–289 mm from the lens |
| Cliff sensors (×4) | 0 % of each 18° cone blocked; range 111 mm; floor spot 164 mm ahead of the front caster tyre (and behind the rear one) |

Cliff stopping check (hard stop at 1 m/s², 50 ms latency):

| Case | Look-ahead needed | Result |
|---|---|---|
| Forward 0.3 m/s | 60 mm | OK (+104 mm) |
| Reverse 0.3 m/s | 60 mm | OK (+104 mm) |
| Forward 0.5 m/s | 150 mm | OK (+14 mm) |

The 0.5 m/s margin is thin, so the ESP32 cliff stop has to brake at 1 m/s² or harder.

## 8. Docking (`Docking/dock_tolerance.txt`, `Docking/dock_interference.txt`)
The RV-600 dock and the robot's front pads, checked against the hardware plan's ±10 mm and ±5° (yaw taken about the robot's centre, which puts up to 30 mm of sideways error at the nose).

| Check | Result |
|---|---|
| Pins on the pads, worst corner | 29.9 mm off centre on a ±31 mm flat face: 1.1 mm to spare |
| Fore-aft window, seated to bumper | 8.1 mm at the worst corner, 11.6 mm straight on |
| At the hard stop (pads on the housing, 12 mm past nominal) | carrier 16.2 of 20 mm, pin 0.83 of 1.53 mm |
| Pole spring (Lee Spring LP 018E 06 S316) | 0.38 N preload, 1.76 N at full travel against a 1.84 N rating, 1 mm above solid |
| Contact force, docked | about 0.36 N per pin |
| Interference, dock vs robot nose | none; the only hit is the 0.3 mm³ caster lip from section 2 |
| Front cliff sensors over the dock | rays end on the base plate or the upright foot, at most 13 mm up: a step, never a drop |

## Recommendations
1. Front caster spring (changed December 3, 2026). The stiffer LC 032E 05 S stalled the MATLAB model on a 15 mm threshold, so RV-554 is now 2 × Lee Spring LC 026EE 10S, 0.38 N/mm, installed at 17.5 mm in 7.5 mm deep seats: 4.2 N preload each, 8.4 N total.
   - At full travel each spring is 1.9 mm above solid and carries 8.0 N, under its 8.72 N rating.
   - Threshold (MATLAB, December 5, 2026). With the new springs the robot crosses the 15 mm square edge at 0.3 m/s forward and in reverse, with peak motor torque of 1.84 and 1.64 N·m (75 % and 67 % of the instantaneous limit). The previous 1.5 N/mm springs stall at the same edge in the same model, so the check is calibrated. A sweep of 0.38, 0.5 and 1.5 N/mm at 4.2 and 6 N preload gives the same split: the two soft springs cross, the stiff one does not.
   - Braking. The rigid rear caster gives up its load before the front springs move: the robot pitches about the drive axle, and the rear caster carries only 8.7 N standing. At 1 m/s² it just unloads (0.1 N in MATLAB) and the carriage dips only 0.7 mm; the springs would not bottom out until about 1.7 m/s². The first version of this report claimed they bottom out at 1 m/s². That hand calculation wrongly put the whole load transfer on the front caster, and it is corrected in `hand_calcs.py`.
   - Deceleration limit (decided December 4, 2026, kept). Set the Nav2 velocity smoother's deceleration to no more than 0.5 m/s² in x. At that rate the rear caster keeps about 4.8 N and the springs do not move. The reason is the rear caster's margin, not spring travel. Emergency stops (cliff, bumper, E-stop) still brake at 1 m/s², because the cliff check in section 7 needs it, and then the rear caster just unloads. The earlier hard-stop cases show no tipping.
   - A preload of 6 N would keep the rear caster loaded at 1 m/s² (2.7 N in the sweep), but this spring cannot give it: the installed length would have to be about 12.8 mm, below its 15.6 mm minimum with 10 mm of travel.
2. Thresholds. For 13–15 mm door thresholds, switch to 3-inch casters: `CASTER_D` 75, `CASTER_H` ≈ 95. That is a globals change plus a rebuild of the caster modules.
3. Battery current. The chosen 3S pack (8.25–12.6 V) feeds the 12 V motors directly, so no PWM cap is needed. Its protection trips at 7 A and cuts power to the whole robot, while one stalled motor draws 5.8 A at full charge. Limit motor current in firmware (see `hardware/power-analysis.md`, section 5).
4. Drawer retention (done). A printed snap hook on the drawer face (RV-316) catches a rib on the rear skin (RV-315) and clicks only after the XT60 has seated. Pull the handle firmly, about 14 N plus the connector, to release it.
5. Gearbox side load. Pololu gives no radial rating. The deep-recess wheel mounting keeps the overhang to 15 mm. Bench-test aggressive spins, or add an outboard bearing.
6. Bumper mass (done). The bumper is printed with 2 mm walls, 2 mm top and bottom and 15 % gyroid infill: about 165 g, against 330 g solid.
7. Bracket bend radius. Confirm the 1.5 mm inside radius on 3 mm 5052 with the fabricator. A machined bracket is the fallback.
