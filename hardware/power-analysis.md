# RoamView: Power Analysis (last update: 2026-12-01)

Estimate of RoamView's power consumption and battery runtime. 

Reference to parts are found in `hardware/RobotCAD/Drawings/RV-100_BOM.xlsx`. 

**code designation:**
- **D** — manufacturer datasheet or spec page.
- **M** — third-party measurement.
- **A** — assumption.

---

## 1. Power architecture

![Power architecture](power_architecture.png)


## 2. Components

### 2.1 Loads

| BOM | Component | Qty | Rail | Supply | Datasheet draw | Src | Ref |
|---|---|---|---|---|---|---|---|
| RV-521 | Raspberry Pi 5  | 1 | Buck A | 5 V, 5 A USB-C | idle 3.3 W; full CPU load (stress-ng) 9.8 W | M | [1][2] |
| RV-511, RV-514 | Luxonis OAK-D Pro W, powered through the Y-adapter | 1 | Buck B | 5 V USB-C | idle 2.5 W; 4 / 6 / 7.5 W (min / typ / max) | D | [3] |
| RV-512 | LDROBOT STL-19P (D500) LiDAR | 1 | Buck B | 5 V (4.5–5.5 V) | 290 mA working, 1.45 W | D | [4] |
| RV-522 | ESP32-WROOM-32E dev board | 1 | Buck B | 5 V in, 3.3 V module | Wi-Fi RX 112–118 mA; TX 239 mA average, 379 mA peak (802.11b, 19.5 dBm) | D | [5] |
| RV-513 | VL53L4CD ToF breakout (Adafruit 5396) | 4 | Buck B | 3–5 V (2.8 V on-board regulator) | 22 mA typ / 24 mA max while ranging, each | D | [6] |
| RV-501 | Pololu 37D 70:1 12 V gearmotor with encoder (#4754) | 2 | Drive-train | 12 V nominal, PWM from the pack | 0.2 A no-load; 5.5 A stall; encoder about 10 mA at 5 V | D  | [7] |

### 2.2 Power path

| BOM | Component | Rating | Src | Ref |
|---|---|---|---|---|
| RV-541 | Battery: 11.1 V 5200 mAh Li-ion, 3S2P LG ICR18650-B4 | 8.25–12.6 V; 56 Wh; 7 A max discharge (PCB and polyswitch) | D | [10] |
| RV-531 | DFRobot DFR0601 dual motor driver | 6.5–37 V in; 12 A per channel; under-voltage cut-off 6.3 V | D | [8] |
| RV-532 | 2 × Pololu D36V50F5 5 V buck, on the power board | 5.5–50 V in; 5.5 A out; 90–93 % efficient at 12 V in, 0.5–2.5 A out; 4 mA quiescent | D | [9] |
| RV-551 | E-stop, 2 NC contacts | breaks the motor branch only; no draw | D | [11] |

The pack's range (8.25–12.6 V) sits inside every input range above. The 12 V motors never see more than 12.6 V, so no PWM cap is needed.

---

## 3. Load budget by mode

| Mode | Definition |
|---|---|
| Standby | Powered on and idle, waiting for commands. Sensors running. |
| Autonomous | Scan at 0.3 m/s with SLAM and Nav2 running and the OAK encoding video. Pi CPU at 75 %. |
| Teleop | Driven at up to 0.5 m/s while the Pi encodes H.264 720p30. Pi CPU at 83 %. |
| Peak | Sizing case: every load at its maximum, both motors climbing a 5° ramp while accelerating at 0.5 m/s² at 0.5 m/s. |

Pi power is taken as linear in CPU load $u$ between the measured idle and full-load points [1]:

$P_{Pi} = 3.3 + 6.5\,u$ W. 


| Load | Rail | Standby (W) | Autonomous (W) | Teleop (W) | Peak (W) |
|---|---|---|---|---|---|
| Raspberry Pi 5 | A | 3.30 | 8.18 | 8.70 | 9.80 |
| **Buck A output** | | **3.30 (0.66 A)** | **8.18 (1.64 A)** | **8.70 (1.74 A)** | **9.80 (1.96 A)** |
| OAK-D Pro W | B | 2.50 | 6.00 | 6.00 | 7.50 |
| STL-19P LiDAR | B | 1.45 | 1.45 | 1.45 | 1.45 |
| ESP32 board (Wi-Fi on) | B | 0.59 | 1.20 | 1.20 | 1.90 |
| VL53L4CD × 4 | B | 0.44 | 0.44 | 0.44 | 0.48 |
| Motor encoders × 2 | B | 0.10 | 0.10 | 0.10 | 0.10 |
| **Buck B output** | | **5.08 (1.02 A)** | **9.19 (1.84 A)** | **9.19 (1.84 A)** | **11.43 (2.29 A)** |
| Buck A + B input | pack | 9.31 | 18.88 | 19.45 | 23.08 |
| Drive motors × 2 (section 4) | pack | 0 | 3.00 | 3.45 | 17.40 |
| **Total from the pack (+2 %)** | | **9.5** | **22.3** | **23.4** | **41.3** |
| Pack current at 10.8 V nominal | | 0.88 A | 2.07 A | 2.16 A | 3.82 A |
| Pack current at 9.0 V (near empty) | | 1.06 A | 2.48 A | 2.59 A | 4.59 A |



---

## 4. Drive motors (Pololu #4754)

$$F = C_{rr}\,m g + m a + m g \sin\theta,\qquad T = \frac{F\,r}{2},\qquad I = I_0 + \frac{T}{k_t},\qquad V = I R + k_e\,\omega,\qquad P_{pack} = \frac{2\,V I}{\eta_{drv}}$$

Inputs: 
- Roamview's worst-case mass assumption $m = 8.06$ kg; 
- wheel radius $r = 0.072$ m (RV-503, 144 mm); 
- rolling resistance $C_{rr} = 0.02$ (A); 
- driver efficiency $\eta_{drv} = 0.95$ (A).

Motor constants, fitted to the 12 V no-load (150 rpm, 0.2 A) and stall (27 kg·cm, 5.5 A) points [7]: $R = 2.18\ \Omega$, $k_t = 0.500$ N·m/A, $k_e = 0.736$ V·s/rad. 

| Case | Wheel speed (rpm) | Torque per motor (kg·cm) | Current per motor (A) | Motor voltage (V) | Pack power, both motors (W) |
|---|---|---|---|---|---|
| Cruise 0.3 m/s, flat | 40 | 0.58 | 0.31 | 3.8 | 2.5 |
| Cruise 0.5 m/s, flat | 66 | 0.58 | 0.31 | 5.8 | 3.8 |
| 0.5 m/s² acceleration at 0.5 m/s | 66 | 2.06 | 0.60 | 6.4 | 8.2 |
| 5° ramp at 0.5 m/s | 66 | 3.11 | 0.81 | 6.9 | 11.7 |
| 5° ramp + 0.5 m/s² at 0.5 m/s | 66 | 4.59 | 1.10 | 7.5 | 17.4 |
| Stall at 12.6 V (full pack) | 0 | 27 | 5.8 | 12.6 | 146 (11.6 A) |

**Mode averages (A)**: 
- autonomous 2.5 W × 80 % of the time moving × 1.5 for turns, thresholds and caster scrub = 3.0 W; 
- teleop 3.8 W × 60 % × 1.5 = 3.45 W.

The worst normal case (4.59 kg·cm, 1.10 A) is within Pololu's continuous limits of 10 kg·cm and about 1.4 A (25 % of stall) [7]. It needs 7.5 V at the motor, so full speed and torque hold down to the 8.25 V cut-off.

---

## 5. Battery and runtime

| RV-541 | Value |
|---|---|
| Pack | 11.1 V 5200 mAh Li-ion, 6 × LG ICR18650-B4 in 3S2P |
| Voltage | 10.8–11.1 V working. 12.6 V full. 8.25 V cut-off |
| Energy | 56 Wh; 47.6 Wh usable with a 15 % reserve (A) |
| Current | 7 A max discharge (PCB and polyswitch); 5.2 A max charge |
| Leads, size, mass | 6 in 16 AWG bare leads; 76 × 64 × 38 mm; 290 g |

| Mode | Pack power | Runtime on 47.6 Wh | C-rate | Margin to 7 A at 9.0 V |
|---|---:|---:|---:|---:|
| Standby | 9.5 W | 5.0 h | 0.17 C | 5.9 A |
| Autonomous | 22.3 W | 2.1 h | 0.40 C | 4.5 A |
| Teleop | 23.4 W | 2.0 h | 0.42 C | 4.4 A |
| Peak, sustained | 41.3 W | 1.2 h | 0.74 C | 2.4 A |

### 7 A protection limit

The pack's protection, not the wiring or fuses, sets the maximum current. If it trips, the whole robot loses power, the Pi included.

- Normal driving stays under 4.6 A, leaving at least 2.4 A of margin.
- One stalled motor draws 5.8 A at full charge. Add the electronics (up to 2.6 A at 9.0 V) and the total is about 8.4 A, over the limit.

The control software logic must ideally stop a stall before the battery does. Note that DFR0601 has no current sensing, so the ESP32 must detect motors stall conditions. 

### Charging

The dock charger is 3S CC/CV charging profile. The rest is TBD.

---

## References

1. J. Geerling, Raspberry Pi 5 power measurements (idle 3.2–3.3 W, stress-ng 9.8 W) — https://jeffgeerling.com/node/3401
2. Raspberry Pi, *Raspberry Pi 5 product brief* (RP-008348): 5 V / 5 A USB-C supply — `hardware/datasheets/RP-008348-DS-6-raspberry-pi-5-product-brief.pdf`
3. Luxonis, *OAK-D Pro datasheet* (DM9098), section 4.2: 5 V supply, 4 / 6 / 7.5 W, 2.5 W idle — `hardware/datasheets/OAK-D-Pro_Datasheet.pdf`
4. LDROBOT, *STL-19P datasheet* v1.0: 4.5–5.5 V, 290 mA working current — `hardware/datasheets/LDROBOT_STL-19P_Datasheet_EN_v1.0.pdf`
5. Espressif, *ESP32-WROOM-32E datasheet*, table 16 (Wi-Fi currents) — `hardware/datasheets/esp32-wroom-32e_esp32-wroom-32ue_datasheet_en.pdf`
6. ST, *VL53L4CD datasheet* (DS13812 rev 8), table 14: 22 / 24 mA active ranging — https://www.st.com/resource/en/datasheet/vl53l4cd.pdf ; Adafruit 5396 breakout (3–5 V, 2.8 V regulator) — https://www.adafruit.com/product/5396
7. Pololu, 70:1 Metal Gearmotor 37Dx70L 12 V with 64 CPR encoder, #4754 (specs and load limits) — https://www.pololu.com/product/4754 · https://www.pololu.com/product/4754/specs
8. DFRobot, *DFR0601 dual-channel DC motor driver* — https://wiki.dfrobot.com/DFR0601
9. Pololu, D36V50F5 5 V 5.5 A step-down regulator #4091 (specs and efficiency graph) — https://www.pololu.com/product/4091 · https://www.pololu.com/product/4091/specs
10. Only Batteries via Best Buy Canada, *11.1 Volt Lithium Ion Battery Pack (5200 mAh) with Protection IC*, model 23148 — https://www.bestbuy.ca/en-ca/product/11-1-volt-lithium-ion-battery-pack-5200-mah-with-protection-ic/14772851
11. Excel Cell Electronic, ECS-22RE1RM2Q-020Q emergency stop (RV-551) — https://www.digikey.ca/short/dzrtzrb4
