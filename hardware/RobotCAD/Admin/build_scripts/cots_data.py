"""Datasheet numbers for bought parts that calculations also need. One place, no SolidWorks imports, so
hand_calcs.py and fea.py read the same values the CAD part (build_500_cots.py) is built from."""

# RV-501: Pololu 4754, 37D 70:1 metal gearmotor with encoder, rated at 12 V (datasheet in kg.cm)
KGCM = 0.0981           # N.m per kg.cm
RV501_MOTOR = {
    "v_rated": 12.0,
    "stall_nm": 27 * KGCM,
    "cont_nm": 10 * KGCM,     # max recommended continuous load
    "inst_nm": 25 * KGCM,     # instantaneous limit before the gearbox is at risk
    "no_load_rpm": 150,
    "no_load_a": 0.2,
    "stall_a": 5.5,
}

# RV-554: Lee Spring LC 026EE 10S (front caster, x2); rate, lengths and wire are globals (SPRING_*)
RV554_SPRING = {"max_load_n": 8.72, "total_coils": 8.19}

# RV-541: 11.1 V 5200 mAh Li-ion pack, model 23148 (Only Batteries / Best Buy 14772851), LG ICR18650-B4 cells in
# 3S2P with PCB + polyswitch protection.
RV541_PACK = {
    "cells_s": 3,
    "cells_p": 2,
    "v_cutoff": 8.25,       # V, PCB cut-off
    "v_nom": 11.1,          # V
    "v_max": 12.6,          # V, full charge
    "capacity_ah": 5.2,
    "energy_wh": 56,
    "i_max_a": 7.0,         # A, max discharge (PCB / polyswitch limited)
    "i_charge_a": 5.2,      # A, max charge
    "mass_kg": 0.290,       # seller listing, 10.2 oz
}

# RV-542 / RV-543: Amass XT60-F / XT60-M (drawing V1.2). engage = assumed seated engagement of the female nose.
XT60 = {"w": 15.5, "h": 8.1, "f_len": 20.2, "m_len": 20.5, "shell": 16.0, "tail": 7.7, "engage": 8.0}

# RV-532 power board: the mechanical interface the electrical team designs to (the enclosure RV-321/322 sets it).
# Outline is the largest allowed board; holes are M3 (3.2 mm), 4 mm in from the edges, with no copper or parts
# within keepout_r of each hole centre. Heights are the tallest parts allowed above and below the board.
RV532_BOARD = {"max_x": 84.0, "max_y": 98.0, "t": 1.6, "holes_x": 76.0, "holes_y": 90.0, "hole_d": 3.2,
               "keepout_r": 3.5, "top_max": 25.0, "bottom_max": 3.0, "mass_g": 60}
