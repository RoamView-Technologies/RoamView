# RoamView MATLAB simulations

These scripts cover what SolidWorks here cannot: a motion study of the whole robot, motor and battery behaviour, a front caster spring sweep, and a second FEA to check `fea.py`. They need MATLAB R2024a or later with Simulink, Simscape, Simscape Multibody and the PDE Toolbox. No C compiler is needed.

## Running them

Open MATLAB in this folder and type `run_all`. From a terminal:

```bash
matlab -batch "run_all"
```

A full run takes about five minutes. Each piece also runs alone: `run_dynamics`, `run_drivetrain_electrical`, `sweep_caster_spring` and `fea_pde` (or `fea_pde("bracket")`, `"housing"`, `"guide"`). Reports and plots go to `results/`.

The scripts read the robot from the RobotCAD folder: `Admin/RV_globals.txt`, `Simulation/MassProps/mass_table.csv`, `Simulation/MassProps/mass_inertia.csv` and the parts in `Exports/STEP`. If the folder is elsewhere, set the environment variable `RV_ROBOTCAD` to its path.

After a design change, refresh the inputs first: run `python rebuild.py` in `Admin/build_scripts`. It rebuilds what the change affects, including the mass, centre of mass and inertia (`validate.py massprops`) and the STEP files (`export_all.py`). Then rerun `run_all` here. It rebuilds the Simulink model from the new numbers.

## Watching a run

The batch scripts run without graphics. To see the robot move, type for example:

```matlab
watch_case("threshold")              % current spring: the front caster stalls at the 15 mm edge
watch_case("threshold_new_spring")   % 0.5 N/mm and 6 N per spring: it crosses
watch_case list                      % every case
```

Mechanics Explorer animates the run with the SolidWorks parts. A figure of wheel speed, contact loads and spring compression opens beside it. The playback bar replays the run, the speed box gives slow motion, and the toolbar has front, side and top views. The side skins are see-through so the caster carriage shows. Any `rv_tunables` option can follow the case name, such as `watch_case("threshold", caster_d=0.075)` for the 3-inch caster or `watch_case("ramp", ramp_deg=10)`.

To watch the whole validation suite, type `run_all(animate=true)`. Every multibody run plays in Mechanics Explorer at real time, and the command window names each one as it starts (script, stop time, ramp, threshold, spring, drawer). That takes about ten minutes. `run_all(animate=true, pace=0.5)` plays at half speed. `sweep=false` skips the 36 runs of the spring sweep. Reports and plots match a normal run. On a ramp the floor is drawn level and gravity is tilted, so the robot looks like it climbs on flat ground.

The part meshes come from `Simulation/FOV/parts`, the per-part STLs that `export_fov_stl.py` writes. `make_rv_visuals.m` groups them by the body they ride on. It saves thinned copies in `visuals/` the first time the model is built. After a design change, re-export the STLs and run `make_rv_visuals(rv_params(), true)` before rebuilding. The meshes carry no mass, so they change no result. If the STLs are missing, the model falls back to boxes and balls. `build_rv_dynamics(rv_params(), "simple")` asks for that look on purpose.

## Driving the test course

`run_arena` puts the robot in a two-room course and lets it drive itself through, as it would in a home. The course has:

- a 5 degree ramp up to a 50 mm platform and back down
- a 12 mm cable cover
- a slalom through three table legs
- a sofa and a bin to pass close by
- a 0.8 m doorway with a 15 mm threshold into the second room, where the robot parks

A pure pursuit controller (`rv_pursuit.m`) steers along the route at up to 0.4 m/s. The motors, duty cap, spring and contacts match the validation runs.

```matlab
run_arena                                  % current spring, animated in Mechanics Explorer
run_arena(spring="recommended")            % 0.5 N/mm with 6 N preload per spring
run_arena(video=true)                      % also writes results/matlab_arena_design.mp4
run_arena(animate=false, video=true)       % no live window, just the report and the video
```

The report says whether the robot finishes and where it gets stuck if it doesn't. It also lists:

- collisions of the footprint with walls or furniture
- scraping of the underside on the ramp, cable cover or threshold
- how close the robot comes to obstacles
- tilt, wheel and caster loads, motor current and battery energy, section by section

Output goes to `results/matlab_arena_<spring>.txt` and `.png`. The collision box covers the robot's plan extents from the CAD, tyres and charge pads included, from the lowest chassis point to the deck. The box is read from the CAD; the charge pads moved to the robot's front in December 2026 (lowest point now the floor pan, 35 mm up instead of the old 30 mm pad holder), so the arena results above predate that and only get better. The video is drawn from the simulated motion with the SolidWorks parts and a chase camera. It needs no Mechanics Explorer and can go straight into a presentation.

The course takes about ten times real time to compute (some 20 minutes for the 110 s route) because of its forty contact pairs. To change it, edit `rv_arena_layout.m`. Each object is one line with its size, position, colour and role, and the route is a list of waypoints. Then run `run_arena(rebuild=true)`.

## What each file does

`rv_params.m` gathers every number the simulations use: globals, masses, the SolidWorks inertia, the Pololu motor data, the driver limit, the battery and the spring. The battery capacity (5 Ah) and the electronics load (18 W) are placeholders until those parts are chosen. The runtime estimate inherits that.

`build_rv_dynamics.m` writes `rv_dynamics.slx`. Don't edit the model by hand, because the next build overwrites it. Change the script instead. The model works like this:

- The chassis rides on a 6-DOF joint and carries the measured mass and inertia, minus the wheels and casters, which are separate bodies.
- Each drive wheel turns on a revolute joint and touches the floor through a contact force with friction.
- The front caster sits on a sprung carriage (prismatic joint with preload, end stops and damping). The rear caster is rigid.
- Both casters are balls at the point where the swivel wheel meets the floor. The trail is set per run, and swivel flutter is left out.
- Each motor is an averaged PWM model referred to the gearbox output. A PI wheel speed loop drives it with the 71 % duty cap.
- The floor can be tilted, and a door threshold block can go anywhere.

`rv_tunables.m` holds the per-run settings: ramp angle, threshold position, drawer pulled out, spring, duty cap, battery voltage, caster size and travel. `rv_sim.m` runs one case and returns the signals on a 1 ms grid. A fourth argument of `true` animates it. `watch_case.m` wraps the validation cases for viewing. `make_rv_visuals.m` prepares the part meshes. To try your own case:

```matlab
P  = rv_params();
RV = rv_tunables(P, ramp_deg=8, drawer_out=0.15);
R  = rv_sim(RV, [0 0 0; 0.5 0 0; 1.1 0.3 0; 99 0.3 0], 4);   % [time speed yaw_rate]
plot(R.t, R.Tload)
```

`run_dynamics.m` drives the robot through the validation cases and compares each with `hand_calcs_drivetrain.txt`. `run_drivetrain_electrical.m` covers stall current, the threshold climb at full and empty battery, and runtime. `sweep_caster_spring.m` tries a grid of spring rates and preloads. `fea_pde.m` repeats the three `fea.py` cases in the PDE Toolbox.

## Results

Update of 5 December 2026 (8.06 kg, the new RV-554 springs: 0.38 N/mm and 4.2 N preload each). `run_dynamics`, `run_drivetrain_electrical` and `sweep_caster_spring` were rerun, so `results/matlab_dynamics.txt`, `matlab_drivetrain_electrical.txt` and `matlab_caster_spring.txt` match the current design. The new springs cross the 15 mm threshold forward and in reverse, and the previous 1.5 N/mm springs still stall, so the model reproduces the old result. Braking at 1 m/s² only just unloads the rear caster (0.1 N) and moves the carriage 0.7 mm. The arena runs and the paragraphs below are from the earlier runs and still describe the old spring.

From the run on 5 November 2026 (8.68 kg, COM 1.9 mm behind the axle and 146 mm up). Full numbers are in `results/`.

Standing still, the preloaded front spring puts 14.9 N on the front caster and 12.1 N on the rear one. That leaves 29.1 N on each drive wheel. The hand calc assumed 42 N per wheel because it ignored the preload. The difference matters for traction.

Driving matches the hand calc closely:

- Cruising at 0.5 m/s takes 0.06 N·m per motor (hand calc 0.07).
- Accelerating at 0.5 m/s² takes 0.27 (0.24).
- The 5° ramp takes 0.33 cruising and 0.54 accelerating (0.36 and 0.54).
- Braking at 1 m/s² stops in 155 mm from the command. The extra 30 mm over the hand calc is the speed loop's lag.
- While braking, the load comes off the rigid rear caster (12 N down to 3 N). The front spring moves less than 1 mm.

The 15 mm door threshold is the one real problem. With the current spring (1.5 N/mm and 6 N preload, per spring) the robot stalls at a square edge, forwards and backwards. The drive wheels slip at 2.4 N·m. The 3-inch caster and extra carriage travel don't fix it alone. A softer spring does: at 0.4 to 0.5 N/mm with 3 to 6 N preload, the robot crosses both ways. The sweep picks 0.5 N/mm with 6 N preload per spring. It is the firmest spring that crosses both ways, keeps 9 mm of bump travel while braking and keeps the rear caster on the floor. Springs with no preload let the rear caster lift under braking. The edge of the passing region is sensitive (some neighbouring grid points fail one direction), so test the chosen spring on a real threshold.

In a full-reverse emergency stop from 0.5 m/s the robot decelerates at about 5.9 m/s², near the traction limit. The rear caster lifts for about 0.3 s and the nose settles 4.5° onto the front carriage stop. Nothing tips over. With the drawer out 250 mm, a full-power launch unloads the drive wheels for about 20 ms as the robot rocks back onto the rear caster. That caps acceleration at about 1.7 m/s². Turning at 0.5 m/s up to 3 rad/s (1.5 m/s² sideways) keeps at least 21.6 N on the inner wheel. A spin in place with a fast reversal puts at most 0.49 N·m of bending on each gearbox shaft, under the 0.87 N·m of the 2 g bump case.

On the electrical side, the 71 % duty cap holds stall current at 5.5 A per motor at full charge (7.7 A without it), which matches the 12 V rating. At an empty pack the capped stall torque drops to 1.98 N·m and top speed to 0.85 m/s. With the placeholder 5 Ah pack and 18 W of electronics, a mixed mission runs about 3.2 h. The electronics use 91 % of the energy, so the pack choice depends far more on the compute load than on the motors.

The PDE Toolbox FEA agrees with `fea.py`:

- The caster housing peaks at 3.1 MPa (fea.py 5.1).
- The drawer guide peaks at 14.8 MPa with 0.13 mm deflection (19.5 MPa and 0.12 mm).
- For the motor bracket, holding the whole leg underside gives 39.8 MPa. Leaving it free gives 114 MPa at the bolt holes (48.6 MPa for 99.5 % of the part). The 62.2 MPa from fea.py's partial seat on the rail sits between the two, as it should.

Every part passes its safety factor in the bulk.

## Limits of the model

- The casters are balls, so the swivel and its side scrub are missing. The spin-in-place side load on the gearboxes is therefore a lower bound.
- Tyres are rigid spheres with a penalty contact. There is no tyre deflection or contact patch.
- The battery is a fixed voltage per run. That is fine for runs of a few seconds.
- The motor model comes from the 12 V datasheet points (stall and no load). Expect the usual few percent error between those points.
- The PDE Toolbox applies loads and supports to whole CAD faces. Where `fea.py` used a patch of a face, the PDE result is bracketed instead of matched. `fea_pde.m` explains each case.
