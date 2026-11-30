"""Room target criteria of the operating rooms (MOT and DSOT), from the MOT NSC schedule of modes, the DD Booklets, the HFDS and the MOT
NSC ACMV specification, with the room areas of the R22 D22 workbook (Marcus, 30 Nov 2026).
``python3 -m src.ot_criteria``
"""
import csv
import json
import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "out/issue/DRAFT_2026-11-27_R22/workbooks/AIGH_C2_D22_Major_Operating_Theatre_Thermal_Load_Calc_RevA.xlsx"
OUT = ROOT / "out/issue/DRAFT_2026-11-27_R22/AIGH_IP_OT_Room_Target_Criteria.xlsx"
csv.field_size_limit(1 << 30)


def modes(text):
    out = {}
    for qty in ("supply", "outdoor air", "pressure"):
        for mode in ("norm", "set back", "single pass"):
            m = re.search(rf"{qty} (?:[a-z ]*?; )?{mode} \+?(-?\d+)", text)
            m = re.search(rf"{qty}[^;]*?\b{mode} \+?(-?\d+)", text) or re.search(rf"\b{mode} \+?(-?\d+) (?:L/s|Pa)", "")
            out[(qty, mode)] = None
    for part in text.split(";"):
        part = part.strip()
        m = re.match(r"(supply|outdoor air|pressure)?\s*(norm|set back|single pass) \+?(-?\d+)", part)
        if m:
            qty = m.group(1) or last
            last = qty
            out[(qty, m.group(2))] = float(m.group(3))
    return out


def main():
    d = json.loads((ROOT / "out/loads/inputs/D22.json").read_text(encoding="utf-8"))
    src = {s["id"]: s for s in d["sources"]}
    rooms = {r["number"]: r for r in d["rooms"]}
    wb = openpyxl.load_workbook(WB, data_only=True, read_only=True)
    cr = {r[0]: r for r in wb["Criteria"].iter_rows(min_row=7, values_only=True) if r[0]}
    af = {r[0]: r for r in wb["Airflow"].iter_rows(min_row=7, values_only=True) if r[0]}
    ots = [n for n, r in cr.items() if str(r[2]).startswith("MOT NSC specified: operating theatre")]
    rows = []
    for n in sorted(ots):
        c, a = cr[n], af[n]
        s = src[c[5]]
        md = modes(s["text_as_read"])
        area, vol = a[5], a[6]
        h = vol / area if area else None
        ach = lambda q: round(q * 3.6 / vol, 1) if (q and vol) else None
        rr = rooms[n]
        rows.append([n, c[1], a[3], area, round(h, 2) if h else None, vol,
                     md.get(("supply", "norm")), ach(md.get(("supply", "norm"))), md.get(("outdoor air", "norm")), ach(md.get(("outdoor air", "norm"))),
                     md.get(("supply", "set back")), ach(md.get(("supply", "set back"))), md.get(("outdoor air", "set back")), ach(md.get(("outdoor air", "set back"))),
                     md.get(("supply", "single pass")), ach(md.get(("supply", "single pass"))),
                     md.get(("pressure", "norm")) or md.get(("pressure", "set back")) or md.get(("pressure", "single pass")),
                     c[16], c[17], c[18], c[25], c[26], a[19], c[12],
                     f"{s['document']}, {s['page']}: {s['text_as_read']}"])
    out = openpyxl.Workbook()
    HF, HFILL, F9 = Font(name="Arial", bold=True, color="FFFFFF", size=9), PatternFill("solid", fgColor="2F4F6F"), Font(name="Arial", size=9)

    def sheet(ws, title, note, head, data, widths):
        ws["A1"] = title; ws["A1"].font = Font(name="Arial", bold=True, size=13)
        ws["A2"] = note; ws["A2"].font = F9
        for j, (t, w) in enumerate(zip(head, widths), 1):
            c = ws.cell(4, j, t); c.font, c.fill, c.alignment = HF, HFILL, Alignment(wrap_text=True, vertical="center")
            ws.column_dimensions[L(j)].width = w
        ws.row_dimensions[4].height = 44
        for i, row in enumerate(data, 5):
            for j, v in enumerate(row, 1):
                c = ws.cell(i, j, v); c.font = F9; c.alignment = Alignment(wrap_text=isinstance(v, str) and len(v) > 40, vertical="top")
        ws.freeze_panes = "C5"; ws.sheet_view.showGridLines = False

    ws = out.active; ws.title = "Operating Rooms"
    sheet(ws, "Operating rooms: room target criteria by mode of operation",
          "MOT NSC air-side schematics and schedule of modes (Corr 2) for airflows and pressure; air changes from the room volume of the R22 workbook. "
          "Temperature, RH, air class and filter as applied in the workbook (MOT NSC, coded S).",
          ["Room", "Name", "Unit", "Area m²", "Height m", "Volume m³", "Normal: supply L/s", "Normal: supply ACH", "Normal: outdoor air L/s",
           "Normal: outdoor air ACH", "Set-back: supply L/s", "Set-back: supply ACH", "Set-back: outdoor air L/s", "Set-back: outdoor air ACH",
           "Single pass: supply = outdoor air L/s", "Single pass: ACH", "Pressure Pa (all modes)", "Temp min °C", "Temp max °C", "RH max %",
           "Air class", "Terminal filter", "Design supply in workbook L/s", "Pressure regime", "Source (as read)"],
          rows, [15, 26, 22, 7, 6, 7, 8, 7, 8, 7, 8, 7, 8, 7, 9, 7, 7, 6, 6, 6, 5, 7, 9, 9, 90])
    # sources compared
    cmp_rows = [
        ["Temperature", "18-25 °C", "18-25 °C (T.1.1.1.1 row 24; T.1.1.3.7)", "18-25 °C (MSOT p132, DSOT p111)", "18-25 °C (applied)", "Agree"],
        ["Relative humidity", "max 60 % (schedule of modes)", "40-60 % (T.1.1.1.1; T.1.1.3.7)", "30-60 %", "max 60 % (no minimum applied)",
         "Lower limit differs: HFDS 40 %, Booklet 30 %. Singapore conditions rarely reach the minimum; confirm which governs."],
        ["Pressure", "+25 Pa, held in set-back and single pass", "Positive", "+25 Pa (isolation OT +25 Pa, single pass)", "+25 Pa", "Agree"],
        ["Outdoor air", "per OT: 670-1,130 L/s normal; 315-685 L/s set-back", "5 ACH (min)", "5 ACH; isolation OT 25 ACH (single pass)",
         "per NSC", "NSC values exceed 5 ACH by a wide margin (see Operating Rooms)"],
        ["Total supply", "2,750 / 3,600 L/s normal", "25 ACH (min)", "25 ACH", "HEPA face area x 0.35 m/s (2,744 / 3,584 L/s)",
         "Workbook is the HEPA terminal airflow; within 0.5 % of the schedule of modes"],
        ["Modes", "Normal, set-back, single pass", "2 modes: single pass and recirculation; economic mode: reduced ACH", "After-hours N; set-back Y",
         "Normal (design)", "Agree in substance"],
        ["Filtration", "HEPA terminal (laminar flow)", "MERV 8 & 15 at AHU; laminar flow ceiling diffuser with HEPA, 1 No 3.2 x 3.2 m", "HEPA, air class 2 (isolation 4)",
         "HEPA, class 2 / 4", "Agree"],
        ["HEPA module face velocity", "0.35 m/s (HEPA schedule, OT modules)", "-", "-", "0.35 m/s",
         "Spec TS/ACMV/54 cl. 1.17.4 e): 0.25-0.4 m/s (i), or 0.127-0.178 m/s per ASHRAE 170 (ii); selection is the Employer's"],
        ["Returns", "-", "High and low level return / exhaust; low-level returns", "-", "-", "Design detail for the Contractor"],
        ["Standby", "-", "AHU with duty + hot standby fan and fan motor; essential power Y", "-", "-", "Plant requirement"],
        ["Hours", "Set-back out of session", "24 h", "After-hours N, set-back Y", "Normal", "Set-back mode covers the out-of-session hours"],
    ]
    w2 = out.create_sheet("Sources Compared")
    sheet(w2, "Operating theatre criteria: sources compared",
          "MOT NSC: schedule of modes IP-BH-160xx (Corr 2), HEPA schedule and ACMV specification (Corr 3). HFDS: Mechanical reverse brief T.1.1.1.1 row 24 "
          "(p39) and T.1.1.3.7 (p71). DD Booklet: MSOT Batch 1 p132, DSOT Batch 1 p111.",
          ["Criterion", "MOT NSC", "HFDS", "DD Booklet", "Applied in the R22 workbook", "Comment"], cmp_rows, [22, 36, 44, 36, 30, 60])
    sup = [
        ["Sterile Hold & Preparation", "+35 Pa", "2 / 25", "HEPA (class 1 DSOT, 2 MSOT)", "20-24 °C", "30-60 %", "Booklet; HFDS Sterile Core >25 ACH, 5 OA"],
        ["Anaesthetic Preparation", "+15 Pa", "3 / 15", "MERV 15", "18-25 °C", "30-60 %", "Booklet; HFDS 3 / 15"],
        ["Scrub", "Positive", "3 / 15", "MERV 8 & 15", "18-25 °C", "40-60 %", "HFDS T.1.1.3.7"],
        ["Clean Up & Dirty Utility", "-5 Pa", "2 / 20, single pass", "MERV 15", "20-24 °C", "≤60 %", "Booklet; HFDS 20 ACH exhaust"],
        ["Isolation OT: Ante Room (Staff)", "+35 Pa", "15 / 15, single pass", "HEPA", "18-25 °C", "30-60 %", "Booklet"],
        ["Isolation OT: Sterile Hold & Prep", "+30 Pa", "25 / 25, single pass", "HEPA", "18-25 °C", "30-60 %", "Booklet"],
        ["Isolation OT: Anaesthetic Prep", "-5 Pa", "15 / 15, single pass", "MERV 15", "18-25 °C", "30-60 %", "Booklet"],
        ["Isolation OT: Ante Room (Patient)", "-5 Pa", "15 / 15, single pass", "MERV 15", "18-25 °C", "30-60 %", "Booklet"],
        ["Clean Corridor", "Neutral", "2 / 7", "MERV 8 & 15", "24 ±1 °C", "max 65 %", "HFDS T.1.1.3.7"],
        ["Patient Corridor", "Neutral", "2 / 4", "MERV 8 & 15", "24 ±1 °C", "max 65 %", "HFDS T.1.1.3.7"],
    ]
    w3 = out.create_sheet("OT Suite Rooms")
    sheet(w3, "Rooms of the operating theatre suite (criteria rows)", "DD Booklet MSOT p132 / DSOT p111 and HFDS T.1.1.3.7.",
          ["Room", "Pressure", "Outdoor / total ACH", "Filter", "Temperature", "RH", "Source"], sup, [34, 10, 18, 26, 12, 10, 40])
    notes = [
        ["1", "Isolation operating rooms MSOT 04.02.05 and 04.02.06 ('Iso, NP') are positive +25 Pa in the schedule of modes and the Booklet; the name "
              "suggests negative-pressure capability. Confirm the pressure regime and the anteroom cascade."],
        ["2", "RH lower limit: HFDS 40 %, DD Booklet 30 %. The workbook applies only the 60 % maximum."],
        ["3", "Room heights: 3.0 m assumed for the operating rooms where no room layout sheet height is linked; the air changes scale with it."],
        ["4", "HEPA face velocity: the specification allows 0.25-0.4 m/s or the ASHRAE 170 range 0.127-0.178 m/s; the HEPA schedule uses 0.35 m/s "
              "(the workbook airflow). The Employer selects."],
        ["5", "Supply in the workbook is the HEPA terminal airflow (face area x 0.35 m/s): 2,744 / 3,584 L/s against 2,750 / 3,600 L/s in the schedule of modes."],
    ]
    w4 = out.create_sheet("Open Points")
    sheet(w4, "Open points", "For the Engineer's decision.", ["#", "Point"], notes, [4, 150])
    out.properties.creator = out.properties.lastModifiedBy = "AIGH ACMV"
    out.save(OUT)
    from src.sim.report import _neutral_props
    _neutral_props(OUT)
    print(OUT, len(rows))
    for r in rows:
        print(r[0], r[1][:22], r[3], r[4], r[6], r[7], r[8], r[9], r[10], r[12], r[14], r[16])


if __name__ == "__main__":
    main()
