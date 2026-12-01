# RoamView: Power Analysis (as of 2026-12-01)

This estimate is built from datasheets. Validate it against readings from the three INA260 monitors (0x40 motor, 0x41 compute, 0x44 sensor).

**Source codes:**

- **D** — manufacturer datasheet or spec page.
- **M** — third-party measurement.
- **A** — allowance, used where no figure is published. Replace it once the part is chosen or measured.

**Changes since 2026-10-27:**

- The battery is chosen: an 11.1 V 5200 mAh 3S2P Li-ion pack with a 7 A protection circuit (section 5). The robot now runs from a 3S bus (8.25–12.6 V) instead of the 4S options (10.6–16.8 V).
- The drive numbers now use the parts in the CAD (`hardware/RobotCAD`): the Pololu #4754 70:1 gearmotor, 144 mm wheels and the 8.06 kg robot mass with this pack.
- The pack's 7 A limit sets a new firmware requirement on motor current (section 5).

---

## 1. Power architecture
![alt text](<Power Arch. 2026-10-27.drawio.png>)

> [!NOTE]
> The figure predates the battery choice. Its pack box (4S, 14.4 V, 10.6–16.8 V) and its pack-draw numbers are out of date; sections 2.3, 3 and 5 have the current values.

## 2. Component data

Components are grouped by the rail that supplies them.

> [!WARNING]
> The robot's mechanical parts are generic, and the team has not chosen the final parts yet. We assume the final parts will have **similar** electrical characteristics.

### 2.1 Buck A: compute rail (5 V)

| # | Component | Qty | Fed from | Supply | Current | Power | Src | Ref |
|---|---|---|---|---|---|---|---|---|
| 1 | Raspberry Pi 5, 8 GB | 1 | Buck A | 5 V (5.1 V / 5 A PD recommended) | — | idle 3.2–3.3 W; stress-ng 9.8 W | M | [1][2] |
| 2 | Pi 5 USB-A ports (total) | — | Buck A, via the Pi 5 | 5 V | 600 mA without a 5 A PD supply; 1.6 A with one | ≤ 3 W | D | [2] |
| 3 | Pi Camera Module 3 Wide (IMX708) | 1 | Buck A, via the Pi 5 | Pi CSI | not published | 0.5 W typ / 1.0 W max | A | [3] |

### 2.2 Buck B: sensor rail (5 V)

| # | Component | Qty | Fed from | Supply | Current | Power | Src | Ref |
|---|---|---|---|---|---|---|---|---|
| 4 | Luxonis OAK-D Pro W | 1 | Buck B | 5 V USB-C + Y-adapter | — | idle 2.5 W; 4 / 6 / 7.5 W (min / typ / max) | D | [4][5] |
| 5 | Waveshare D500 LiDAR | 1 | Buck B | 5 V (4.5–5.5 V) | 290 mA | 1.45 W | D | [6] |
| 6 | ESP32 MCU | 1 | Buck B | module 3.0–3.6 V; board fed 5 V | 30–68 mA at 240 MHz with radio off; 240 mA TX peak; supply ≥ 500 mA | 0.35 W typ / 0.5 W max | D | [7] |
| 7 | Hall encoder (on #4754) | 2 | Buck B | 3.5–20 V | ≤ 10 mA | ≤ 0.05 W each | D | [8] |
| 8 | VL53L4CD carrier | 4 | Buck B | 2.6–5.5 V | 25 mA typ / 40 mA peak each | 0.125 / 0.2 W each | D | [10] |
| 9 | DFRobot DFR0601 DC motor driver | 1 | Buck B (logic); pack (motor side) | motor input 6.5–37 V; logic 3.3 / 5 V | 12 A/ch continuous; 70 A for 100 ms; logic 15 mA; under-voltage cut-off 6.3 V | 0.075 W (logic) | D | [9] |
| 10 | INA260 | 3 | Buck B | 2.7–5.5 V | 310 µA typ | ≈ 0 | D | [11] |
| 11 | Pololu #2804 RC switch with relay (K2) | 1 | Buck B | 5 V | ≈ 100 mA with the relay on | 0.5 W | D | [15] |
| 12 | Recording and status LEDs | 2 | Buck B | 5 V | 20 mA each | 0.2 W | A | — |

### 2.3 Direct from the pack: no buck (10.8 V nominal, 8.25–12.6 V)

| # | Component | Qty | Fed from | Supply | Current | Power | Src | Ref |
|---|---|---|---|---|---|---|---|---|
| 13 | Pololu 37D 70:1 12 V gearmotor, #4754 | 2 | Pack, via the motor driver | 12 V nominal (PWM from the pack) | 0.2 A no-load; 5.5 A stall | 10 W max output; 52 % max efficiency at 3.2 kg·cm / 0.68 A | D | [8] |
| 14 | Panasonic CB1aF-P-12V relay (K1) | 1 | Pack | coil 12 V; must operate at 7 V | 92 mA at 10.8 V; 107 mA at 12.6 V (103 Ω coil + 15 Ω) | 1.0 W at 10.8 V; 1.35 W at 12.6 V | D | [14] |
| 15 | Pololu D36V50F5 buck | 2 | Pack | 5.5–50 V in; 5 V ±4 % out | 5.5 A (rated at 36 V in); 2–4 mA quiescent | efficiency 80–95 % | D | [12] |
| 16 | Pololu #5382 ideal diode | 2 | Pack | 4–60 V | 10 A | < 10 mΩ, so < 0.1 W at 3 A | D | [13] |
| 17 | Battery pack, 11.1 V 5200 mAh (model 23148) | 1 | — | 10.8 / 11.1 V working; 12.6 V full; 8.25 V cut-off | 7 A max discharge (PCB and polyswitch); 5.2 A max charge | 56 Wh | D | [16] |

The pack voltage stays above every pack-fed part's minimum. K1 sees 7.9 V across its coil at 9.0 V and 7.2 V at the 8.25 V cut-off, both above its 7 V must-operate. The bucks need 5.5 V and the DFR0601 cuts out at 6.3 V.

---

## 3. Load budget by mode

| Mode | Definition |
|---|---|
| Standby | Powered on; subsystems are up and idle, waiting for commands. |
| Autonomous | Autonomous scan: 0.3 m/s cruise, SLAM + Nav2 running, the OAK encodes video, live video and map data upload. Pi CPU at 75 %. |
| Teleop | Teleop walkthrough: up to 0.5 m/s, the Pi encodes H.264 720p30 in software. Pi CPU at 83 %. |
| Peak | Sizing case: every load at its maximum. Both motors climb a 5° ramp while accelerating at 0.5 m/s² at 0.5 m/s. K1 coil at 12.6 V. |

### Raspberry Pi 5 power

Pi power is modelled as a linear function of CPU load, anchored at the idle and stress-ng measurements in [1]:

$$P_{Pi}(u) = 3.3 + (9.8 - 3.3)\,u \;\; \text{W}, \quad u = \text{CPU load}$$

| Mode | $u$ | $P_{Pi}$ (W) |
|---|---|---|
| Standby | 0 (idle) | $3.3 + 6.5 \times 0 = 3.30$ |
| Autonomous | 0.75 | $3.3 + 6.5 \times 0.75 = 8.18$ |
| Teleop | 0.83 | $3.3 + 6.5 \times 0.83 = 8.70$ |
| Peak | 1.00 | $3.3 + 6.5 \times 1.00 = 9.80$ |

### Load table (power at each load)

Values are in W unless marked A (current) or % (loss). Drive motor figures come from section 4.

| Load | Rail | Standby (W) | Autonomous (W) | Teleop (W) | Peak (W) |
|---|---|---|---|---|---|
| Raspberry Pi 5 | A | 3.30 | 8.18 | 8.70 | 9.80 |
| Camera Module 3 Wide | A | 0 | 0.50 | 0.50 | 1.00 |
| **Buck A output** | | **3.30 (0.66 A)** | **8.68 (1.74 A)** | **9.20 (1.84 A)** | **10.80 (2.16 A)** |
| OAK-D Pro W | B | 2.50 | 6.00 | 6.00 | 7.50 |
| D500 LiDAR | B | 1.45 | 1.45 | 1.45 | 1.45 |
| ESP32 MCU | B | 0.35 | 0.35 | 0.35 | 0.50 |
| Encoders × 2 | B | 0.10 | 0.10 | 0.10 | 0.10 |
| VL53L4CD × 4 | B | 0.50 | 0.50 | 0.50 | 0.80 |
| INA260 × 3 | B | 0.01 | 0.01 | 0.01 | 0.01 |
| DFR0601 logic | B | 0.08 | 0.08 | 0.08 | 0.08 |
| LEDs | B | 0.20 | 0.20 | 0.20 | 0.20 |
| RC receiver | B | 0.30 | 0.30 | 0.30 | 0.30 |
| K2 relay (energised) | B | 0.50 | 0.50 | 0.50 | 0.50 |
| **Buck B output** | | **5.98 (1.20 A)** | **9.48 (1.90 A)** | **9.48 (1.90 A)** | **11.43 (2.29 A)** |
| Buck A + B input (efficiency 0.90) | pack | 10.31 | 20.18 | 20.76 | 24.70 |
| K1 coil + 15 Ω resistor | pack | 0.99 | 0.99 | 0.99 | 1.35 |
| Drive motors × 2 (via DFR0601, efficiency 0.95) | pack | 0 | 3.00 | 3.45 | 17.40 |
| Buck quiescent × 2 | pack | 0.12 | 0.12 | 0.12 | 0.12 |
| Wiring, fuse, diode and pack protection loss | pack | +2 % | +2 % | +2 % | +2 % |
| **Total from the pack** | | **11.6** | **24.7** | **25.8** | **44.5** |
| Pack current at 10.8 V | | 1.08 A | 2.29 A | 2.39 A | 4.12 A |
| Pack current at 9.0 V (near empty) | | 1.29 A | 2.75 A | 2.87 A | 4.94 A |

Energy split in autonomous mode: the 5 V electronics take 83 %, the motors about 12 % and the K1 coil about 4 %. **The electronics, not the drive, set the battery size.**

---

## 4. Drive motor operating points (Pololu #4754 data)

$$F = C_{rr}\,m g + m a + m g \sin\theta,\qquad T = \frac{F\,r}{2},\qquad I = I_0 + \frac{T}{k_t},\qquad V = I R + k_e\,\omega,\qquad P_{pack} = \frac{2\,V I}{\eta_{drv}}$$

**Inputs:**

- Mass $m = 8.06$ kg, from the CAD (RV-100 with the 290 g pack).
- Wheel radius $r = 0.072$ m (goBILDA Wasteland, 144 mm).
- Rolling resistance $C_{rr} = 0.02$ (A).
- Driver efficiency $\eta_{drv} = 0.95$ (A).

**Motor constants**, fitted to the #4754 no-load (150 rpm, 0.2 A) and stall (27 kg·cm, 5.5 A) points at 12 V [8]:

- $R = 12/5.5 = 2.18\ \Omega$
- $k_t = 0.500$ N·m/A
- $k_e = 0.736$ V·s/rad

The fit gives 44 % efficiency at the point where Pololu quotes 52 %, so it is about 15 % conservative.

| Case | Wheel speed (rpm) | Torque per motor (kg·cm) | Current per motor (A) | $V_{eff}$ (V) | Pack power, both motors (W) |
|---|---|---|---|---|---|
| Cruise 0.3 m/s, flat | 40 | 0.58 | 0.31 | 3.8 | 2.5 |
| Cruise 0.5 m/s, flat | 66 | 0.58 | 0.31 | 5.8 | 3.8 |
| 0.5 m/s² acceleration at 0.5 m/s | 66 | 2.06 | 0.60 | 6.4 | 8.2 |
| 5° ramp at 0.3 m/s | 40 | 3.11 | 0.81 | 4.8 | 8.3 |
| 5° ramp at 0.5 m/s | 66 | 3.11 | 0.81 | 6.9 | 11.7 |
| 5° ramp + 0.5 m/s² at 0.5 m/s | 66 | 4.59 | 1.10 | 7.5 | 17.4 |
| Stall at 12.6 V (full pack) | 0 | 27 | 5.8 | 12.6 | 146 (11.6 A) |

Every normal case needs at most 7.5 V at the motor, so the drive keeps full speed and torque down to the 8.25 V cut-off. The 12 V motors never see more than 12.6 V, so the PWM cap the 4S pack needed is gone.

**Averages used in the load budget (A):**

- Autonomous: 2.5 W × 80 % of the time moving × 1.5 for turns, thresholds and caster scrub = **3.0 W**.
- Teleop: 3.8 W × 60 % of the time moving × 1.5 = **3.45 W**.

**Pololu limits [8]:** continuous load ≤ 10 kg·cm and current ≤ 25 % of stall (≈ 1.4 A). The worst normal case (4.59 kg·cm, 1.10 A) is within both.

**Against the proposal (spec 3):** the proposal assumed 12–40 W for the motors at 12 V. The datasheet-based figure is 3–3.5 W on average and 17.4 W at the 5° + acceleration limit. 40 W is reached only near stall.

---

## 5. Battery: chosen pack and runtime

### The pack [16]

| | Value |
|---|---|
| Product | 11.1 V Lithium Ion Battery Pack (5200 mAh) with Protection IC, model 23148 (Best Buy web code 14772851, sold by Only Batteries) |
| Cells | 6 × LG ICR18650-B4 2600 mAh, 3S2P |
| Voltage (working / full / cut-off) | 10.8–11.1 / 12.6 / 8.25 V |
| Capacity | 5.2 Ah |
| Energy | 56 Wh |
| Usable energy (85 %, spec 3 reserve) [19] | 47.6 Wh |
| Protection | PCB at 7 A (overcharge, overdischarge, short circuit) and a 7 A polyswitch (wrong polarity, max discharge) |
| Max discharge | 7 A, set by the protection |
| Max charge current | 5.2 A |
| Leads | 6 in, 16 AWG, bare (the team adds an XT60) |
| Size and mass | 76 × 64 × 38 mm, 290 g |

### Runtime and current by mode

| Mode | Pack power | Runtime on 47.6 Wh | C-rate at 10.8 V | Current at 9.0 V | Headroom to the 7 A limit |
|---|---:|---:|---:|---:|---:|
| Standby | 11.6 W | 4.1 h | 0.21 C | 1.29 A | 5.7 A |
| Autonomous | 24.7 W | 1.9 h | 0.44 C | 2.75 A | 4.3 A |
| Teleop | 25.8 W | 1.8 h | 0.46 C | 2.87 A | 4.1 A |
| Peak, sustained | 44.5 W | 1.1 h | 0.79 C | 4.94 A | 2.1 A |

The pack covers every mode with margin. An autonomous scan of 30 minutes uses about a quarter of the usable energy.

### Required pack energy (Wh)

| Runtime | Autonomous, 24.7 W | Teleop, 25.8 W | Peak, 44.5 W sustained |
|---|---|---|---|
| 5 min | 2.1 | 2.2 | 3.7 |
| 10 min | 4.1 | 4.3 | 7.4 |
| 15 min | 6.2 | 6.5 | 11.1 |
| 30 min | 12.4 | 12.9 | 22.2 |

To convert to amp-hours: Ah = Wh ÷ 10.8 V.

### The 7 A limit

The pack's protection, not the wiring, now sets the maximum current. If it trips, the whole robot loses power, the Pi included.

- At the peak case the pack supplies 4.9 A near empty. The protection allows 7 A, so normal driving leaves about 2 A of margin.
- The electronics alone draw up to 3.0 A at 9.0 V. That leaves about 4.0 A (36 W) for both motors.
- One stalled motor draws 5.8 A at full charge. With the electronics that is about 8 A, over the limit. Two stalled motors draw 11.6 A.

So the firmware has to limit motor current well below the motor's own stall current. Cut or fold back the motors when the motor INA260 (0x40) reads more than 3.5 A for more than about 50 ms, and ramp PWM so a start or reversal cannot spike past it. The pack's trip delay is not published, so measure it on the bench before trusting that window. The fuse and E-stop do not protect against this, because a trip happens below any fuse rating.

### Charging

The pack accepts up to 5.2 A. The dock charger is 3S CC/CV at 12.6 V and ≤ 2 A (A), which charges it from empty in about 3 h.

---

## References

1. J. Geerling, measurements of Pi 5 idle and stress-ng power (C1 stepping, 4/8 GB: idle 3.2–3.3 W, stress-ng 9.8 W) — https://jeffgeerling.com/node/3401
2. Raspberry Pi, *USB Power Delivery on Raspberry Pi 5* (white paper RP-009856): 5 V / 5 A PDO, 600 mA / 1.6 A USB limits, 5 V / 3 A assumed without PD — https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-009856-WP-1-USB%20Power%20delivery%20on%20Raspberry%20Pi%205.pdf
3. Raspberry Pi Camera Module 3 product page (no power specification) — https://raspberrypi.com/products/camera-module-3 ; for scale, an Arducam IMX708 USB 3.0 module (which includes an ISP bridge) is rated 0.75–1.36 W — https://www.arducam.com/product/arducam-12mp-imx708-motorized-focus-usb-3-0-camera-module-b0474/
4. Luxonis, OAK-D Pro W hardware documentation (power consumption up to about 7.5 W; Y-adapter required for the IR projector and LED) — https://docs.luxonis.com/projects/hardware/en/latest/pages/DM9098prow
5. Luxonis, OAK-D Pro datasheet (DigiKey copy): power 4 / 6 / 7.5 W, idle 2.5 W — https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/6222/OAK%20D%20Pro.pdf
6. Waveshare, D500 LiDAR Kit wiki and product page: 5 V, 290 mA, 1.45 W — https://waveshare.com/wiki/D500_LiDAR_Kit · https://www.waveshare.com/product/modules/sensors/d500-lidar-kit.htm
7. Espressif, ESP32-WROOM-32E/UE datasheet — https://www.espressif.com/sites/default/files/documentation/esp32-wroom-32e_esp32-wroom-32ue_datasheet_en.pdf ; current table reproduced at https://mischianti.org/esp32-practical-power-saving-manage-wifi-and-cpu-1/
8. Pololu, 70:1 Metal Gearmotor 37Dx70L 12 V with 64 CPR encoder (helical pinion), #4754 (specs, encoder current, load limits) — https://www.pololu.com/product/4754 · https://www.pololu.com/product/4754/specs
9. DFRobot, DFR0601 wiki — https://wiki.dfrobot.com/DFR0601 ; protection thresholds — https://littlebirdelectronics.com.au/products/dual-channel-dc-motor-driver-12a
10. Pololu, VL53L4CD carrier #3692 — https://pololu.com/product/3692 ; ST VL53L4CD datasheet — https://pololu.com/file/0J2060/vl53l4cd.pdf
11. Texas Instruments, INA260 — https://www.ti.com/product/INA260
12. Pololu, D36V50F5 #4091 — https://www.pololu.com/product/4091 · https://www.pololu.com/product/4091/specs
13. Pololu, ideal diode #5382 — https://www.pololu.com/product/5382
14. Panasonic, CB1aF-P-12V (ACB32101) — https://industry.panasonic.com/ap/en/products/control/relay/vehicle/number/acb32101 ; must-operate voltage and switching voltage (DigiKey, CB series) — https://azcus.digikey.com/en/products/detail/panasonic-electric-works/CB1A-12V/647008
15. Pololu, RC Switch with Relay user's guide §5.1 — https://www.pololu.com/docs/0J60/5.1 ; 5 V relay 63 Ω / 80 mA — https://www.pololu.com/category/135/line-sensors
16. Only Batteries via Best Buy Canada, *11.1 Volt Lithium Ion Battery Pack (5200 mAh) with Protection IC*, model 23148 (cells, voltages, 56 Wh, 7 A PCB and polyswitch, 5.2 A charge, 76 × 64 × 38 mm, 290 g, 16 AWG leads) — https://www.bestbuy.ca/en-ca/product/11-1-volt-lithium-ion-battery-pack-5200-mah-with-protection-ic/14772851

**Further reading: Battery background**

17. Battery University, *BU-302: Series and Parallel Battery Configurations* (what "3S2P" means; links to BU-803a on cell matching and balancing) — https://batteryuniversity.com/article/bu-302-series-and-parallel-battery-configurations
18. Adafruit, *Li-Ion & LiPoly Batteries* (voltages, protection circuitry, multi-cell packs, charging) — https://learn.adafruit.com/li-ion-and-lipoly-batteries
19. G. Plett, University of Colorado Boulder, *Algorithms for Battery Management Systems* (Coursera, 5 courses; SOC and SOH estimation, balancing) — https://www.coursera.org/specializations/algorithms-for-battery-management-systems
20. Texas Instruments, *Battery Management Deep Dive* (free videos: chargers, fuel gauging, protection, cell balancing) — https://training.ti.com/battery-management-deep-dive-technical-training
