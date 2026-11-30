# Prompt: size the operating theatre airflows, outdoor air, pressure and reheat (AIGH IP, MOT and DSOT)

Copy everything below the line into the new session. It works on the repository `mvsimioni/sandbox`, branch
`claude/aigh-inpatient-acmv-v4qo62`. If the session cannot open the repository, ask Marcus for the R22 issue zip and the registers listed
below.

---

## Goal

For each of the 24 operating rooms, and the rooms of their suites, calculate and report:
- the supply airflow in each mode;
- the outdoor air;
- the pressure offset;
- the AHU duty;
- the cooling and reheat needed to hold the room conditions.

The scope:
- **MOT** (MSOT, L5): 12 operating rooms.
- **DSOT** (L6 pods 2 to 4): 12 operating rooms.
- **Suite rooms on the same units:** sterile hold and prep, anaesthetic prep, scrub, clean up and dirty utility, isolation anterooms and
  clean corridors.

Deliverables:
- a calculation workbook (formulas, with sources);
- a short Word report in the format of the ME-0274 reply;
- the list of points for Marcus.

Marcus Simioni is the engineer. The method below is his, recorded in the decisions register. Apply it as written and do not change it.
Ask him anything it does not settle.

## Where to pick up the information

| What | Where (repository) | Original source |
|---|---|---|
| Operating rooms: targets by mode (summary) | `out/issue/DRAFT_2026-11-27_R22/AIGH_IP_OT_Room_Target_Criteria.xlsx` | compiled from the rows below |
| Schedule of modes per room: supply, outdoor air and pressure in normal, set-back and single pass | `out/registers/mot_theatre_rooms.csv`; source text in the D22 input `out/loads/inputs/D22.json` (`sources`, ids `MOT-<room>`) | MOT NSC air-side schematics IP-BH-16050 to 16066 rev 0A (Corr 2) |
| HEPA terminals: tag, module size, face area, Max Air Flow, Max Face Velocity | `out/registers/mot_hepa_terminals.csv` | HEPA Terminal Schedule SCH035 (MOT NSC, Corr 3) |
| Face velocity requirement | `out/registers/mot_face_velocity.csv` | MOT NSC Tech Spec for ACMV Services (Corr 3), TS/ACMV/54 cl. 1.17.4 e) |
| Airflow per theatre (face area × velocity, comparisons) | `out/registers/mot_ot_airflow.csv` | calculated |
| MOT AHU schedule: supply, outdoor air min/max, cooling, reheat, coil EAT/LAT | `out/registers/mot_ahu_schedule.csv` | Overall AC Equipment Schedule SCH005 (MOT NSC, Corr 2) |
| Unit of each room | `out/registers/mot_ahu_crossref.csv`; D22 workbook Airflow sheet | MOT AHU cross-reference workbook (D-038, D-059) |
| HFDS criteria | `out/registers/hfds_criteria.csv`: T.1.1.1.1 row 24 (p39); T.1.1.3.7 (p71); T.1.1.3.1 pressure list | HFDS Mechanical reverse brief |
| DD Booklet criteria | `out/registers/criteria.csv`: MSOT Batch 1 p132, DSOT Batch 1 p111 | DD Booklets |
| Room area, height, perimeter | `out/registers/dpa_rooms.csv`, `soa_rooms.csv`, `rls_ceiling_heights.csv`, `room_polygons_L05.csv` / `_L06.csv`; ceiling heights by room in `AIGH_IP_Ceiling_Heights_RLS_RDS.xlsx` | DPA, SOA, room layout sheets, zoning |
| Room loads (people, lighting, equipment, envelope) | R22 D22 workbook: Room Information, Envelope | as cited in the workbook |
| Current results | R22 D22 workbook: Criteria, Airflow, Pressure, AHU, Flow Balance | `AIGH_C2_D22_Major_Operating_Theatre_Thermal_Load_Calc_RevA.xlsx` |
| Decisions | `out/qa/decisions_needed.md`: D-005, D-028, D-032, D-035, D-039, D-057, D-058, D-065, D-110, D-111 | Marcus's rulings |

## Room conditions

| Room | Temperature | RH | Pressure | Air changes (min, outdoor / total) | Filtration |
|---|---|---|---|---|---|
| Operating room | 18–25 °C, adjustable by the surgeon | 60 % max. Lower limit 40 % (HFDS) or 30 % (Booklet): open, ask Marcus | +25 Pa in every mode | 5 / 25 (HFDS, Booklet); the MOT NSC airflows govern and are far higher | MERV 8 & 15 at the AHU; laminar-flow ceiling with HEPA (one 2.8 × 2.8 or 3.2 × 3.2 m module) |
| Isolation operating room (MSOT 04.02.05 and 04.02.06) | 18–25 °C | 60 % max | +25 Pa (NSC and Booklet). The name says "NP": confirm with Marcus | 25 / 25, single pass | HEPA, air class 4 |
| Sterile hold and prep | 20–24 °C | 30–60 % | +35 Pa (+30 Pa for isolation) | 2 / 25 (isolation 25 / 25, single pass) | HEPA |
| Anaesthetic prep | 18–25 °C | 30–60 % | +15 Pa (−5 Pa for isolation) | 3 / 15 (isolation 15 / 15, single pass) | MERV 15 |
| Scrub | 18–25 °C | 40–60 % | Positive (no value printed: D-065) | 3 / 15 | MERV 8 & 15 |
| Clean up and dirty utility | 20–24 °C | ≤ 60 % | −5 Pa | 2 / 20, single pass | MERV 15 |
| Isolation anterooms | 18–25 °C | 30–60 % | Staff ante +35 Pa; patient ante −5 Pa | 15 / 15, single pass | HEPA (staff) / MERV 15 (patient) |
| Clean corridor / patient corridor | 24 ± 1 °C | 65 % max | Neutral | 2 / 7 and 2 / 4 | MERV 8 & 15 |

Design conditions:
- Outdoor 32 °C DB / 26 °C WB (80.3 kJ/kg).
- Room loads with a 15 % safety factor.

Sizing conditions:
- **Cooling and airflow:** each room at 24 °C / 60 % RH. This is the workbook design point.
- **Dehumidification:** the operating room at **18 °C / 60 % RH**. This is the lowest set point the surgeon can choose, and it sets the coil
  dew point.
- **Reheat:** the operating room at **25 °C** with a low internal load. This is the highest set point, and it sets the supply temperature
  the reheat must reach.

## Airflow method

1. **Operating room supply (D-039, D-057).**
   - Supply = Σ over its HEPA terminals of (face area × face velocity).
   - Face area = module width × height from SCH035: 2.8 × 2.8 m = 7.84 m²; 3.2 × 3.2 m = 10.24 m².
   - **Design** at 0.35 m/s, the SCH035 "Max Face Velocity", which lies within Tech Spec cl. 1.17.4 e) i (0.25 to 0.40 m/s): 2,744 L/s or
     3,584 L/s.
   - **Capability** at 0.40 m/s: 3,136 L/s or 4,096 L/s.
   - Check: face area × velocity within 1 % of the SCH035 Max Air Flow (2,750 / 3,600 L/s). Otherwise flag VERIFY.
   - Also report 0.25 m/s and the ASHRAE 170 range of 0.127–0.178 m/s (cl. 1.17.4 e) ii) for comparison. The Employer chooses between
     them. Do not change the design velocity.
2. **CT and future UCV theatre, MSOT 05.02.10 (D-058).**
   - Day-1 duty: 3,584 L/s.
   - Future duty: 5,320 L/s to the room (IP-BH-16057 note). The future duty governs the AHU, coil and duct capability.
   - DSOT-09 and DSOT-10A/B are named future UCV but no airflow is printed: calculate them as conventional and flag them.
3. **Modes** (schedule of modes, per room): normal, set-back and single pass.
   - **Normal:** supply as step 1; outdoor air as the schedule (670–1,130 L/s).
   - **Set-back** (out of session): schedule supply and outdoor air (for example 1,290 / 315 L/s). Pressure is held at +25 Pa.
   - **Single pass:** supply = outdoor air = the normal supply (no recirculation).
   - Isolation operating rooms run single pass only (2,750 L/s; set-back 500 / 500 L/s).
4. **Air changes** = supply (L/s) × 3.6 ÷ room volume (m³). Volume = area × ceiling height.
   - Height: from the room layout sheet. Where a sheet prints two heights, take the highest (D-035). Where no height is linked, use
     3.0 m and flag it.
   - Check each room against the HFDS / Booklet minimums. The operating rooms reach about 43–76 total and 13–21 outdoor air changes in
     normal mode.
5. **Suite rooms.**
   - Supply = the larger of (a) the air-change airflow (rate × volume ÷ 3.6) and (b) the thermal-load airflow, rounded up to 10 L/s.
   - (b) = room sensible load ÷ (1.21 × (room temperature − supply temperature)).
   - Plus the supply floor from exhaust and pressure where the room needs one (D-030).
   - Outdoor air = the outdoor air change × volume ÷ 3.6 (HFDS / ASHRAE 170 rooms, D-110).
6. **The room's load against its airflow.**
   - The standard operating room carries about 4.0 kW sensible against 2,744 L/s.
   - The airflow the load alone needs is about 330 L/s. **The supply is set by the HEPA ceiling, not by the load.**
   - Supply temperature needed = room temperature − sensible load ÷ (1.21 × supply). That is about 22.8 °C at 24 °C room temperature: this
     is why the operating rooms need reheat.
7. **AHU duty (D-005, D-032, D-057).**
   - AHU supply = Σ room supply × (1 + 10 % duct leakage).
   - Required duty = capability supply × 1.10 (for example 3,136 × 1.10 = 3,450 L/s for a 2.8 m module), checked against SCH005.
   - **MOT equipment is not resized.** Report differences only as VERIFY, without the word "reduction".
   - Outdoor air at the AHU = the larger of the schedule of modes, the sum of room outdoor air, and the air leaving the zone (exhaust with no
     return plus net positive offsets).
   - **Check each room receives its outdoor air:** room outdoor air ≤ AHU outdoor-air fraction × room supply, for every room on the unit.
     On ME-0274 this check found shortfalls when the intake was the plain sum of the room outdoor air.
   - Recirculated air = supply − outdoor air.
   - Spill / relief = outdoor air − exhaust drawn from the zone − net envelope leakage.

## Pressure method (D-028, D-032, D-065)

No door data is used. Every room envelope meets the airtightness limit of **2.5 m³/h per m² of internal surface at 50 Pa**.

- Internal surface S = 2 × floor area + perimeter × ceiling height (walls, floor and ceiling; doors and windows included).
- Perimeter: from the zoning polygon where the room has a one-to-one plan link. Otherwise 4 × √area (square room, code A, flagged), with
  the 2 : 1 rectangle as a sensitivity case.
- Envelope leakage at the set pressure: **Q = 2.5 × S × (ΔP ÷ 50)^0.65 m³/h**. Sensitivity n = 0.50 and 0.75.
- **Offset needed:**
  - positive room: Q out (supply exceeds extract by Q);
  - negative room: Q in (extract exceeds supply by Q).
  - Design offset = 2.5 × S (the 50 Pa value), shown for comparison.
  - **Worked example:** standard operating room, 61.8 m², h = 3.0 m. P = 4√61.8 = 31.4 m; S = 2 × 61.8 + 31.4 × 3.0 = 217.9 m².
    Q = 2.5 × 217.9 × (25 ÷ 50)^0.65 = 347 m³/h = **96 L/s**. Extract = 2,744 − 96 = 2,648 L/s.
- **Suite cascade:** calculate each room against its neighbour, not against a common 0 Pa. Examples: OT +25 → sterile hold +35 →
  anaesthetic +15 → corridor 0 → dirty utility −5; isolation staff ante +35 / patient ante −5. Where only a direction is printed (scrub),
  use the schematic value for the room type, then the HFDS value. If no document gives a value, list the room for Marcus (D-065).
- **AHU balance (D-032):** room offsets are summed at the unit. Show supply, return, exhaust, outdoor air and spill per unit on the Flow
  Balance tab.

## How the reheat works

1. The coil leaves at the dew point that holds 60 % RH at the lowest set point. For 18 °C / 60 % RH the room dew point is about 10.1 °C.
   With the room latent load and a coil leaving RH of about 89 %, the coil leaves at about 10–11 °C DB. This sets the cooling coil
   (enthalpy method below).
2. Because the HEPA ceiling fixes the supply airflow, the supply temperature follows the room set point and load:
   - Ts = Troom − Qs ÷ (1.21 × V);
   - for 25 °C with a light load, Ts is close to 25 °C;
   - for 18 °C under full load, about 16.8 °C.
3. **Reheat** warms the full airflow from the coil leaving temperature to Ts. The operating rooms each have their own unit, so the reheat
   coil sits on the AHU and acts as the room's terminal reheat:
   - reheat = 1.21 × V × (Ts − Tcoil) / 1000 kW, at the highest Ts (25 °C set point, minimum load) for each mode;
   - normal and single pass use the full airflow; set-back uses its own airflow.
   - Fan heat (temperature rise × (V ÷ Vdesign)²) counts towards the reheat.
4. **Heating water** at 35 / 25 °C, mostly from recovered heat. Flow = reheat ÷ (4.19 × 10) L/s. Report the reheat energy the recovered
   heat must supply over a year (hourly check, below).
5. **Cooling coil:**
   - coil load = 1.2 × V × (h mixed − h coil leaving) / 1000 kW;
   - mixed air = (outdoor air × outdoor + recirculated × return) ÷ supply;
   - single pass: mixed = 100 % outdoor air (32 / 26 °C), which governs the coil.
   - Compare the coil leaving condition and the coil EAT / LAT with SCH005 Part B.
6. **Hourly check** (optional, with the hvac-sim-toolkit skill): each mode over the session hours, with set-back outside them, to show the
   annual reheat and cooling energy and that 18–25 °C / ≤ 60 % RH holds.

## Points already open (ask Marcus; do not decide)

1. Isolation operating rooms "Iso, NP": +25 Pa in the NSC and the Booklet; negative-pressure capability and the anteroom cascade to confirm.
2. RH lower limit for operating rooms: 40 % (HFDS) or 30 % (Booklet).
3. HEPA face velocity: 0.35 m/s (schedule) against the ASHRAE 170 option (0.127–0.178 m/s), which would roughly halve the supply. The
   Employer selects.
4. Room heights: 3.0 m assumed where no layout-sheet height is linked to an operating room.
5. Scrub and other "positive" rooms with no pascal value (D-065).

## Deliverables

- `AIGH_IP_OT_Airflow_Sizing.xlsx`. Formulas wherever the value can be calculated in the sheet; sources cited; inputs blue, formulas
  black. Sheets:
  - Inputs;
  - Operating Rooms (by mode);
  - Suite Rooms;
  - Pressure (S, Q at the set pressure, offset, cascade);
  - AHU Duty and Balance;
  - Coils and Reheat (by mode and set point);
  - Checks;
  - Open Points.
- `AIGH_IP_OT_Airflow_Report.docx`: method, results per unit, findings, open points. Use the format of the ME-0274 reply.
- Rules:
  - recalculate the workbook before issue;
  - name no software in the files;
  - British spelling, SI units;
  - every value traceable to its source.

## Skills

- `anthropic-skills:xlsx`, then `anthropic-skills:excel-typographer`, for the workbook.
- `anthropic-skills:workbook-audit` before issue.
- `anthropic-skills:docx` for the report.
- `anthropic-skills:hvac-sim-toolkit` for the psychrometrics and the optional hourly check.
- `anthropic-skills:hvac-master-controls-cx` for the mode, set-back, pressure and reheat sequences.
