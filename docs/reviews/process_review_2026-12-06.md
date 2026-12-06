# AIGH Inpatient ACMV: review of the process, and a plan to reach an issuable set

6 December 2026. Covers the work from 22 November to 6 December 2026 in this session. Figures are measured from the repository and the
session transcripts unless marked as an estimate.

## 1. Summary

- The pipeline works end to end. It turns 7,673 source files into 22 department workbooks, 11 zoning sheets, an AHU master summary, a
  thermal model, a part-load check of 158 units and one RFI reply.
- Nothing is ready to issue. Every deliverable is a draft:
  - the R22 workbooks carry 30 failed checks, 153 checks to verify and 14,355 flags;
  - the zoning has known gaps;
  - 72 % of the room ceiling heights and 63 % of the operating hours are assumptions;
  - the workbooks and the ME-0274 reply still use a 20 % safety factor, against your later ruling of 15 %.
- The largest risk is not technical. The registers, the decisions register and all issued files sit in a second repository (`out/`,
  8.3 GB, 95 commits) that has **no remote**. This container is temporary. Only the code (17 MB) is pushed.
- The work ran as one long conversation: 473 messages from you, 30 draft issues in six days, and decisions taken one at a time. That
  produced a lot of rework and most of the token use.
- The proposal in section 9 is a gated programme: secure, freeze the basis, close the inputs, rebuild once, review in depth, then
  typeset and issue. One issue comes out of each gate, not one after each ruling.

## 2. What was built

| Item | Measure |
|---|---|
| Source documents | 7,673 files, 11 GB (7,557 PDF, 77 xlsx, 19 msg), plus 553 MB of uploads |
| Code | 160 Python files, 76,300 lines; 199 commits on the pushed branch |
| Tests | 1,151 collected |
| Registers | 177 files, 237 MB (rooms, criteria, RDS, RLS, schematics, MOT NSC, zoning, envelope) |
| Decisions | 124 recorded (D-001 to D-127), all marked decided |
| Councils | C4, C5, C6, C7 (independent multi-seat reviews) |
| Draft issues | 30, from 23 to 27 November (R2 to R22) |
| Latest issue | R22: 22 workbooks + master summary, 11 zoning sheets, part-load and schedule workbook, ceiling heights, OT criteria, OT suites by mode |
| RFI | ME-0274 reply (8 pages), ACC text, calculation workbook |
| Hand-off prompts | 4: EnergyPlus by department, zoning gap fix, OT airflow sizing, part-load method for all AHUs |
| Tower | Generator packaged; no Tower workbook built |

Code by area: workbook generator 14,800 lines, schematics 12,400, zoning 10,600, RFI 2,000, simulation 1,900, recompute 1,400, envelope
from elevations 1,200.

## 3. Pipeline and information flow

```
Drive (read-only) ──> data/source ──> manifest, page census
                          │
        ┌─────────────────┼──────────────────────────────────────────┐
   room lists         criteria               drawings             MOT NSC
   DPA, SOA, Revit    DD Booklets, HFDS,     GA plans, MOV plans, schedule of modes,
   RDS, RLS           SS 553                 elevations, schematics, HEPA, AHU schedules
        └─────────────────┴───────────────┬──────────────────────────┘
                                   out/registers (177)
                                          │
              zoning: room outlines ─> unit of each room ─> zoning sheets (PDF)
                                          │
              assemble: one input JSON per department (out/loads/inputs)
                                          │
              consolidate: ~20 rule modules applied in order (rulings by date)
                                          │
              build: 21-tab workbook per department ──> AHU master summary
                                          │
        ┌──────────────────┬──────────────┴───────────┬─────────────────────┐
   thermal model       part-load check          RFI replies           registers for you
   (design days, 3D)   (158 units, hourly)      (ME-0274)             (ceiling heights, OT)
```

What works:
- Every value carries a code and a source reference.
- Unknown values stay blank and are flagged.
- Conflicts between sources are listed, not resolved silently.
- The generator is deterministic. The packaged copy reproduced the issued D47 workbook in all 6,252 numeric cells.

Where the flow is fragile:
1. **The rebuild is a stack of dated patches.**
   - A rebuild starts by copying a backup of the inputs from 24 November. It then applies about 20 rule modules in a fixed order
     (`manual_wk_20261126`, `marcus_20261127`, `envelope_d120`, and so on).
   - Each ruling was added as a new layer on top. The basis of design is not held in one place, and the order of the layers matters.
2. **Registers are edited in place.** Zoning corrections (`amend_d120`) rewrite the register CSVs and keep `_before_` backups. The
   registers are no longer a pure function of the sources.
3. **Two repositories.** Code is pushed. Data, registers, decisions, QA records and issues are in `out/`, which is local only.
4. **Downstream items go stale.**
   - The thermal model was last run for R20.
   - The schematics phase (task 18) was never closed.
   - The part-load workbook issued in the R21 zip no longer matches the current one.
5. **Start-up tasks never closed.**
   - Not done: the manifest with anomaly report, the three-department pilot, the gold set of about 60 checked values, council C0,
     the Gate 0 pack.
   - The brief's appendices A to E were never received (D-002).
   - The pipeline went to production without its acceptance baseline.

## 4. How the work was run

- **One conversation, driven by chat.** 473 messages from you over 14 days. Each ruling triggered a rebuild and usually a new issue: 20
  issues between 24 and 27 November.
- **Exploring and issuing were not separated.**
  - The ME-0274 reheat design changed six times in one sitting: terminal reheat at 14 °C, central reheat, 17.6 °C supply, lower dew
    point, reduced minimums, outdoor-air reset.
  - Each step was a full analysis. The reply was issued, then changed again when the Equipment Store was added.
- **Findings arrived late.** The outdoor-air shortfall in meeting rooms was found at the end of the RFI work, after two earlier
  versions of the reply. It affects every unit sized the same way, and those have not been checked.
- **Checking was mostly by the author.**
  - Independent review happened four times (councils C4 to C7) and once for the envelope (Fable as challenger).
  - No deliverable went through an independent pre-issue review as a routine.
- **Decisions were taken one at a time.**
  - 124 decisions, each asked and answered separately in chat.
  - Several of my messages ended with three to six open decisions that were never answered, because the next message from you moved
    to a new topic.
  - Those questions are still open (section 7).

## 5. Skills

| Skill | Used | Note |
|---|---|---|
| hvac-sim-toolkit | Yes | EnergyPlus set-up, design days, psychrometrics |
| hvac-master-controls-cx | Loaded | Control sequences; little of it reached a deliverable |
| drawing-set-tools | Loaded | Drawing splitting and schedule extraction |
| markitdown | Loaded | Document conversion |
| workflow-authoring | Yes | Multi-agent runs (schematics, councils) |
| xlsx, excel-typographer | **No** | Workbooks were written directly; no issue-grade typesetting |
| workbook-audit | **No** | No independent audit of formulas and totals |
| pre-issue-council-gate | **No** | The gate was not run before any issue |
| compliance-review, ste-lint-gate | **No** | Wording of issued text was not checked against the house rules |
| docx, pdf | **No** | The RFI reply is red text boxes in monospace on the RFI form |
| dataviz | **No** | Charts were made ad hoc |

The simulation skills were used. The skills that make a file issuable (typesetting, audit, pre-issue gate, language check) were not.

## 6. Tokens

Measured from 409 transcript files (954 MB), 22 November to 6 December.

| | Output tokens | Cache read | Cache write |
|---|---|---|---|
| Main conversation | 2.8 million | 1,300 million | 26 million |
| Sub-agents (about 310 runs) | 19.2 million | 3,018 million | 97 million |
| **Total** | **21.9 million** | **4,318 million** | **123 million** |

Output by model: Sonnet 5.5 8.6 million, Fable 5.1 6.0 million, Opus 5.5 5.7 million, Fable 5.2 1.6 million, Haiku 5.5 0.1 million.

What drove it:
- **Sub-agents produced 87 % of the output.** Most of that was the schematics fan-out, the zoning work and the councils.
- **The long conversation re-reads itself.** The main thread read 1.3 billion cached tokens for 2.8 million written: the whole context
  is re-read on every turn, over 473 turns, with several compactions.
- **Rediscovery.** About 2,800 shell commands in the main thread. Many re-inspected file layouts and column positions that an earlier
  step had already learnt, because that knowledge was not written down in a project file.
- **Rework.** 30 issues for one building means the same 22 workbooks were rebuilt and re-described about 20 times.

I have not converted this to cost: I don't have your contract rates.

## 7. Outcome and gaps

**Not ready to issue: status of each deliverable**

| Deliverable | State | What stops it |
|---|---|---|
| 22 department workbooks (R22, "RevA") | Draft | 30 FAIL checks, 153 VERIFY, 14,355 flags (8,190 verify, 5,210 assumption, 955 confirm); safety factor 20 % against your 15 % ruling; envelope gains on the ETTV basis against your EnergyPlus-peaks ruling |
| AHU master summary | Draft | Follows the workbooks; two units tie between departments |
| Zoning sheets | Draft | Gaps on B2, L05 and others (your five mark-ups); the L06 area check flags a difference for every zone; the source hierarchy you began to give was cut off |
| Ceiling heights | Register only | 391 of 2,770 rooms confirmed; 2,003 assumed 3.0 m; 250 candidates and 13 old-issue rooms await your word |
| Schedule of operation | Draft | 1,747 rooms on an office-hours assumption, including ICU, theatres, Emergency and common areas; NUHR brief not received |
| Part-load check, all AHUs | Draft | Uses the 14 °C basis and the assumed hours; the ME-0274 scheme is applied to one unit only |
| ME-0274 reply | Issued as a draft to you | 20 % safety factor; six 24 h rooms at about 17–18 °C; presentation is not issue grade |
| Outdoor air per room | Not checked | Shortfall confirmed on one unit; 157 units not checked |
| Thermal model | Stale | Last run for R20 |
| Schematics (Phase 4) | Not closed | Task still open |
| OT criteria and airflows by mode | Registers | Five open points (isolation theatre pressure, RH lower limit, face velocity, heights, rooms with direction only) |
| Tower (level 8 up) | Not started | No plans, no inputs; generator ready |
| Gold set, Gate 0 pack | Never done | No acceptance baseline |

**Decisions still waiting for you**
1. The source hierarchy (your message stopped at "follow this hierarchy for").
2. Ceiling heights: apply the 250 candidates and the 13 latest-issue values, and the default for rooms with no sheet.
3. ME-0274: the six 24 h rooms (accept, or terminal coils of about 6 kW).
4. Outdoor-air reset: apply to every unit, or report only.
5. Whether the 15 % safety factor and EnergyPlus-peak envelope apply to the R22 workbooks and to ME-0274 now.
6. Department operating hours (NUHR brief).
7. Operating theatres: the five open points.
8. Whether the "Hybrid" label on AHU-B-07-05MOT-01 is an error in the source.

## 8. The hand-off prompts

Four prompts were written. They are complete as method statements, but:
- none has been run, so none is proven;
- the other session could not open the repository, so each prompt depends on access being fixed or on a zip pack;
- they overlap. Part load appears in three of them and outdoor-air reset in two. Run separately, they will produce three versions of
  the same calculation;
- they carry rulings (15 % safety factor, EnergyPlus peaks, NUHR hours) that the main pipeline has not yet applied. The other sessions
  would therefore work on a different basis from R22.

They should become work packages of one programme with one basis file, not four independent sessions.

## 9. Proposal: a gated programme to an issuable set

### Principles
1. **One basis file.** Every ruling lives in one versioned Basis of Design register (safety factor, outdoor condition, envelope basis,
   hours, hierarchy, reheat water, leakage method). The pipeline reads it. No more dated patch modules.
2. **Explore, then issue.** Studies (like the ME-0274 reheat options) run in a study folder and end with an options table for you.
   Nothing is issued until you pick.
3. **Decisions in batches.** One decision pack per gate: every open question on one sheet, with options, numbers and my
   recommendation. You answer once.
4. **One issue per gate.** No reissue after each ruling.
5. **Author and reviewer are different.** Opus builds, Fable at maximum effort reviews, and a gate does not pass with open defects.
6. **Everything is backed up.** Nothing that matters lives only in the container.

### Gates

| Gate | Work | Output | Your part |
|---|---|---|---|
| **0. Secure and freeze** (0.5 day) | Push `out/` registers, decisions, QA and the latest issue to a private repository or Drive. Write `CLAUDE.md` with the standing rules, rebuild commands and file map. Write the Basis of Design register from D-001 to D-127 and your later rulings. | Backed-up project; basis file v1; decision pack 1 | Answer decision pack 1 (the eight items in section 7) |
| **1. Close the inputs** (3–5 days) | Zoning gap fix on all storeys, with Fable checking. Ceiling heights applied. Operating hours from the NUHR brief. Outdoor-air check on all units. Schematics phase closed. Gold set of 60 values and 10 rooms checked by hand. | Zoning Rev, registers frozen, gold set | Provide the NUHR brief and the hierarchy; review the zoning before/after sheets |
| **2. Clean rebuild** (1–2 days) | Replace the patch stack by the basis file. Rebuild every register from the sources and every workbook from the registers with one command. Apply 15 % and the EnergyPlus-peak envelope. Rerun the thermal model. | R23, reproducible from sources | None |
| **3. Deep review** (4–6 days) | Per department: independent recomputation of airflow, outdoor air, pressure and coil; audit of formulas and totals; reconciliation of workbook, zoning, schematic, Equipment Schedule and master summary; every FAIL closed; every VERIFY and flag triaged into "closed by a source", "assumption accepted by you" or "query to raise". | Review record per department; one list of assumptions for your acceptance; one list of queries (RFIs to others) | Accept or reject the assumptions list in one pass |
| **4. Engineering studies** (1–2 weeks) | Part-load and psychrometrics for all 158 units by the ME-0274 method; outdoor-air reset; OT suites; EnergyPlus cross-check, piloted on D47 and then by batch. | Unit calculation workbooks; summary; options table per unit that needs a ruling | Rule on the units that depart from the DD Booklet |
| **5. Issue production** (3–4 days) | Typeset workbooks; Word and PDF reports; cover sheets, revision blocks, transmittal, document register; language check; scan for tool names; pre-issue council gate; upload. | Issue Rev B: the full stack below | Sign off |
| **6. Tower** (after its inputs arrive) | Same gates 1 to 5 for level 8 and up. | Tower set | Provide plans, MOV plans, schematics, SOA |

### The stack at Gate 5
- 22 department thermal-load workbooks (Rev B) and the AHU master summary
- AHU zoning sheets, all storeys, with the change register
- Basis of Design report
- Room data registers: ceiling heights, schedule of operation, OT criteria and airflows by mode
- Unit calculation workbooks (psychrometrics, part load, outdoor air) and the summary
- Thermal model report (design days, peak and simultaneous loads)
- Corrected Equipment Schedule values against tender, per unit, with cost impact
- RFI replies in issue format
- Schematic mark-ups and change register
- Assumptions register, queries register, decisions register
- QA record: gold set results, review records, council minutes
- Transmittal and document register

### Using fewer tokens
- **Short sessions with a state file.** One session per work package. Each starts from `CLAUDE.md` and a `PROJECT_STATE.md` (what is
  frozen, what is open, the file and column maps). It ends by updating them. This removes most of the re-reading and rediscovery.
- **Scripts for mechanical work, agents for judgement.** Extraction, rebuilds and checks are scripts. Agents are used where a drawing
  has to be read or a result challenged.
- **Model by task.** Sonnet or Opus builds. Fable at maximum effort is kept for the review gates and the councils. Haiku does bulk
  lookups.
- **Structured outputs from every agent.** A fixed result format, so no second pass is needed to interpret a report.
- **No rebuild per ruling.** Batched decisions and one issue per gate remove about 20 of the 30 rebuild cycles seen here.
- **Estimate:** these measures should bring a programme of this size to well under half of the 21.9 million output tokens used so
  far. The estimate is mine and unmeasured: the fan-outs and the reissues were the two largest items, and both shrink.

### What I need to start Gate 0
- Your go-ahead to push `out/` (registers, decisions, QA, latest issue) to a private location, and which one: a private GitHub
  repository, or the Drive folder.
- Your answers to the eight open decisions in section 7, or agreement that I assemble them as decision pack 1.
