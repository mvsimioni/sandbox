"""OT suites: supply, return, exhaust and outdoor air of every room in each mode (normal, set-back, single pass), as printed on the MOT NSC
air-side schematic room boxes (IP-BH-160xx rev 0A, Corr 2; register out/registers/mot_theatre_rooms.csv).
``python3 -m src.ot_modes_xlsx``
"""
import csv
import re
from collections import defaultdict
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out/issue/DRAFT_2026-11-27_R22/AIGH_IP_OT_Suites_Airflow_by_Mode.xlsx"
csv.field_size_limit(1 << 30)
MODES = (("norm", "Normal"), ("set back", "Set-back"), ("single pass", "Single pass"))
QTY = (("supply_air", "SA"), ("return_air", "RA"), ("exhaust_air", "EA"), ("outdoor_air", "OA"))


def by_mode(text):
    """{'norm': v, 'set back': v, 'single pass': v}; a single 'value' applies to every mode."""
    t = (text or "").strip()
    out = {}
    if not t:
        return out
    m = re.match(r"value\s+([+-]?[\d.]+)", t)
    if m:
        v = float(m.group(1))
        return {k: v for k, _ in MODES} | {"_all": True}
    for part in t.split(";"):
        m = re.match(r"\s*(norm|set back|single pass)\s+([+-]?[\d.]+)", part.strip())
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def text_mode(text, mode):
    t = (text or "").strip()
    if t.startswith("value "):
        return t[6:]
    m = re.search(rf"{mode}\s+([^;]+)", t)
    return m.group(1).strip() if m else ""


def main():
    rows = [r for r in csv.DictReader((ROOT / "out/registers/mot_theatre_rooms.csv").open(encoding="utf-8"))
            if r["source_kind"] == "air-side schematic room box" and r["level"] in ("L5", "L6")]
    sched = {r["tag"]: r for r in csv.DictReader((ROOT / "out/registers/mot_ahu_schedule.csv").open(encoding="utf-8"))}
    groups = defaultdict(list)
    for r in rows:
        groups[r["ahu_pahu_tag"] or "(no unit traced on the schematic)"].append(r)
    ot_units = sorted(u for u, rs in groups.items() if any(x["is_operating_theatre"] == "y" for x in rs))
    other_units = sorted(u for u in groups if u not in ot_units)

    wb = openpyxl.Workbook()
    HF, HFILL = Font(name="Arial", bold=True, color="FFFFFF", size=9), PatternFill("solid", fgColor="2F4F6F")
    MFILL = [PatternFill("solid", fgColor=c) for c in ("2F4F6F", "5B7083", "7D8E9E")]
    F9, FB = Font(name="Arial", size=9), Font(name="Arial", size=9, bold=True)
    OTFILL, SUBFILL = PatternFill("solid", fgColor="E2EFDA"), PatternFill("solid", fgColor="F2F2F2")
    thin = Side(style="thin", color="BFBFBF")
    CEN = Alignment(horizontal="center", vertical="center", wrap_text=True)
    lead = ["Level", "Pod", "Unit", "Room (as printed)", "Room type"]
    C0 = len(lead) + 1                       # first mode column
    per_mode = ["SA", "RA", "EA", "OA", "Offset SA-RA-EA", "Pressure"]
    tail = ["Temperature", "RH", "Air class", "Filter", "HEPA terminal", "Schematic", "Room box"]

    def header(ws, title, note):
        ws["A1"] = title; ws["A1"].font = Font(name="Arial", bold=True, size=13)
        ws["A2"] = note; ws["A2"].font = F9
        for j, h in enumerate(lead, 1):
            ws.merge_cells(start_row=4, start_column=j, end_row=5, end_column=j)
            c = ws.cell(4, j, h); c.font, c.fill, c.alignment = HF, HFILL, CEN
        for k, (_, mname) in enumerate(MODES):
            a = C0 + k * len(per_mode)
            ws.merge_cells(start_row=4, start_column=a, end_row=4, end_column=a + len(per_mode) - 1)
            c = ws.cell(4, a, mname); c.font, c.fill, c.alignment = HF, MFILL[k], CEN
            for j, h in enumerate(per_mode):
                c = ws.cell(5, a + j, h + (" L/s" if h not in ("Pressure",) else ""))
                c.font, c.fill, c.alignment = HF, MFILL[k], CEN
        t0 = C0 + len(MODES) * len(per_mode)
        for j, h in enumerate(tail):
            ws.merge_cells(start_row=4, start_column=t0 + j, end_row=5, end_column=t0 + j)
            c = ws.cell(4, t0 + j, h); c.font, c.fill, c.alignment = HF, HFILL, CEN
        widths = [5, 6, 30, 30, 18] + [7] * (len(MODES) * len(per_mode)) + [14, 8, 12, 9, 22, 26, 34]
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[L(j)].width = w
        ws.row_dimensions[5].height = 30
        ws.freeze_panes = ws.cell(6, C0)
        ws.sheet_view.showGridLines = False
        return t0

    def room_row(ws, i, r, t0):
        vals = {q: by_mode(r[f]) for f, q in QTY}
        for j, v in enumerate([r["level"], r["pod_or_suite"], r["ahu_pahu_tag"], r["room_name_printed"], r["room_type"]], 1):
            ws.cell(i, j, v).font = F9
        for k, (mk, _) in enumerate(MODES):
            a = C0 + k * len(per_mode)
            for j, q in enumerate(("SA", "RA", "EA", "OA")):
                v = vals[q].get(mk)
                if v is not None:
                    ws.cell(i, a + j, v).number_format = "#,##0"
                ws.cell(i, a + j).font = F9
            sa, ra, ea = L(a), L(a + 1), L(a + 2)
            c = ws.cell(i, a + 4, f'=IF({sa}{i}="","",{sa}{i}-N({ra}{i})-N({ea}{i}))')
            c.font, c.number_format = Font(name="Arial", size=9, italic=True), "#,##0"
            ws.cell(i, a + 5, text_mode(r["pressure"], mk)).font = F9
        for j, v in enumerate([text_mode(r["temperature"], "norm"), text_mode(r["relative_humidity"], "norm"), r["air_class"].replace("value ", ""),
                               text_mode(r["filter"], "norm"), r["hepa_terminal_tags"] if r["is_operating_theatre"] == "y" else "",
                               r["page_or_sheet"], r["box_or_row"]]):
            ws.cell(i, t0 + j, v).font = F9
        if r["is_operating_theatre"] == "y":
            for j in range(1, t0 + len(tail)):
                ws.cell(i, j).fill = OTFILL
            ws.cell(i, 4).font = FB

    def subtotal(ws, i, unit, first, last, t0):
        ws.cell(i, 3, unit).font = FB
        ws.cell(i, 4, "UNIT TOTAL (sum of the rooms)").font = FB
        s = sched.get(unit.split(" | ")[0].strip()) or {}
        for k, _ in enumerate(MODES):
            a = C0 + k * len(per_mode)
            for j in range(5):
                col = L(a + j)
                c = ws.cell(i, a + j, f"=SUM({col}{first}:{col}{last})")
                c.font, c.number_format = FB, "#,##0"
        if s:
            ws.cell(i, t0, f"Schedule SCH005: supply {s.get('supply_airflow_l_s')} L/s, OA min {s.get('outdoor_air_min_l_s')} / max "
                           f"{s.get('outdoor_air_max_l_s')} L/s, cooling {s.get('min_total_cooling_kw')} kW, reheat {s.get('min_total_reheat_kw')} kW").font = F9
        for j in range(1, t0 + len(tail)):
            ws.cell(i, j).fill = SUBFILL
            ws.cell(i, j).border = Border(top=thin)

    def write_units(ws, units, t0):
        i = 6
        for u in units:
            rs = sorted(groups[u], key=lambda r: (r["is_operating_theatre"] != "y", r["room_name_printed"]))
            first = i
            for r in rs:
                room_row(ws, i, r, t0); i += 1
            subtotal(ws, i, u, first, i - 1, t0); i += 2
        ws.auto_filter.ref = f"A5:{L(t0 + len(tail) - 1)}{i}"

    ws = wb.active; ws.title = "OT Suites"
    t0 = header(ws, "Operating theatre suites: room airflows by mode (one block per theatre unit)",
                "SA supply, RA return, EA exhaust, OA outdoor air, L/s, as printed on the MOT NSC air-side schematics (Corr 2). A single printed value "
                "applies to every mode. Offset = SA - RA - EA (air leaving the room through the envelope and doors). Theatres in green.")
    write_units(ws, ot_units, t0)
    w2 = wb.create_sheet("Pod Support Units")
    t0 = header(w2, "Pod support and sterile units: room airflows by mode",
                "Rooms of the pod support (SUPP) and sterile hold (STER) units, and rooms whose unit is not traced on the schematic.")
    write_units(w2, other_units, t0)
    # one line per theatre
    w3 = wb.create_sheet("Theatres Summary")
    w3["A1"] = "Operating theatres: summary by mode"; w3["A1"].font = Font(name="Arial", bold=True, size=13)
    head = ["Level", "Pod", "Unit", "Theatre (as printed)", "Room no. (App J)"] + [f"{m} {q}" for _, m in MODES for q in ("SA", "RA", "EA", "OA")] + ["Pressure", "HEPA terminal"]
    for j, h in enumerate(head, 1):
        c = w3.cell(4, j, h); c.font, c.fill, c.alignment = HF, HFILL, CEN
        w3.column_dimensions[L(j)].width = 7 if 6 <= j <= 17 else (26 if j in (3, 4) else 12)
    w3.row_dimensions[4].height = 30
    i = 5
    xpos = lambda r: float((re.search(r"x=([\d.]+)", r["box_or_row"]) or [0, 0])[1])
    ots = sorted((x for x in rows if x["is_operating_theatre"] == "y"), key=lambda x: (x["level"], x["pod_or_suite"], x["room_name_printed"], xpos(x)))
    seen = defaultdict(int)
    for r in ots:
        nos = list(dict.fromkeys(re.findall(r"\(([A-Z]{4} \d\d\.\d\d\.\d\d)\)", r["appendix_j_ref"])))
        k = seen[r["ahu_pahu_tag"]]; seen[r["ahu_pahu_tag"]] += 1
        no = nos[k] + (" (by position on the sheet, inferred)" if len(nos) > 1 else "") if k < len(nos) else ""
        vals = [r["level"], r["pod_or_suite"], r["ahu_pahu_tag"], r["room_name_printed"], no]
        for mk, _ in MODES:
            for f, q in QTY:
                vals.append(by_mode(r[f]).get(mk))
        vals += [text_mode(r["pressure"], "norm") or text_mode(r["pressure"], "single pass"), r["hepa_terminal_tags"]]
        for j, v in enumerate(vals, 1):
            c = w3.cell(i, j, v); c.font = F9
            if isinstance(v, float):
                c.number_format = "#,##0"
        i += 1
    w3.freeze_panes = "E5"; w3.sheet_view.showGridLines = False
    w4 = wb.create_sheet("Notes")
    notes = [
        "Source: MOT NSC air-side schematics IP-BH-16050 to 16066 rev 0A (Corr 2), room boxes (MODE / AIRFLOW tables), read into "
        "out/registers/mot_theatre_rooms.csv. Values are as printed; nothing is recalculated here.",
        "A blank cell means the schematic prints no value for that mode (pod support and sterile units print the normal mode only; some unassigned "
        "rooms print single pass only).",
        "Modes: Normal (recirculation), Set-back (out of session, reduced airflow, pressure held), Single pass (100 % outdoor air, exhaust replaces return).",
        "Offset = SA - RA - EA: the air the room pushes out (positive rooms) or draws in (negative rooms) through its envelope and doors.",
        "Rooms with no unit traced on the schematic are listed on 'Pod Support Units' under '(no unit traced on the schematic)'.",
        "The theatre design supply in the R22 workbooks follows the HEPA terminal (face area x 0.35 m/s: 2,744 / 3,584 L/s, D-039, D-057); the "
        "schematic values here (2,750 / 3,600 L/s) are the NSC figures.",
        "Unit totals are the sum of the rooms printed on the schematic for that unit; duct leakage (10 %) is not added. Compare with the SCH005 "
        "schedule in the last column.",
        "L4 cath lab and angiography suites are not included (not operating theatres).",
        "Source inconsistency: AHU-B-07-05MOT-01 serves a room printed 'OPERATING ROOM - HYBRID' on IP-BH-16051, and Appendix J names it 'OR - Hybrid "
        "(MSOT 03.02.04)'; the hybrid theatre of the project is MSOT 05.02.12 on AHU-B-07-05MOTHYB-01. MSOT 03.02.04 is a standard operating room. "
        "Kept as printed; to confirm.",
        "The two emergency theatres share one schematic sheet (IP-BH-16054) and four units (MOTE-01A/B, MOTE-02A/B); the room numbers MSOT 04.02.07 "
        "(left box) and 04.02.08 (right box) are assigned by position on the sheet (inferred).",
    ]
    for k, t in enumerate(notes, 1):
        w4.cell(k, 1, t).font = F9
    w4.column_dimensions["A"].width = 160
    wb.properties.creator = wb.properties.lastModifiedBy = "AIGH ACMV"
    wb.save(OUT)
    print(OUT, "OT units", len(ot_units), "other", len(other_units), "rooms", len(rows))


if __name__ == "__main__":
    main()
