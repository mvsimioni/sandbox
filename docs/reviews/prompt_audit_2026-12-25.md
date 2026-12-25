# Audit of the four hand-off prompts

25 December 2026. Prompts audited, all in `docs/prompts/`:

| # | Prompt | Lines | Purpose |
|---|---|---|---|
| P1 | `energyplus_department_report_prompt.md` | 251 | EnergyPlus model and reports per department |
| P2 | `ahu_zoning_gap_fix_prompt.md` | 119 | Close the gaps in the AHU zoning |
| P3 | `ot_airflow_sizing_prompt.md` | 198 | Operating theatre airflow, pressure and reheat |
| P4 | `ahu_psychrometric_partload_method_prompt.md` | 214 | ME-0274 method for all AHUs |

None of the four has been run. The findings come from reading them against the repository, the rulings and the skills available in
this session.

## Verdict

| Prompt | Ready to run | Main reason |
|---|---|---|
| P1 EnergyPlus | No | Inputs it names are not available; no acceptance test; scope is 22 departments with no limit |
| P2 Zoning | No | The source hierarchy is an empty placeholder; pass tolerance is mine, not yours |
| P3 Operating theatres | No | States my proposals as your rulings; 12 register paths no longer exist |
| P4 Part-load method | Closest | Its acceptance figures contradict its own safety-factor ruling |

## A. Blocking findings (all prompts)

1. **The inputs the prompts point to no longer exist in the working container.**
   - This session was moved to a new container. Only what had been pushed survived: the code, the prompts, your five mark-ups and the
     reviews.
   - `out/` (registers, decisions register, R22 issue, QA records) and `data/` (sources, weather files) are gone.
   - P3 names 12 paths under `out/`, and P4 names 4 plus the weather file. P1 names the R22 workbooks, the schedule workbook and the
     weather files without a location.
   - A session given these prompts will not find the files unless you attach them.
2. **Skill names are wrong for this environment.**
   - The prompts call skills as `anthropic-skills:<name>`. Here the installed names are `hvac-sim-toolkit:hvac-sim-toolkit`,
     `workbook-audit:workbook-audit`, `excel-typographer:excel-typographer`, `pre-issue-council-gate:pre-issue-council-gate`,
     `hvac-master-controls-cx:hvac-master-controls-cx` and `markitdown:markitdown`.
   - `xlsx`, `docx`, `pdf` and `dataviz` are not installed in this session at all. P1 relies on all four; P3 and P4 on two or three of
     them.
   - Fix: name skills by their short name and say "if it is installed; otherwise say so and continue".
3. **The basis is not the same in the prompts and in the issued work.**
   - P1, P3 and P4 fix the safety factor at 15 %. The R22 workbooks and the ME-0274 reply they read from use 20 %.
   - P4 then asks the session to reproduce the ME-0274 figures (237.6 kW cooling, 60.2 kW reheat peak, 6,960 L/s). Those figures were
     calculated at 20 %. The check cannot pass under the prompt's own ruling.
   - Fix: a first step that either reproduces at 20 % and then re-runs at 15 %, or restates the acceptance figures at 15 %.
4. **My proposals are written as your rulings.** P3 and P4 both say "the method below is his … apply it as written". Parts of the
   method were never ruled by you:
   - P3: the three sizing points (24 °C / 60 %, 18 °C / 60 %, 25 °C at low load), the coil at about 10–11 °C, the reheat logic and the
     order of the pressure cascade.
   - P4: the starting supply temperature per unit, the coil search in 0.5 K steps with an 11 °C floor, the "cold in more than 50 % of
     hours" trigger, and the gains of a 24 h room (occupancy 0.5).
   - P2: the pass tolerance (residual under 0.5 % of the slab, no piece over 0.5 m²).
   - Fix: split each method into "ruled by Marcus (decision number)" and "proposed, to confirm before use".
5. **No limits.** None of the prompts sets a budget, a maximum number of agent runs or review passes, or a point at which to stop and
   report.
   - P2 loops Opus and Fable "until a full pass finds nothing".
   - P1 covers 22 departments, with a council for each.
   - P4 asks for a workbook with 8,760 rows for each of 158 units.
   - Fix: pilot on one department or storey, stop, report, and continue only on your word; cap the review passes (for example three)
     and report what is left.

## B. Findings by prompt

### P1 EnergyPlus by department
- No repository line and no "if you cannot open it" instruction. The other three have one.
- No acceptance test. It should have to reproduce a known result first (D47 / AHU-B-06-06STAFF-01) before it runs other departments.
- The turn-down council is sent to the `pre-issue-council-gate` skill. That skill is for an issue-or-hold review of a deliverable. It
  does not set the model, and it does not run a design council. The prompt should say how to launch the seats (separate agents, model
  and effort stated) and what to do if that model is not available.
- Reheat case (d) is the ME-0274 arrangement. Listing it beside (a) to (c) is fine, but the report should not favour it by default.
- Tower departments are mentioned in the inputs. They have no plans or inputs yet and should be out of scope.
- Infiltration of 0.5 ACH is applied to facade rooms regardless of pressure regime. For positive rooms it should be zero or stated as
  an assumption.

### P2 Zoning gap fix
- The source hierarchy is a placeholder. The interim order I wrote stands in for it. The session would work to my order, not yours.
- The "slab outline" that the coverage check depends on is not defined (which drawing, which layer).
- No skills are named, although drawing reading and PDF mark-up are the core of the task.
- The Tower is in scope "when its plans arrive": remove.
- It asks for a rebuild of all workbooks at the end. That is a separate step with its own review and should not ride on the zoning fix.

### P3 Operating theatres
- Written before the by-mode workbook existed. It does not use `AIGH_IP_OT_Suites_Airflow_by_Mode.xlsx`, which is now the best source
  for supply, return, exhaust and outdoor air by mode.
- Three findings made after it was written are missing:
  - the schematics give each theatre a 155 L/s offset against 96 L/s from the airtightness method;
  - the "Hybrid" label on AHU-B-07-05MOT-01;
  - the emergency theatres' room numbers are assigned by position.
- "MOT equipment is not resized" and "safety factor 15 %" sit side by side without saying that the 15 % applies only to the suite rooms
  that are sized by load.
- The hourly check is "optional". Either require it or drop it.

### P4 Part-load method for all AHUs
- The strongest of the four. It points to existing code, has an acceptance test and lists what needs your ruling.
- The safety-factor contradiction (finding A3) must be fixed first.
- Operating hours: it says the NUHR brief replaces the office-hours assumption, but the brief has not been received. It should say what
  to do until then (run on the assumption and mark every affected unit).
- Outputs are too heavy: one workbook per unit with all hours. A summary workbook plus per-unit workbooks only for units that need a
  ruling would give you the same decisions.

## C. Overlap

| Topic | P1 | P3 | P4 |
|---|---|---|---|
| Part-load test (0.4 %) | Yes | – | Yes |
| Central / terminal reheat sizing | Yes | Yes | Yes |
| Outdoor air per room and intake reset | Yes | Yes | Yes |
| Psychrometric state points and coil | Yes | Yes | Yes |
| Word report in the ME-0274 format | Yes | Yes | Yes |

Run as they are, three sessions would each produce their own version of the same calculation on slightly different rules. P4 should own
the method, with P1 as its EnergyPlus cross-check and P3 as its special case for theatres.

## D. What is good and should be kept

- Each prompt states the goal, the role of Marcus and the project rules (read-only sources, sources on every value, unknown stays
  unknown, no silent conflict resolution, no tool names in issued files, data stays in the session).
- The source tables in P3 and P4 say where each input comes from, down to the document and clause.
- The formulas in P3 and P4 are complete and match what was issued, with worked numbers.
- The "checks that found real issues" lists in P1 and P4 carry the lessons of ME-0274.
- P2 separates the worker (Opus) from the checker (Fable) and keeps the checker blind to the worker's reasoning.

## E. Recommended changes, in order

1. Restore the inputs first (section A1), or make each prompt name the zip it needs and stop if it is missing.
2. Add one shared **basis block** to all four: rulings with decision numbers, and a separate list of proposals to confirm.
3. Make P4 the master method. Cut the duplicated method text from P1 and P3 and refer to P4.
4. Give every prompt a pilot, an acceptance test with numbers, a cap on passes and a stop-and-report point.
5. Correct the skill names and add the fallback wording.
6. P2: insert your hierarchy and your tolerance; define the slab outline.
7. P3: add the by-mode workbook and the three later findings.
8. Fix the 15 % / 20 % contradiction in P4.
