# RV-532 Power & I/O carrier, schematic rev 1.0

Files (drop into `hardware/KiCAD/RoamView/`, keep the existing `.kicad_pro` / `.kicad_pcb`):

- `RoamView.kicad_sch`: root sheet (same UUID as the blank project), links the two sub-sheets
- `Power.kicad_sch`: pack, fuses, main-switch jumper, INA260 x3, K1 relay + E-stop, motor rail, 5 V bucks, 3.3 V LDO, dock charging
- `ESP32_IO.kicad_sch`: ESP32 DevKit, DFR0601 header, encoders, bumpers, E-stop sense, IR, dock Hall, LED strip, Pi UART, I2C sensors
- `RV-532_netlist_check.txt`: every net and the pins on it (used to verify the files)

Notes

- Written in KiCad 8 format. KiCad 9/10 opens it; save once to upgrade.
- Symbols are embedded (`RoamView:*`). To get a project library: File > Export > Symbols to New Library.
- Connectivity is by net labels on short stubs; net names are the source of truth. Tidy into wires freely.
- Off-board parts are connectors: battery (J1), dock pads (J2), Pi power (J3), OAK power (J4), LiDAR (J5),
  DFR0601 power (J6) and control (J8), E-stop contacts (J25, J13), main switch (J24).
- Footprints set for standard parts; module footprints (INA260, bucks, ideal diode, ESP32 DevKit, K1, XT60, ATO holders) are TBD.
- Check before PCB: ESP32 DevKit pin numbering vs our board, CB1aF pin numbers, run ERC.
- ESP32 module (U8): ESP32-WROOM-32E-N4 on a DevKitC V4, no PSRAM. Confirmed on hardware with esptool: ESP32-D0WD-V3 rev v3.1, 4 MB flash, 3.3 V flash voltage. IO16/IO17 (ESP_RX/ESP_TX) are only usable on non-PSRAM variants, so do not substitute a WROVER or R2 part.
- Motor protection (F2, 5 A): the fuse does not protect a single stalled 37D motor (stall about 4.8 A at 11.1 V, datasheet 5.2 A at 12 V). Firmware must open K1 when the motor-rail INA260 (U2, 0x41) reads above about 2.6 A for about 1 s (25% of stall per motor, Pololu recommendation).
- K1 coil (CB1aF-P-12V, ASCTB220E p.2): 103 ohm +/-10 %, 117 mA, operate 3-7 V at 20 C (about 9.3 V at 85 C), release 1.2-4.2 V, usable 10-16 V. R1 changed from 15R 1W to 0R: with 15R the coil got 87 % of pack voltage and fell below the 10 V usable minimum whenever the pack was under about 11.5 V. Without it the coil sees pack voltage; firmware should treat pack < 10 V as low-battery shutdown.
