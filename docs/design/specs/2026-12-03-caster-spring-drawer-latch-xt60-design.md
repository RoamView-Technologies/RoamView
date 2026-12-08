# Softer caster springs, drawer snap latch and floating XT60 mount

Short design, 2026-12-03. Approaches picked by the user in conversation.

## Intent

Three open mechanical items on the RV-100, all found by the validation work:

1. The front caster springs (RV-554, Lee Spring LC 032E 05 S, 1.751 N/mm) are too stiff. The MATLAB dynamics model stalls on a square 15 mm threshold both ways; about 0.5 N/mm with 6 N preload per spring crosses.
2. Nothing holds the battery drawer shut.
3. The XT60 that the drawer should plug into when pushed home (HW-15) has no mount.

Goal: fix all three with cheap parts, printed where possible, without moving anything else in the robot.

Non-goals: electronics (power board, power-switch circuit), changing the battery, changing the drive layout.

Anti-goals: a latch that can be closed with the XT60 half-seated; a connector mount that binds or needs tools to swap the battery.

## Approaches considered

| Item | Options | Picked |
|---|---|---|
| Caster | delete springs (rigid, loses traction); single caster (needs the drive axle moved 60 to 80 mm); printed TPU flexure; softer coil spring | softer coil spring: smallest change, backed by simulation |
| Latch | printed snap hook; magnets; printed quarter-turn cam | printed snap hook: free, and its click confirms the XT60 is seated |
| XT60 | floating female + funnel; rigid female with tighter guides; hand-plugged pigtail | floating female + funnel: absorbs the drawer's ±1.5 mm side play |

## Constraints found in the CAD

- Caster carriage travel 10 mm, springs installed at 16 mm in 6 mm deep seats (`SPRING_L`, `SPRING_SEAT`), two springs.
- Drawer tray RV-432 runs x -208 to +125 mm, 127 mm wide, walls to z 136.5. Guides RV-433 leave about ±1.5 mm side play; the tray rests on the guides, so vertical position is set.
- Rear skin RV-315 opening: y ±66, top edge about 4 mm above the tray walls. Drawer face RV-316: 130 wide, 4 mm plate outside the skin, with a pull handle.
- Free space at the drawer's inner end: x 125 to 188 (front frame cross member face), y ±45, z 90 to 160. The caster housing tops out at z 90 below it.
- Battery RV-541 (3S2P, 76 × 64 × 38) sits at x -38 to 54; its 152 mm leads reach the tray end.

## Design

### 1. Caster springs (RV-554)

Choose a catalogue compression spring (Lee Spring first, since the part and its datasheet are already in use) that meets all of:

- rate 0.45 to 0.55 N/mm;
- preload 5 to 7 N per spring at the installed length;
- at full 10 mm travel: still at least 1 mm above solid, and under the catalogue maximum load;
- fits the seat and does not buckle (guided by the seat pocket, or a printed post inside the spring if its free length is more than about 4 × its diameter).

The seat depth and installed length may change to fit the chosen spring; carriage travel stays 10 mm. Update `SPRING_*` globals, rebuild RV-554 and the RV-120 caster module, then re-run the MATLAB threshold case to confirm the robot crosses 15 mm both ways. Update the validation report.

### 2. Drawer snap latch (RV-316)

One printed PETG cantilever hook on top of the drawer face, reaching forward through the opening above the tray walls. When the drawer reaches full depth (XT60 fully seated) the hook's lip springs up behind the inside face of the rear skin, above the opening. A thumb tab on top of the handle presses the hook down to release.

- Hook sized for at most 2 % bending strain in PETG at full deflection (lip height plus 0.5 mm), so it survives repeated use.
- Engages only within the last 1 mm of travel, so a click means the connector is home.
- Retention well above the drawer's load under 1 m/s² braking (about 1 N); the XT60 friction adds to it.
- No extra hardware. If the 4 mm gap above the tray walls is too tight, the opening's top edge may rise a few mm (rear skin RV-315).

### 3. Floating XT60 mount (new printed parts, HW-15 resolved)

- Connectors: Amass XT60 panel-mount pair (male on the drawer, female on the robot), dimensions from the Amass datasheet.
- Male: fixed in a printed end cap that clips or bolts onto the inner end of the tray, pins facing forward.
- Female: held in a printed carrier that floats ±1.5 mm in y and ±1 mm in z on shoulder screws through slotted holes, in a printed bracket bolted into the T-slot of the front frame cross member. A chamfered funnel on the carrier centres the male before the pins meet.
- Mating point about x 130 to 140, clear of the caster housing and its springs.
- New part numbers in the RV-3xx printed range, added to the build scripts, BOM and assembly.

## Left to the builder

- Exact spring part number and seat dimensions, within the criteria above.
- Hook and funnel dimensions, within the stated limits.
- Fastener sizes (M3 or M4) and BOM entries.

## Checks before done

- Interference: drawer stroke sweep (closed, 150 mm, 250 mm), caster spring travel, at rest. No new clashes.
- Mass properties and tip angles re-run; still ≥ 20°.
- MATLAB threshold case crosses 15 mm both ways.
- Every rebuilt part followed by regenerating its assemblies and `set_masses.py`, and RV-100 rebuilding with no errors.
