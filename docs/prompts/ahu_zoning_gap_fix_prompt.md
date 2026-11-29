# Prompt: close the gaps and errors in the AHU zoning (AIGH IP, all storeys)

Copy everything below the line into the session that holds the zoning pipeline (repository `mvsimioni/sandbox`, `src/zoning`). Give it the
mark-ups in `docs/prompts/zoning_markups/` with the prompt.

---

## Goal

Every square metre inside the slab outline of every storey (LB3, B3, B2, B1, L01 to L07, and the Tower when its plans arrive) belongs to
exactly one of the following:
- an AHU / PAHU zone;
- an FCU zone;
- MV;
- NV;
- AHU spill (plant room);
- not conditioned (exhaust shaft, refuse);
- excluded, with a named reason: lift shaft, stair core, void, riser, ramp over void, open to sky.

There must be no white gaps, no overlaps, and no zone running through a wall. The zones follow the walls, and the room tags sit inside
their zones.

## Roles

- **Opus 5.5 does the work**: storey by storey, it finds the defects, corrects the outlines and classes, regenerates the zoning sheets,
  and writes the change register.
- **Fable 5.2 at maximum effort checks Opus 5.5's work and clears every gap.** It works independently on each storey after Opus. It gets
  the regenerated sheet, the coverage report and the plan, not Opus's reasoning. It must:
  - find every residual gap, overlap, wrong class or wrong boundary;
  - return each one as a defect with its location (storey, grid, coordinates) and the evidence;
  - re-check after Opus fixes, until a full pass finds nothing.

  Run Fable as a separate agent (model `fable`, effort `max`). A storey is closed only when Fable's last pass returns zero defects and the
  coverage check (below) passes.
- **Marcus decides** any class or boundary that the drawings do not settle. Ask with the options, the evidence for each, and the area
  affected. Do not choose for him.

## Source hierarchy

**[TO BE GIVEN BY MARCUS — his message was cut off at "follow this hierarchy for".]**

Until he gives it, use the order the project already applies, and list every place where two sources disagree:
1. Marcus's mark-ups and rulings (decisions register D-xxx; the mark-ups in this prompt).
2. Mode of Ventilation plans AR-IP-MOV-xx-001 (May 2026) for the mode: AC, AC (24HR), MV, NV.
3. Architectural part plans AR-IP-02 (1:50) and the GA storey plans for walls, room tags and room numbers.
4. Tender air-side schematics (IP-BH-xxxxx) for the unit serving each room.
5. DD Booklet keyplans and zoning.
6. Appendix D ACMV for Common Areas.

## Defects found on the issued sheets (fix these first; then search every storey for the same patterns)

| # | Storey / area | Mark-up | Defect | Expected |
|---|---|---|---|---|
| 1 | B2, HOSP block (AHU-B-B1-B2COR-01, Housekeeping Office, In-house Laundry) | `01_B2_HOSP_toilets_corridor_laundry.jpg` | Two toilet blocks (MV) under the pharmacy edge left white. The open floor and corridor between the toilets and the Housekeeping Office not zoned. The In-house Laundry outline cuts across rooms. The lift / MG room east of the Porter Office not zoned. | Toilets MV with their exhaust fan. The open floor and corridor take the unit of the corridor serving them, or the mode the MOV plan shows. The laundry outline follows its walls. The lift shaft is excluded; the MG room is classed. |
| 2 | B2, loading dock | `02_B2_loading_dock_bin_bays.jpg` | Two rows of bin / skip bays inside Loading / Unloading (MV) left as white rectangles. The Bin Centre colour runs into the dock. A small equipment item at the top left is unzoned. | Bin bays are equipment, not rooms: they belong to the space they stand in (Loading / Unloading, MV). Bin Centre ends at its walls. Equipment outlines (bins, plinths, tanks) are never rooms. |
| 3 | B2, Inpatient Pharmacy (AHU-B-B1-B2PHAB) | `03_B2_pharmacy_open_floor_ramp_voids.jpg` | The open pharmacy floor (Manual Picking, Inpatient Pharmacy Automation System, the future automation area, Space for Roll Call, Corr, Refrigerated Stock; all AC (24HR)) left white. The ramp and the voids over the SP tank shaded as rooms. Lift shafts inside the lobby zone. Small rooms at the south edge unzoned. | The open floor is zoned to the pharmacy unit the schematic shows, bounded by the dashed area lines and the walls. Voids and the ramp over the void are excluded. Lift shafts are cut out (as D-125 did on L06). Every small room is classed. |
| 4 | L05, Operating Theatres | `04_L05_MOT_corridor_gaps.png` | The AHU serving the corridors has gaps: the strip between the OT blocks and the PACU / store, the corridor round the south OT block, and the edge corridor. | One continuous corridor zone for its unit, from wall to wall, with no white strips between zones. |
| 5 | B3, chiller plant | `05_B3_chiller_plant_outline.jpg` | Reference for the correct treatment. The plant room is the whole hall, bounded by the basement wall, the north wall, the east corridor (stepping round the WATER / lift pit room) and the DHW plant, not the measured face of one plinth. | Same rule everywhere: a room is the area inside its walls. Plinths and equipment are not rooms (`room_override.DRAWN` B3-R058). |

## Causes to look for on every storey

1. **Open-plan areas with no closed outline.** These include pharmacy floors, dock areas and corridors that open onto halls. The outline
   detection finds only closed faces, so these areas stay white. Close them along the walls, and along the dashed area lines where the
   plan draws them (`src/zoning/close_region.py`, `open_region.py`, `gap_fill.py`).
2. **Equipment drawn as rooms**: bins, skips, plinths, chillers, tanks, racking, automation machines. They belong to the room they stand
   in.
3. **Voids, shafts, ramps, stairs and risers** taken as rooms or left inside zones. Cut them out and label them (`lift_shafts.py`,
   `amend_d120.cut_shafts`).
4. **Corridor zones broken into pieces** where a door swing or a dashed line split the face. Merge the pieces of one corridor that has
   one unit.
5. **Outlines that leak** through a door opening into the next room. Split them (`room_override.SPLITS`).
6. **Small rooms left unclassified** (stores, cleaners' rooms, toilets, risers, MG rooms). Class every one: by the tag mode on the MOV
   plan, then by the schematic, then by the neighbouring room with the longest shared wall (stated as an assumption).
7. **Tags outside their zone**, or a tag's mode (AC / MV / NV) different from the zone class.

## Method, per storey

1. Read the storey sheet, the GA plan, the MOV plan and the schematics.
2. **Coverage check** (by script, before and after):
   - Slab outline area = sum of zone areas + classed non-zoned areas + excluded areas + residual.
   - Pass: residual < 0.5 % of the slab, and no single residual polygon larger than 0.5 m².
   - List every residual polygon with its storey, grid and area.
   - Overlaps between zones: zero.
   - Zone polygon against the sum of its rooms (the existing check in `storeys.stage_pdf`): explain every difference over 3 %.
3. **Correct** with the existing override registers:
   - `room_override.DRAWN` (outline drawn by inspection);
   - `EXTEND`;
   - `NEW` (spaces with no outline);
   - `SPLITS`;
   - `CLASS`;
   - `amend_d120.RELABEL` (class or mode of a room);
   - `SHAFT_CUT`.

   Give every entry a basis line: who ruled it, which drawing, which grid. Never edit a source drawing.
4. **Regenerate** the sheet: `stage_pdf([<storey>], per_storey_dir=..., revision=<next>)`, then
   `python3 -m src.zoning.label_rooms --dir <dir>`.
5. **Fable 5.2 (maximum effort) check**, then the loop described under Roles, until zero defects.
6. **Rebuild the workbooks** (`python3 -u -m src.workbook.consolidate --issue <dir> --jobs 3`). Report rooms that changed unit, area or
   class, and the change in every unit's airflow.

## Deliverables

- **Regenerated zoning sheets**, one per storey, with each change clouded in red on a before / after pair.
- **Change register** (CSV and xlsx). One row per change: storey, grid, room or area, before, after, area m², basis, checked by Fable
  (pass number).
- **Coverage report per storey:** slab area, zoned, classed, excluded, residual. The residual must be zero or explained.
- **Fable check log:** every defect found and how it was cleared.
- **Decisions list for Marcus:** every class or boundary the drawings do not settle.
- **Workbook impact:** rooms moved between units or departments, and airflow changes per unit.
- One zip, with an issue note. Commit and push.

## Rules

- Sources are read-only.
- Every change has a basis.
- Unknown stays unknown: an area whose class the drawings do not show is listed for Marcus, not guessed.
- British spelling.
- No tool names in issued sheets.
- Data stays in the session.
