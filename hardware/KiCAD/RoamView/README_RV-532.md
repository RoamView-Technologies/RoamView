# RV-532 Power & I/O carrier, schematic rev 1.0

KiCad 10 project. `hardware/KiCAD/tools/build_rv532.py` produced rev 1.0 from the 2026-11-30 draft sheets (kept in `tools/base_draft_2026-11-30/`; rebuild with `python build_rv532.py base_draft_2026-11-30` from `tools/`) (it edits the existing sheets in place and writes the two new ones).

Sheets (US Letter, 11 pages). `build_rv532.py` lays the design out on A3 working sheets, then `tools/paginate.py` moves whole blocks onto Letter pages (`tools/letter_layout.py` says which block goes where). Wires that cross between blocks are cut and labelled. Names shared between pages become global labels. `tools/overlap_check.py` reports text that overlaps other text, a symbol, a wire or a block border; it must report 0.

| Page | File | Content |
|---|---|---|
| 1 | `RoamView.kicad_sch` | Root: page index and "How to read this schematic" |
| 2 | `Power.kicad_sch` | PACK+ in, main fuse and switch, INA260 pack (0x40), 5 V bucks, 3.3 V LDO |
| 3 | `Power_Motor.kicad_sch` | Pololu #2804 motor relay with hard E-stop, INA260 motor (0x41), VMOT |
| 4 | `ESP32_IO.kicad_sch` | ESP32 DevKit, encoder dividers, BMS alert pull-up, TCA9534, IMU header |
| 5 | `ESP32_Sensors.kicad_sch` | Bumpers, E-stop sense, cliff connectors, 4x Pololu #3692, GY-521 |
| 6 | `ESP32_Motors.kicad_sch` | DFR0601 header and pull-downs, DFR0601 module, 2x #4754 motors, Pi 5 UART + LiDAR |
| 7 | `BMS.kicad_sch` | BQ40Z80 gauge, its supply parts, programming header |
| 8 | `BMS_Pack.kicad_sch` | Pack connectors, cell input filters, current sense |
| 9 | `BMS_FETs.kicad_sch` | CHG/DSG high-side protection FETs |
| 10 | `Docking.kicad_sch` | Robot charge input (pads, F4, ideal diode, INA260 0x44), charge-voltage detect |
| 11 | `Docking_Dock.kicad_sch` | RV-600 dock electronics (off-board) |

- `RV-532_netlist_check.txt`: every on-board net and the pins on it (regenerated from the netlist)

## Changes from the 2026-11-30 draft (2026-12-09)

- IR receivers (J14, J15, R44, R45, C44, C45) removed. Docking uses the AprilTag, not an IR beacon.
- The robot-side dock Hall sensor (J16, R43) was removed. The magnet is on the robot (RV-306) and the dock senses it, so the DRV5032 moved to the dock side.
- The robot detects docking through Q301: it pulls DOCKED_N (IO5) low when charge voltage is on the pads.
- K1 (Panasonic relay), Q1, D2, R1, R2 and R3 were replaced by the Pololu #2804 RC Switch with Relay:
  - J26 is the RC header, J27 the relay COM/NO.
  - E-stop NC #1 (J25) is in the #2804 VRC supply, so pressing it drops the relay with no firmware.
  - IO4 (RCSW_PWM) drives RC IN through U9, a 74AHCT1G125 buffer from 3.3 V to 5 V.
- The battery moved to the BMS sheet. Everything downstream is now fed from PACK+, after the BMS FETs. The dock charge also enters at PACK+, so the CHG FET can stop it.
- J19 to J22 are in Pololu #3692 order: VIN, GND, SDA, SCL, XSHUT (carrier pins 2 to 6).
- J9 and J10 are named for the Pololu #4754 encoder leads, with wire colours.
- R20 and R21 (2.2 k I2C pull-ups) are DNP: the module pull-ups already give about 1 k.
- Off-board modules are drawn as symbols with `on_board no`. They appear in the BOM, but not on the RV-532 PCB:
  - A1 DFR0601
  - A2 #2804
  - A3 to A6 #3692
  - A7 GY-521
  - M1 and M2 #4754
  - every 6xx dock part

## ESP32 pin map (changes only)

| Pin | Net | Use |
|---|---|---|
| IO4 | RCSW_PWM | 50 Hz RC pulse to the #2804 (via U9) |
| IO5 | DOCKED_N | Low = charge voltage on the pads |
| IO14 | BMS_ALERT | BQ40Z80 pin 15 (DISP/GPIO) mapped as alert, open drain, R43 pull-up |
| IO15 | NC | Free (was IR_R) |
| IO2, IO12, IO0 | NC | Boot strapping pins, left free |

## Parts

- Motors: Pololu #4754, 70:1 Metal Gearmotor 37Dx70L mm 12V with 64 CPR Encoder (Helical Pinion).
  - 150 RPM, 200 mA with no load, 5.5 A stall at 12 V.
  - 4480 counts per wheel turn.
  - Encoder leads: BLUE Vcc (3.5 to 20 V), GREEN GND, YELLOW A, WHITE B.
  - Motor leads: RED and BLACK, to the DFR0601 M1_A/M1_B (left) and M2_A/M2_B (right).
- Motor driver: DFRobot DFR0601 Dual Channel 12A DC Motor Driver.
  - 6.5 to 37 V. 3 to 5 V logic. PWM 18 to 60 kHz.
  - INA=L, INB=H is forward. H/H coasts. The J8 pull-downs give "stop" at boot.
- Cliff sensors: Pololu #3692 VL53L4CD carrier, all at 0x29 at boot.
  - U10 (TCA9534, 0x20) holds the XSHUT lines.
  - XSHUT is pulled up to the carrier's 2.8 V and is not 5 V tolerant. Firmware must only drive P0 to P3 low or set them as inputs, never high.
  - Release one sensor at a time and re-address it to 0x30 to 0x33.
- Motor relay: Pololu #2804.
  - Relay on when the pulse is longer than 1696 us (default). Send 1000 us, then 2000 us, to leave safe-start mode.
  - Signal lost for 130 ms means relay off, so an ESP32 reset opens the motor rail.
- I2C addresses: BQ40Z80 0x0B (SMBus, run the bus at 100 kHz with a long clock-stretch timeout), TCA9534 0x20, VL53L4CD 0x29 then 0x30 to 0x33, INA260 0x40/0x41/0x44, MPU-6050 0x68.

## BMS (BQ40Z80, decided 2026-12-21)

The BQ40Z80 replaces the BQ76942. It is a gauge and protector in one chip: it reports state of charge (%), remaining capacity and state of health (Impedance Track), and protects the pack (cell OV/UV, OCC/OCD/SCD, temperature) through the same high-side CHG/DSG FETs.

The pack must provide:
- **A 3S balance lead (JST-XH 4-pin) into J201:** B-, cell 1 +, cell 2 +, B+.
- **A 10k NTC on the cells (J202).**

The BOM pack (Best Buy 23148) has two leads only. Buy a pack with a balance lead, or have one added. Its own protection board stays in series as a backup.

Circuit notes (datasheet SLUSBV4D):
- **Cells:** fixed 3S. VC1, VC2 and VC3 go through 100 R with 0.1 uF to the next lower input. VC4-VC6 are tied to VC3 (Table 4-1).
- **FETs:** two BSC010N04LS, common drain, CHG on the cell side. 10 k gate resistors, 10 M gate-source bleed, 16 V clamps.
- **Supply:** BAT from BATT+ through D201 + 100 R; VCC from the FET common drain through D202 + 100 R; PBI 2.2 uF.
- **Sense resistor:** 1 mOhm low side, 100 R into SRP/SRN, 100 pF across them. BATT- is VSS, GND is PACK-; keep them as separate copper.
- **Unused pins:** TS3, TS4, PDSG, PRES and FUSE to VSS; LEDCNTLA-C through 20 k to VSS; PCHG open.
- **Alert:** pin 15 (DISP/GPIO, open drain, 35 V tolerant) drives BMS_ALERT on IO14. Map it to the safety/status flags in data flash.
- **Programming (once, before the first power-up from the pack):** the FETs are off from the factory and the default cell count is not 3.
  1. Remove the shunts on JP201 and JP202.
  2. Connect the EV2400 to J203: 1 SMBD, 2 SMBC, 3 optional pull-up supply, 4 VSS (BATT-). R217/R218 (not fitted) are for a programmer without pull-ups.
  3. In BQSTUDIO set: 3 cells, chemistry ID of the chosen cells, design capacity, protections, FET control, and the GPIO alert mapping. The settings are in data flash and can be changed later.
  4. Refit both shunts.
- **Thresholds:** OCD and SCD below the pack's own 7 A protection, OCC about 3 A (the charger gives 2.2 A), cell OV 4.20-4.25 V, UV about 3.0 V.
- **Footprint:** `RoamView:TI_RSM0032A_VQFN-32_EP1.4x1.4mm`, from the Ultra Librarian part, checked against TI drawing RSM0032A. It has no thermal vias; add them to pad 33 (BATT-) in layout.
- **Open:** cell model (needed for the chemistry ID and capacity).

## Dock side (RV-600, off-board)

1. J601 takes the Mascot 3546 output, then F601.
2. U601 MCP1703A gives 3.3 V.
3. U602 DRV5032 senses the robot magnet (HW-14), through Q601 and Q602.
4. Q603 AO3407A switches the charger onto pole J602.

The poles are dead unless the magnet is present. These parts belong on the RV-612 pole/dock PCB: make a separate KiCad project before that layout starts.

Charger (Mascot 3546 LI, 3-cell version, `datasheets/tech-spec-3546-li.pdf`):
- **Charge profile:** CC 2.2 A (plus or minus 0.2 A), then CV 12.6 V (plus or minus 0.1 V) for at most 1 h. It restarts at 12.3 V. Below 9 V it starts at 100 mA.
- **Ratings:** F4/F601 at 3 A, the INA260 and the AO3407A all cover this. Set the BQ40Z80 OCC at about 3 A.
- **Charge complete:** the charger outputs 0 V and 0 A once charging is complete.
- **No battery seen:** it sends short wake-up pulses when it sees no battery (charging method D).

Hall sensor: DRV5032FA, omnipolar, push-pull, 20 Hz. BOP is 3 mT typical, 4.8 mT max. SOT-23 pins are 1 VCC, 2 OUT, 3 GND, which matches U602.
- My estimate, assuming an N35 magnet magnetized through its 5 mm and facing the sensor with the 30 x 10 face: about 30 mT on axis at the 14.5 mm gap, which is well above BOP.
- Measure the switch distance with the real magnet at the 30 mm lateral worst case before fixing the variant.
- The AJ variant (9.5 mT max) is the choice if the poles turn on too early on approach.

## Charging open items

- **Ideal diode vs battery detection:** J35 (Pololu #5382) hides the battery voltage from the charger. The Mascot decides "battery connected" from the voltage on its output, so it may stay in its no-battery pulse mode. Bench-test the charger into a battery through a #5382 before layout. If it does not start, replace D3 with an ESP32-controlled reverse-blocking switch (CHG_EN), turned on only when the robot is docked.
- **DOCKED_N is a charge-voltage signal, not a docked signal:** it goes high again when the charger finishes (0 V output) and toggles while the charger pulses. Firmware should combine it with navigation (AprilTag, bump stop) and the U6 charge current, and latch "docked" until the robot drives away.

## PR #79 review fixes (2026-12-21)

Applied by `tools/review_fixes.py` during the build.

### Module sockets (#14)

Plug-in modules are now drawn as the socket or land on the PCB (reference J). The module itself is a BOM-only entry (reference A) on page 1.

| Old | Now | Socket / land | Module (BOM only) |
|---|---|---|---|
| U1 | J30 | 1x8 header + 2 terminal holes | A10 Adafruit 4226 INA260, pack 0x40 |
| U2 | J31 | same | A11 Adafruit 4226 INA260, motor 0x41 |
| U6 | J32 | same | A12 Adafruit 4226 INA260, charge 0x44 |
| U3 | J33 | 2x6 socket | A13 Pololu D36V50F5 (#4091) |
| U4 | J34 | 2x6 socket | A14 Pololu D36V50F5 (#4091) |
| D3 | J35 | 4-pad land | A15 Pololu #5382 |
| U8 | J36 | dev board soldered by its pins | A16 ESP32-WROOM-32E dev board |

All module footprints are drawn by `tools/make_footprints.py` from the makers' files (Pololu drawings, STEP models and labelled pictures; Adafruit's Eagle board; Littelfuse's drawing) and live in `RoamView.pretty`.

- **D36V50F5 (J33, J34):** columns are EN/PG, VRP, VIN, GND, GND, VOUT. Pad 1 is EN (edge row), pad 2 is PG (inner row). An earlier version had VIN one column off, on a GND pin; fixed 2026-12-23. The module already pulls EN up to VIN with 100 k, so R50/R51 are optional.
- **INA260 (J30-J32):** the current goes through the two terminal holes. Fit about 1 mm wire posts there; header or socket pins alone are not enough for J30 and J31.
- **#5382 (J35):** four plated slots; solder short pins or thick wire through both boards.
- **ESP32 (J36):** the right pin row is drilled twice, for 22.86 and 25.4 mm boards. Use the row the board reaches and leave the other empty.
- **Fuses (F1-F4):** two Littelfuse 01000057 clips per fuse.

Before ordering the PCB, print it at 1:1 and lay the real modules on it.

### Connectors (#20, #21)

Rules:
- Every connector that carries power and plugs in is keyed: JST PH, XH, VH, SH, GH, XT30, XT60.
- No two connectors with different pinouts share a family and pin count, unless plugging one into the other is harmless. Where several connectors are interchangeable (identical pinout), they say so below.
- Ground is pin 1 on every signal connector, so a misplug puts ground on ground.

| Family (pins) | Connectors | Pinout | Notes |
|---|---|---|---|
| XT60 | J1 | BATT-, BATT+ (pad 1 is minus on the footprint) | battery |
| XT30 | J6 | GND, VMOT (pad 1 is minus) | to DFR0601 |
| JST VH (2) | J3, J4 | +5V, GND | Pi 5 and OAK power, interchangeable (both 5 V) |
| JST VH (3) | J24 | F1 out, (none), switch out | main switch; middle pin empty so no 2-pin plug fits |
| JST XH (2) | J25 | +5V_B, RCSW_VRC | E-stop NC #1 |
| JST XH (3) | J5 | GND, +5V_B, LIDAR_TX | LiDAR |
| JST XH (4) | J201 | B-, cell 1+, cell 2+, B+ | pack balance plug |
| JST PH (2) | J11, J12, J13, J202 | GND, signal | bumpers, E-stop NC #2, pack NTC: interchangeable without damage |
| JST PH (3) | J26 | GND, RCSW_VRC, RCSW_IN | #2804 RC input |
| JST PH (4) | J9, J10 | GND, +5V_B, A, B | encoders, interchangeable |
| JST PH (5) | J19-J22 | GND, +3V3_S, SDA, SCL, XSHUT | cliff sensors, interchangeable |
| JST PH (10) | J8 | VCC, PWM1, INA1, INB1, GND, VCC, PWM2, INA2, INB2, GND | DFR0601 control |
| JST SH (4) | J23 | GND, +3V3_S, SDA, SCL | IMU, Qwiic/STEMMA QT order |
| JST GH (4) | J18 | GND, PI_RXD, ESP_RX, LIDAR_TX | Pi 5 UART + LiDAR |
| Screw terminal | J2, J27 | fixed wiring | charge pads, #2804 relay contacts: wired once, not plugged |
| 2.54 mm header | J203, JP201, JP202 | programming / shunts | not cable connectors |

The connector pin numbers changed on J5, J9-J13, J19-J23, J24 and J202. Cables must be crimped to the new order.

### Floating pins (#7, #10)

**Fixed:**
- **D36V50F5 EN (J33, J34):** pulled up to VIN through 100 k (R50, R51), so the regulators are always on.
- **TCA9534 P4-P7 (U10):** tied to GND. The TCA9534 has no internal I/O pull-ups (datasheet section 8.1), so they were floating CMOS inputs. Firmware must keep P4-P7 as inputs.

**Left unconnected on purpose:**

| Part | Pin | Why it may float |
|---|---|---|
| J36 ESP32 dev board | 3V3 | 3.3 V regulator output of the dev board, not used |
| J36 | EN | 10 k pull-up and 1 uF on the dev board (DevKitC schematic) |
| J36 | IO0, IO2, IO12, IO15 | strapping pins, set by internal pull-ups/downs and the boot button; leaving them free keeps the boot mode right |
| J36 | SD0-SD3, CMD, CLK | wired to the module's SPI flash; must not be used |
| J36 | TX0, RX0 | USB-UART bridge on the dev board |
| U5 AP2112K | 4 (NC) | no internal connection (datasheet) |
| U10 TCA9534 | INT | open-drain output, unused |
| U201 BQ40Z80 | 7, 14, 27 (NC) | not connected internally (Table 4-1) |
| U201 | PCHG | "leave floating if not used" (Table 4-1) |
| J30-J32 INA260 | ALERT | open-drain output, unused |
| J30-J32 | VBUS | tied to VIN+ on the breakout (VB jumper) |
| J33, J34 D36V50F5 | PG | open-drain power-good output, unused |
| J33, J34 | VRP | reverse-protected input voltage node, unused |
| A2 Pololu #2804 | GOOD, OUT | status outputs (220 R series), unused |
| A2 | NC relay contact | unused |
| A3-A6 Pololu #3692 | VDD | 2.8 V regulator output |
| A3-A6 | GPIO1 | open-drain interrupt, pulled up on the carrier |
| A7 GY-521 | XDA, XCL | auxiliary I2C master, pulled up on the board, unused |
| A7 | AD0 | pulled low on the board: address 0x68 |
| A7 | INT | interrupt output, unused |

### Part numbers (#6)

Every part that is not a resistor, capacitor or inductor now has Manufacturer and MPN fields (fuses list holder + insert). Still to confirm, also marked in each symbol's Note field:
- the GY-521 board (no single manufacturer);

### Mounting holes (#9)

H1-H4 are M3 plated holes (`MountingHole_3.2mm_M3_Pad_Via`) on net MH_GND. They are isolated by default; fit R60 (0 R, DNP) to tie the chassis to GND.

### Critical-message latency (#19)

A UART frame is 10 bits per byte (8N1). Assume an 8-byte critical frame, which may have to wait behind one 64-byte bulk frame already being sent.

| Link | Critical frame | Worst wait behind bulk | Total (before OS) |
|---|---|---|---|
| UART 115200 baud | 0.69 ms | 5.6 ms | about 6.3 ms |
| UART 1 Mbaud | 0.08 ms | 0.64 ms | about 0.7 ms |
| Dedicated GPIO interrupt line | none | none | a few us at the pins |

On the Pi (Linux, not real-time), add about 0.1-1 ms typical and up to about 10 ms worst case for the driver and scheduler, in every row. The E-stop does not depend on any of this: it opens the #2804 relay supply directly (relay release about 5 ms).

## Firmware limits

- **Motor soft start:** at start the motor has no back-EMF, so it draws about duty x V_pack / R. R is about 2.2 ohm (12 V / 5.5 A). Ramp the PWM duty from 0 over about 0.3-0.5 s with a starting duty of 40 % or less (about 2 A per motor at 11.1 V). Start the right motor about 100 ms after the left. Clamp the duty in firmware when J31 (motor INA260) reads above the limit.
- **Motor stall:** stall is 5.5 A per motor at 12 V. Open the #2804 relay when the motor-rail INA260 (J31, 0x41) reads above about 2.75 A for about 1 s, which is 25 % of stall for two motors.
- **E-stop:** when ESTOP_SNS (IO13) reads pressed, stop the RCSW_PWM pulses too. Otherwise U9 keeps driving 5 V into the unpowered #2804 RC IN.
- **Low battery:** The BQ40Z80 cell UV handles the cutoff in hardware; read its state of charge for the low-battery warning. Firmware should also shut down at a pack voltage below 9.6 V.

## Open items

- **E-stop sense current (fixed 2026-12-09):** R42 is now 560 R, so J13 (ESTOP_SNS) passes about 5.9 mA, above the ECS-22 minimum of 3 V / 5 mA (spec A31250). J25 (the #2804 supply, about 100 mA at 5 V) was already fine.

- **ESP32 board:** J36 follows the DevKitC V4 pin order and fits 22.86 or 25.4 mm rows. The CAD BOM lists a generic ESP32-WROOM-32E USB-C board; it is soldered straight into RV-532, so the RV-522 expansion carrier is no longer needed.
  - esptool (2026-12-09) confirms the chip only: ESP32-D0WD-V3 rev v3.1, 4 MB flash (maker ID 0x5E), 3.3 V flash, no PSRAM.
  - The flash maker and the crystal warning point to a third-party board, not an Espressif DevKitC.
  - The board is a geeekus 38-pin ESP32 (USB-C). All 38 silkscreen labels match J36 (photo, 2026-12-23). The photo suggests 22.86 mm rows; confirm with a 1:1 print, then the unused row can be removed.
- **Module footprints:** drawn 2026-12-23; not yet test-fitted with the real modules.
