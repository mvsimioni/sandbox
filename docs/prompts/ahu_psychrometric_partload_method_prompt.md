# Prompt: psychrometric and part-load calculation for every AHU (method of the ME-0274 reply)

Copy everything below the line into the new session. It works on the repository `mvsimioni/sandbox`, branch
`claude/aigh-inpatient-acmv-v4qo62`. If the session cannot open the repository, ask Marcus for the R22 issue zip, the ME-0274 reply
package and the weather files.

---

## Goal

Apply the calculation method of the reply to RFI ME-0274 (AHU-B-06-06STAFF-01) to **every AHU and PAHU** of the Inpatient building
(158 units in issue R22). For each unit, hour by hour over all 8,760 hours of the year and following the schedule of operation of each
room, calculate:

1. the psychrometric state points and the coil duties at design;
2. the part-load behaviour: which rooms leave their DD Booklet range, when, and why;
3. the arrangement that holds the range, and its size: supply temperature, coil leaving temperature, reheat, VAV minimums and
   outdoor-air intake.

Marcus Simioni is the engineer. The method below is his, fixed by his rulings on ME-0274 (decisions D-126 and D-127). Apply it as
written. Where a unit needs a choice the method does not settle, give him the options with the numbers for each and wait.

## Where the method already exists (reuse it; do not rewrite it)

| What | File |
|---|---|
| Hourly room and air-side model, all units (weather, solar, loads, VAV, room states, the 0.4 % test, central and terminal reheat) | `src/sim/partload_reheat.py` (`evaluate(u, t_room_supply, coil_leaving, oa_hourly, ret_locals)`) |
| Weather reader, solar on facades, psychrometric functions, office schedules | `src/rfi/me0274_partload.py` |
| The full ME-0274 scheme for one unit (re-sized airflows, reduced minimums, outdoor-air reset, coil at design) | `src/rfi/me0274_scheme.py` |
| Schedule of operation: profiles, room assignment, workbook tabs | `src/sim/operation_schedule.py`; overrides in `out/registers/operation_profile_overrides.csv` |
| Supporting calculation workbook (formulas) for one unit | `src/rfi/me0274_calc_xlsx.py` -> `AIGH_IP_ME-0274_AHU-B-06-06STAFF-01_Calculation.xlsx` |
| Reply (format of the report) | `src/rfi/me0274_reply.py` -> `out/issue/RFI_ME-0274_reply/` |
| Inputs per unit | R22 department workbooks, `out/issue/DRAFT_2026-11-27_R22/workbooks/` (sheets Airflow, Room Information, Criteria, Envelope, AHU, Basis of Design) |
| Weather | `data/uploads/weather_20261126/SGP_SG_Singapore-Changi.Intl.AP.486980_TMYx.epw` |
| Facade U-values and shading coefficients | `out/registers/ettv_facades.csv` |

The task is to generalise `me0274_scheme.py` from one unit to all units, and to write the results per unit.

## Rulings in force (do not ask again)

- Outdoor design 32 °C DB / 26 °C WB (80.3 kJ/kg).
- Safety factor on room loads 15 %, at design only. No safety factor in the hourly runs.
- Operating hours from the Schedule of Operation; where the NUHR functional brief gives hours, they replace the office-hours
  assumption. A room with no basis is listed, not guessed.
- Rooms turn down or shut down only when their profile says they are not operating, except the rooms given a reduced minimum under
  step D4.
- Reheat on 35 / 25 °C heating water, mostly from recovered heat.
- Central reheat on the AHU is preferred. Terminal reheat only where Marcus accepts it for a unit.
- MOT NSC units (operating theatres, cath labs, angiography) are not re-sized: run the check and report only.

## A. Relations (identical to the reply; SI)

- Saturation pressure: ps(t) = 0.61094 × exp(17.625 t / (243.04 + t)) kPa.
- Humidity ratio: W = 0.622 pv / (101.325 − pv), with pv = RH × ps(t).
- From wet bulb: W = [(2501 − 2.326 twb) Ws(twb) − 1.006 (t − twb)] / (2501 + 1.86 t − 4.186 twb).
- Enthalpy: h = 1.006 t + W (2501 + 1.86 t) kJ/kg.
- Dew point: td = 243.04 ln(pv / 0.61094) / (17.625 − ln(pv / 0.61094)).
- Air: sensible 1.21 × L/s × ΔT (W); latent 3010 × L/s × ΔW (W); total 1.2 × L/s × Δh (W).
- Water: flow (L/s) = kW / (4.186 × ΔT) chilled water (8 / 16 °C); kW / (4.19 × ΔT) heating water (35 / 25 °C).

## B. Design calculation per unit (psychrometrics)

1. **Room design airflow** = the larger of
   - the air-change airflow of the room criteria (rate × volume / 3.6),
   - the thermal-load airflow = room sensible load (with the safety factor) / (1.21 × (room temperature − supply temperature at the room)),
   - the supply minimum from exhaust and pressure,

   rounded up to 10 L/s. Fixed and single-pass rooms keep their airflow.
2. **AHU supply** = Σ room design airflow × (1 + duct leakage 10 %).
3. **Supply fan:** temperature rise from the fan total pressure and efficiency of the AHU sheet (ME-0274: 1,700 Pa, 65 %, 2.16 K).
   Fan heat = 1.21 × AHU supply × rise.
4. **Coil leaving state:** dry bulb = the dew-point requirement of step D2, at the coil leaving RH of the tender schedule (88.9 %).
   W_off = W(t_coil, 0.889).
5. **Central reheat leaving** = supply at the rooms − fan rise.
6. **Room humidity at design (steady state):** W_room = W_off + room latent load / (3010 × Σ room airflow); RH = pv(W_room) / ps(24).
7. **Mixed air:**
   - t_mix = (OA × 32 + (S − OA) × 24) / S;
   - W_mix = (OA × W_oa + (S − OA) × W_room) / S;
   - h_mix from these.

   OA = the outdoor-air intake of step D5 at design (the larger of the design-flow need and the part-load maximum).
8. **Cooling coil** = 1.2 × S × (h_mix − h_off) / 1000 kW; sensible = 1.2 × S × 1.006 × (t_mix − t_coil) / 1000. Also report the
   pull-down value with return air at 24 °C / 60 %.
9. **Central reheat at design flow** = 1.21 × S × (reheat leaving − t_coil) / 1000 kW.
10. **Schedule values:** round up (airflow to 100 L/s, coils to 5 or 10 kW) and check schedule ≥ calculated.

## C. Hourly model (all 8,760 hours)

1. **Weather:** Changi TMYx: dry bulb, dew point, global, direct normal and diffuse irradiance.
2. **Solar on each facade orientation:**
   - sun position from latitude 1.3678°, longitude 103.9826°, time zone +8 and the equation of time;
   - irradiance = direct normal × cos(incidence) + 0.5 × diffuse + 0.5 × 0.2 × global (ground reflection).
3. **Room sensible load, no safety factor:**
   - glazing: area × [1.65 × (t_out − 24) + SHGC × irradiance], SHGC = 0.87 × the facade shading coefficient;
   - wall: area × U × (t_out + 0.6 × irradiance / 22.7 − 24);
   - infiltration, facade rooms: 0.5 ACH: 1.21 × (0.5 × volume / 3.6) × (t_out − 24);
   - people × sensible gain × occupancy fraction; lighting W/m² × area × lighting fraction; (small power W/m² × area + equipment) ×
     equipment fraction.
4. **Room latent load:** people × latent gain × occupancy fraction + equipment latent + infiltration 3010 × flow × (W_out − W(24 °C, 60 %)).
5. **Schedules, from each room's operation profile** (Mon–Fri, Saturday, Sunday / public holiday × 24 h; codes O, R, S):
   - O (operating): hourly occupancy, lighting and equipment fractions of the profile. Office profile as ME-0274; a 24 h room runs at
     occupancy 0.5, lighting 1.0 and equipment 1.0 at all hours, unless the brief gives better.
   - R (reduced): room at its VAV minimum, unoccupied gains, still tested.
   - S (shut down): no airflow, not tested.
   - Unoccupied gains: lighting 0.05, equipment 0.4.
6. **Air side, each hour:**
   - VAV room: V = clip(Qs / (1.21 × (24 − ts)), V_min, V_design). Fixed-airflow room: V = V_design.
   - AHU flow = Σ V × 1.10.
   - Supply at the rooms: ts = reheat leaving + fan rise × (AHU flow / design flow)² + reset.
   - Iterate 3 times (V depends on ts, and ts on the flow).
7. **Room state:**
   - T = ts + Qs / (1.21 V), never below ts. A room modulating between minimum and design holds 24 °C.
   - W_room = W_supply + Ql / (3010 V); RH = pv(W_room) / ps(T).
   - W_supply = min(W_mix, W(t_coil, 0.889)). Return W = flow-weighted room W; W_mix from the hourly outdoor-air intake.
   - Iterate 4 times.
8. **Impossible states are errors.** A room colder than its supply air, or RH above 100 %, means a wrong input: find it before
   reporting.

## D. Part-load test and arrangement (the ME-0274 sequence, per unit)

1. **Test.** For each room, over the hours it operates: below its DD Booklet minimum temperature, or above its RH limit. Rooms with no
   criteria (toilets, cleaners' rooms) are not tested. A unit passes with no reheat if no room is out of range for 0.4 % or more of its
   hours. Report temperature-or-RH and RH alone.
2. **Dehumidification is separated from the supply temperature.**
   - Find the coil leaving temperature (start at the supply temperature less fan rise, then lower in 0.5 K steps, not below 11 °C)
     at which no room exceeds its RH limit for 0.4 % or more of its hours.
   - ME-0274: 12.0 °C, dew point 10.2 °C.
   - Central reheat brings the air back to the supply temperature.
3. **Supply temperature at the rooms.**
   - Start from the temperature the unit's room sensible load needs at its room airflows: ts = 24 − Qs,rooms / (1.21 × Σ room airflow).
     ME-0274: 17.6 °C.
   - Re-size the thermal-load airflows on it (B1).
   - Report the VAV minimum as a share of the design airflow before and after: ME-0274 went from 90 % at 14 °C to 78 % at 17.6 °C.
4. **Rooms held at their air-change minimum that stay cold.** List the rooms below their minimum temperature in more than 50 % of their
   hours.
   - For each, find the airflow that holds the minimum temperature: V_req(h) = Qs(h) / (1.21 × (T_min − ts(h))).
   - Reduced minimum = the larger of the room outdoor air, the smallest VAV box setting (10 L/s, assumption) and the 0.4 % quantile of
     V_req, rounded down to 5 L/s.
   - Report it as a share of the air-change airflow (ME-0274: 13 rooms, 28 % in total).
   - **A minimum below the DD Booklet air change during occupied hours is a departure: list the rooms and wait for Marcus's ruling per
     unit.** Do not apply it to clinical rooms (HFDS / ASHRAE 170 scope) without his ruling.
5. **Outdoor-air intake reset.** Each room receives outdoor air in proportion to its supply.
   - Intake needed in an hour = the largest, over the rooms operating, of (room outdoor air × AHU flow / room airflow). Never below the
     sum of the room outdoor air.
   - Report: minimum, mean and maximum in operating hours, the value at design flow, and the room that sets it.
   - Report every room short of outdoor air when the intake is the plain sum (ME-0274: MR.06.01 27 of 41 L/s at design).
   - Feed the hourly intake back into the humidity calculation and the coil.
6. **Central reheat reset.** Each hour, find the smallest rise of the supply temperature (0 to 15 K in 0.5 K steps) that leaves no
   tested room cold or humid; among equal results, the fewest rooms above their maximum temperature.
   - Central reheat (kW) = 1.21 × AHU flow × (reheat leaving − t_coil + reset) / 1000.
   - Report peak, mean in operating hours, share of hours with a reset, and the rooms it pushes above their maximum.
7. **24 h rooms with negligible load** take the supply temperature and cannot be held by one central temperature.
   - List them per unit, with their mean temperature and the share of hours below their minimum.
   - They are kept out of the reset logic only where Marcus accepts them (as he did on ME-0274). Otherwise give the terminal reheat
     they need: 1.21 × V_min × (target − supply at minimum flow).
8. **Rooms above their maximum temperature at peak sun, with and without reheat:** a cooling airflow item. List them; do not size
   reheat on them.
9. **Verdict per unit**, one of:
   - no reheat needed;
   - central reheat with reset holds every tested room;
   - central reheat plus a reduced minimum in listed rooms (needs Marcus);
   - terminal reheat needed in listed rooms.

   Give the numbers for each.

## E. Outputs

- **Per unit:** a calculation workbook like the ME-0274 one, with sheets Inputs, Rooms (formulas), AHU, Psychrometrics (formulas), Part
  Load, Room Results, Hourly (8,760 h), Schedule of Operation, Equipment Schedule values against tender, Findings. Inputs blue,
  formulas black, model values green. Recalculate before issue; no error cells; schedule ≥ calculated.
- **All units:** one summary workbook, with these columns:
  - unit, rooms, design and minimum airflow;
  - supply and coil leaving temperature;
  - cooling coil (design, pull-down, hourly peak);
  - central reheat (design, peak, mean);
  - outdoor-air intake (sum, design, range);
  - share of hours out of range before and after;
  - rooms with a reduced minimum;
  - 24 h rooms out of range;
  - verdict;
  - difference against the tender Equipment Schedule.
- **Report (Word)** per department, in the structure of the ME-0274 reply: design basis, room airflow schedule, part-load condition,
  supply temperature and findings, corrected schedule values, cost impact.
- **List for Marcus:** every departure from the DD Booklet, every unit where the method needs his ruling, and every assumption.

## F. Checks before issue

- AHU-B-06-06STAFF-01 must reproduce the issued reply (R22):
  - 50 rooms; room supply 6,960 L/s; AHU 7,656 L/s;
  - coil 12.0 °C; cooling 237.6 kW (278.4 kW pull-down);
  - central reheat 31.9 kW at design flow, 60.2 kW peak;
  - outdoor-air intake 1,424–2,594 L/s in working hours;
  - no room cold or humid with the reset.
- Sum of unit design airflows and coil duties against the AHU master summary: explain every difference.
- Run `anthropic-skills:workbook-audit` on the workbooks, and `anthropic-skills:pre-issue-council-gate` on the summary and the reports.

## Skills

- `anthropic-skills:hvac-sim-toolkit`: psychrometric checks, and an EnergyPlus cross-check of two or three units.
- `anthropic-skills:xlsx` and `anthropic-skills:excel-typographer`: the workbooks.
- `anthropic-skills:workbook-audit`: before issue.
- `anthropic-skills:docx`: the reports.
- `anthropic-skills:hvac-master-controls-cx`: the reset sequences.
- `dataviz`: the charts.

## Rules

- Sources are read-only.
- Every value has its source.
- Unknown stays unknown.
- No silent conflict resolution.
- British spelling, SI units.
- Issued files name no software.
- Data stays in the session.
