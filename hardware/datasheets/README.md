# Datasheets

Manufacturer documents for the RV-532 schematic rev 1.0 (`hardware/KiCAD/RoamView/`: Power, ESP32 IO, BMS, Docking sheets).
Files downloaded for the schematic (2026-12-09) live in `KiCAD/`. The module and product datasheets at this level were already here.
References below are the rev 1.0 designators.

| Ref | Part | Documents |
|---|---|---|
| U201 | TI BQ40Z80 gauge + protector (2-6S) | `KiCAD/TI_BQ40Z80_datasheet.pdf` (SLUSBV4D). Previous choice BQ76942: `bq76942.pdf`, `KiCAD/TI_BQ76942_technical_reference_manual.pdf` |
| J203 | TI EV2400 (OTP programmer) | `KiCAD/TI_EV2400_user_guide.pdf` |
| Q201, Q202 | Infineon BSC010N04LS | `KiCAD/Infineon_BSC010N04LS_datasheet.pdf` (Rev 2.0, Farnell copy; check infineon.com for the current one) |
| Q203 | BCX56-16 | `KiCAD/Nexperia_BCX56_datasheet.pdf` |
| Q301, Q601, Q602 | 2N7002 | `KiCAD/Diodes_2N7002_datasheet.pdf` |
| Q603 | AO3407A | `KiCAD/AOS_AO3407A_datasheet.pdf` |
| D201, D202 | BAT46W | `KiCAD/Diodes_BAT46W_datasheet.pdf` |
| D203, D204 | BZT52C16 | `KiCAD/Diodes_BZT52_datasheet.pdf` |
| D1 | SMBJ15A TVS | `KiCAD/Vishay_SMBJ_TVS_datasheet.pdf` |
| D4 | SS14 | `KiCAD/Vishay_SS12-SS16_datasheet.pdf` |
| R207 | Vishay WSL2512 1 mOhm shunt | `KiCAD/Vishay_WSL_shunt_datasheet.pdf` |
| RT201, pack NTC on J202 | Semitec 103AT | `KiCAD/Semitec_AT_thermistor.pdf` |
| A10-A12 in J30-J32 | Adafruit INA260 breakout (#4226) | `KiCAD/TI_INA260_datasheet.pdf`, `KiCAD/Adafruit_INA260_breakout_guide.pdf` (schematic and pinout inside) |
| A13, A14 in J33, J34 | Pololu D36V50F5 buck (#4091) | `KiCAD/Pololu_D36V50Fx_regulator_dimensions.pdf`; no schematic published, https://www.pololu.com/product/4091 |
| U5 | Diodes AP2112K-3.3 | `KiCAD/Diodes_AP2112_datasheet.pdf` |
| A16 in J36 | ESP32-WROOM-32E dev board | `esp32-wroom-32e_esp32-wroom-32ue_datasheet_en.pdf`, `KiCAD/Espressif_ESP32-DevKitC-V4_schematic.pdf` (reference design; the team's board is third-party) |
| U9 | TI SN74AHCT1G125 | `KiCAD/TI_SN74AHCT1G125_datasheet.pdf` |
| U10 | TI TCA9534 | `KiCAD/TI_TCA9534_datasheet.pdf` |
| U601 | Microchip MCP1703A | `KiCAD/Microchip_MCP1703A_datasheet.pdf` |
| U602 | TI DRV5032 | `drv5032.pdf` |
| A15 on J35 | Pololu #5382 ideal diode | `KiCAD/Pololu_5382_reverse_voltage_protectors.pdf`, `KiCAD/TI_LM74700-Q1_datasheet.pdf` (controller IC) |
| A1, J6, J8 | DFRobot DFR0601 motor driver | `KiCAD/DFRobot_DFR0601_dimensions.png`; no PDF published, https://wiki.dfrobot.com/DFR0601 |
| A2, J26, J27 | Pololu #2804 RC switch with relay | `KiCAD/Pololu_RC_Switch_users_guide.pdf` (2015 PDF, RobotShop mirror; current HTML https://www.pololu.com/docs/0J60), `KiCAD/Pololu_2804_RC_switch_relay_schematic.pdf`, `KiCAD/Pololu_2804_RC_switch_relay_dimensions.pdf`, `KiCAD/Omron_G5LE_relay_datasheet.pdf` |
| A3-A6, J19-J22 | Pololu #3692 VL53L4CD carrier | `KiCAD/ST_VL53L4CD_datasheet.pdf`, `KiCAD/Pololu_3692_VL53Lx_carrier_schematic.pdf`, `KiCAD/Pololu_3692_VL53Lx_carrier_dimensions.pdf` |
| A7, J23 | GY-521 (MPU-6050 6-axis IMU) | `MPU-6000.PDF` (product specification), `KiCAD/RM-MPU-6000A.pdf` (register map RM-MPU-6000A-00 rev 4.0); no board datasheet published |
| M1, M2, J9, J10 | Pololu #4754 37D 70:1 gearmotor + encoder | `KiCAD/Pololu_37D_gearmotor_datasheet.pdf`, `KiCAD/Pololu_37D_gearmotor_dimensions.pdf` |
| J601 | Mascot 3546 Li charger | `tech-spec-3546-li.pdf`, `datasheet-3546-li.pdf`, `Li-Ion Charger Diagram D.pdf` |
| J602, J603 | Mill-Max 0845 Omniball pin | not stored (Mill-Max serves it as a web page): https://www.mill-max.com/products/datasheet/0845-0-15-20-52-14-11-0 |
| J11, J12 | Omron D2F-01L-D bumper switch | `KiCAD/Omron_D2F_switch_datasheet.pdf` |
| J13, J25 | Excel Cell ECS-22RE1RM2Q-020Q E-stop (2 NC, push-lock turn-reset) | `KiCAD/ECS-22RE1RM2Q-020Q datasheet.pdf` (spec A31250: AC-15 240 V / 3 A, DC-13 250 V / 0.55 A, minimum switching 3 V / 5 mA, contact resistance 50 mOhm max, panel cutout and 1-6 mm panel) |
| J1 | Amass XT60PW-M | `KiCAD/Amass_XT60PW_spec.pdf` |
| J201 | JST XH | `KiCAD/JST_XH_connector.pdf` |
| J5, J19-J22, J202 | JST PH | `KiCAD/JST_PH_connector.pdf` |
| J2-J4, J6, J27 | Phoenix MKDS 1,5/2-5,08 (1715721) | `KiCAD/Phoenix_MKDS_1-5_2-5.08_1715721.pdf` |
| F1-F4, F601 | Littelfuse ATO PCB fuse clip 100-0057 | `KiCAD/Littelfuse_ATO_PCB_fuse_clip_100-0057.pdf` (footprint is the Pudenz 2-pin holder; check it matches the clip you buy) |
| J3 | Raspberry Pi 5 | `RP-008348-DS-6-raspberry-pi-5-product-brief.pdf` |
| J4 | Luxonis OAK-D Pro W | `OAK-D-Pro_Datasheet.pdf` |
| J5 | Waveshare D500 LiDAR (LDROBOT STL-19P) | `LDROBOT_STL-19P_Datasheet_EN_v1.0.pdf` |

Not on the schematic: `Belago1.1_DS000676_1-00.pdf`, `RP-008151-DS-1-camera-module-3-product-brief.pdf`, and the
`K1 Relay Panasonic CB1aF-P-12V (ACB32101)/` folder (K1 was replaced by the #2804; the folder holds a Mascot 5180 manual).

Battery: the BOM pack (11.1 V 5200 mAh 3S2P, Best Buy model 23148, LG ICR18650-B4, 7 A protection) has no balance lead;
the BQ40Z80 needs one (see `hardware/KiCAD/RoamView/README_RV-532.md`).

## OAK-D Pro W (Luxonis)
- File: `KiCAD/Luxonis_OAK-D-Pro_DM9098_datasheet.pdf` (from https://github.com/luxonis/oak-hardware/tree/master/DM9098_OAK-D-Pro/Datasheet)
- Product: https://shop.luxonis.com/products/oak-d-pro-w
- Hardware docs: https://docs.luxonis.com/hardware/products/OAK-D%20Pro%20W
- DepthAI hardware reference: https://docs.luxonis.com/projects/hardware/en/latest/pages/DM9098prow.html
- All hardware docs: https://docs.luxonis.com/hardware

## ESP32-WROOM-32E / 32UE
- File: `esp32-wroom-32e_esp32-wroom-32ue_datasheet_en.pdf`
- DevKitC V4 schematic: `KiCAD/Espressif_ESP32-DevKitC-V4_schematic.pdf` (https://dl.espressif.com/dl/schematics/esp32_devkitc_v4-sch.pdf)
- Datasheet (HTML): https://documentation.espressif.com/esp32-wroom-32e_esp32-wroom-32ue_datasheet_en.html
- Datasheet (PDF): https://documentation.espressif.com/esp32-wroom-32e_esp32-wroom-32ue_datasheet_en.pdf
- Product page: https://www.espressif.com/en/producttype/esp32-wroom-32e32ue
- Technical documents: https://www.espressif.com/en/support/documents/technical-documents/esp32-wroom


## Raspberry Pi 5
- File: `RP-008348-DS-6-raspberry-pi-5-product-brief.pdf`
- Mechanical drawing: `KiCAD/RaspberryPi5_mechanical_drawing.pdf` (https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf)
- Docs: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html
- Product brief (PDF): https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-product-brief.pdf
- Product page: https://www.raspberrypi.com/products/raspberry-pi-5/

## LDROBOT STL-19P LiDAR (D500 Kit)
- File: `LDROBOT_STL-19P_Datasheet_EN_v1.0.pdf`
- Wiki & setup guide: https://www.waveshare.com/wiki/D500_LiDAR_Kit
- Datasheet (PDF, Waveshare mirror): https://files.waveshare.com/wiki/D500-LiDAR-Kit/LDROBOT_STL-19P_Datasheet_EN_v1.0(1).pdf
- ROS/ROS2 driver: https://github.com/ldrobotSensorTeam/ldlidar_stl_ros

## Power path modules (Pololu, Adafruit, DFRobot)
- INA260 breakout: https://www.adafruit.com/product/4226 · PCB source https://github.com/adafruit/Adafruit-INA260-PCB · TI https://www.ti.com/product/INA260
- Ideal diode #5382: https://www.pololu.com/product/5382 · TI LM74700-Q1 https://www.ti.com/product/LM74700-Q1
- D36V50F5 buck: https://www.pololu.com/product/4091
- RC switch with relay #2804: https://www.pololu.com/product/2804 · user's guide https://www.pololu.com/docs/0J60
- DFR0601: https://wiki.dfrobot.com/DFR0601
- VL53L4CD carrier #3692: https://www.pololu.com/product/3692
- 70:1 Metal Gearmotor 37Dx70L mm 12V with 64 CPR Encoder (Helical Pinion) : https://www.pololu.com/product/4754
