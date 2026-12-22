"""US Letter page layout for RV-532 rev 1.0: which A3 block goes to which Letter page, and where.

Source rectangles are in the A3 sheet coordinates written by build_rv532.py. 'to' is the
top-left corner on the Letter page (279.4 x 215.9 mm; keep clear of the title block at
x > 156, y > 172).
"""

# page key -> (file name, sheet name, title)
PAGES = {
    "pwr1": ("Power.kicad_sch", "Power 1: pack input, regulators", "RV-532 Power 1: pack input, fuse, regulators"),
    "pwr2": ("Power_Motor.kicad_sch", "Power 2: motor relay", "RV-532 Power 2: #2804 motor relay, E-stop, VMOT"),
    "esp1": ("ESP32_IO.kicad_sch", "ESP32 1: MCU, encoders", "RV-532 ESP32 1: DevKit, encoders, TCA9534, IMU"),
    "esp2": ("ESP32_Sensors.kicad_sch", "ESP32 2: sensors", "RV-532 ESP32 2: bumpers, E-stop, cliff sensors"),
    "esp3": ("ESP32_Motors.kicad_sch", "ESP32 3: motor driver, Pi", "RV-532 ESP32 3: DFR0601, motors, Pi UART"),
    "bms1": ("BMS.kicad_sch", "BMS 1: BQ40Z80 gauge", "RV-532 BMS 1: BQ40Z80 gauge, supply, programming"),
    "bms2": ("BMS_Pack.kicad_sch", "BMS 2: pack, sense", "RV-532 BMS 2: pack, cell filters, current sense"),
    "bms3": ("BMS_FETs.kicad_sch", "BMS 3: protection FETs", "RV-532 BMS 3: CHG/DSG protection FETs"),
    "dock1": ("Docking.kicad_sch", "Docking 1: robot", "RV-532 Docking 1: robot charge input"),
    "dock2": ("Docking_Dock.kicad_sch", "Docking 2: RV-600 dock", "RV-532 Docking 2: RV-600 dock (off-board)"),
}

# source sheet -> regions (first match wins)
REGIONS = {
    "Power.kicad_sch": [
        dict(rect=(15, 30, 176, 86), page="pwr1", to=(12, 15)),
        dict(rect=(128, 55, 300, 205), page="pwr2", to=(12, 10)),
        dict(rect=(298, 30, 415, 140), page="pwr1", to=(12, 77)),
    ],
    "ESP32_IO.kicad_sch": [
        dict(rect=(15, 30, 154, 85), page="esp3", to=(12, 15)),
        dict(rect=(15, 85, 154, 124), page="esp3", to=(12, 74)),
        dict(rect=(15, 124, 154, 195), page="esp3", to=(12, 117)),
        dict(rect=(154, 30, 248, 195), page="esp1", to=(12, -40)),
        dict(rect=(248, 30, 314, 114), page="esp1", to=(110, 15)),
        dict(rect=(248, 114, 314, 155), page="esp1", to=(180, 15)),
        dict(rect=(314, 30, 412, 119), page="esp2", to=(12, 15)),
        dict(rect=(314, 119, 412, 195), page="esp2", to=(114, 15)),
        dict(rect=(15, 195, 255, 256), page="esp2", to=(12, 108)),
        dict(rect=(255, 195, 412, 256), page="esp1", to=(12, 104)),
    ],
    "BMS.kicad_sch": [
        dict(rect=(15, 30, 106, 122), page="bms2", to=(12, 15)),
        dict(rect=(106, 30, 192, 122), page="bms2", to=(103, 15)),
        dict(rect=(192, 30, 302, 178), page="bms1", to=(12, 15)),
        dict(rect=(302, 30, 415, 122), page="bms1", to=(124, 15)),
        dict(rect=(302, 122, 415, 178), page="bms1", to=(124, 109)),
        dict(rect=(15, 122, 192, 178), page="bms2", to=(12, 109)),
        dict(rect=(19, 178, 272, 256), page="bms3", to=(13, 15)),
    ],
    "Docking.kicad_sch": [
        dict(rect=(15, 30, 232, 102), page="dock1", to=(12, 15)),
        dict(rect=(15, 102, 232, 162), page="dock1", to=(12, 93)),
        dict(rect=(15, 162, 205, 242), page="dock2", to=(12, 15)),
        dict(rect=(205, 162, 352, 242), page="dock2", to=(12, 100)),
        dict(rect=(15, 242, 415, 256), page="dock2", to=(12, 172)),
    ],
}

# blocks whose dashed rectangle spans two regions: drop the old rectangle/title, draw these
DROP_TEXT = {
    "ESP32_IO.kicad_sch": ["I2C BUS: CLIFF SENSORS, I/O EXPANDER, IMU (INA260s ON POWER SHEET)"],
    "Docking.kicad_sch": ["DOCK RV-600: CHARGER, HALL SENSES ROBOT MAGNET, POLES LIVE ONLY WHEN DOCKED (OFF-BOARD)"],
}
DROP_RECT_START = {
    "ESP32_IO.kicad_sch": [(20, 196)],
    "Docking.kicad_sch": [(20, 166)],
}
NEW_BLOCKS = {  # page -> (title, x0, y0, x1, y1) in Letter coordinates
    "esp2": [("I2C BUS: PULL-UPS (DNP) + CLIFF SENSOR CONNECTORS", 12, 108, 252, 168)],
    "esp1": [("I2C: TCA9534 XSHUT EXPANDER + MPU-6050 IMU", 12, 104, 168, 164)],
    "dock2": [("DOCK RV-600 (1/2): CHARGER, LDO, HALL SENSOR (OFF-BOARD)", 12, 15, 212, 95),
              ("DOCK RV-600 (2/2): GATE DRIVE, P-FET, POLES (OFF-BOARD)", 12, 100, 155, 170)],
}

# net names for wires cut at a region edge: (round x, round y) in source coords -> net
CUT_NAMES = {
    "Power.kicad_sch": {(175, 60): "VBUS", (300, 60): "VBUS"},
    "ESP32_IO.kicad_sch": {},
    "BMS.kicad_sch": {},
    "Docking.kicad_sch": {},
}
