"""Ceiling heights by room and department from the room layout sheets (RLS) and room data sheets (RDS) (Marcus, 29 Nov 2026).

The RDS give no room ceiling height (only ceiling finish, ceiling loading and door / window clear heights); they confirm the room type and its
sign-off revision. Ceiling heights come from the 'CH=' notes of the RLS (out/registers/rls_ceiling_heights.csv). A height is CONFIRMED when
it is read from the governing (latest) issue of the sheet in a signed-off set (DD Closure, AH sign off, clean sheets to AH & Contractor);
a height printed only on a Submitted or DD-comment issue is listed as NOT SIGNED OFF. Where a sheet prints several heights, D-035 takes the
highest (the room's), and the row is flagged.
``python3 -m src.registers_ceiling [--issue out/issue/DRAFT_2026-11-27_R22]``
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "out/registers"
csv.field_size_limit(1 << 30)


def stage(path: str) -> str:
    p = path.lower()
    if "dd closure" in p:
        return "DD Closure"
    if "clean sheets" in p:
        return "Clean sheets to AH & Contractor"
    if "sign off" in p or "sign-off set" in p:
        return "AH sign off"
    if "submitted" in p:
        return "Submitted"
    if "comment" in p:
        return "DD comments"
    return "other"


SIGNED = {"DD Closure", "Clean sheets to AH & Contractor", "AH sign off"}


def dept_name(path: str) -> str:
    m = re.match(r"DD Sign-OFF/(\d+)\s*-\s*([^/]+)/", path)
    return f"{int(m.group(1)):02d} {m.group(2).strip()}" if m else ""


def heights_m(row):
    vals = sorted({round(float(x) / 1000, 3) for x in re.findall(r"(\d{4})", row.get("heights_mm_as_printed") or "")})
    return vals


def rls_rows():
    rows = list(csv.DictReader((REG / "rls_ceiling_heights.csv").open(encoding="utf-8")))
    out = []
    for r in rows:
        if r.get("governing_issue") != "Y":
            continue
        hs = heights_m(r)
        if not hs:
            continue
        st = stage(r["rel_path"])
        out.append(dict(dept=dept_name(r["rel_path"]) or r["dept_no"], dept_no=r["dept_no"], code=r["room_type_code"], variant=r["variant"],
                        number=r["rls_number"], name=r["room_name"], heights=hs, height=hs[-1], several=len(hs) > 1, stage=st,
                        status="CONFIRMED" if st in SIGNED else "NOT SIGNED OFF", issue_date=r["issue_date"], revision=r["revision"],
                        drawing=r["drawing_no_title_block"], file=Path(r["rel_path"]).name, page=r["page"], text=r["heights_mm_as_printed"],
                        basis=("single value printed" if len(hs) == 1 else f"{len(hs)} heights printed; highest taken (D-035)")))
    return out


def rds_index():
    idx = {}
    for r in csv.DictReader((REG / "rds_summary.csv").open(encoding="utf-8")):
        key = (str(int(r["dept_no"])) if r["dept_no"].isdigit() else r["dept_no"], re.sub(r"[^A-Z0-9]", "", (r["room_code"] or "").upper()))
        idx.setdefault(key, []).append(r)
    return idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue", default="out/issue/DRAFT_2026-11-27_R22")
    a = ap.parse_args()
    issue = ROOT / a.issue
    rls = rls_rows()
    by_file = defaultdict(list)
    for r in rls:
        by_file[r["file"]].append(r)
    rds = rds_index()
    allrows = list(csv.DictReader((REG / "rls_ceiling_heights.csv").open(encoding="utf-8")))
    any_file = defaultdict(list)
    for r in allrows:
        any_file[Path(r["rel_path"]).name].append(r)
    gov_by_type = {(r["dept_no"], r["code"], r["variant"]): r for r in rls}
    # rooms of the issued workbooks (inputs of the build)
    rooms = []
    for f in sorted((ROOT / "out/loads/inputs").glob("D*.json")) + [ROOT / "out/loads/inputs_common/D00.json"]:
        d = json.loads(f.read_text(encoding="utf-8"))
        src = {s["id"]: s for s in d.get("sources", [])}
        wbname = f"D{d['department']['number']:0>2} {d['department']['name']}" if isinstance(d.get("department"), dict) else f.stem
        for r in d["rooms"]:
            p = r.get("prov")
            if isinstance(p, str):
                try:
                    p = ast.literal_eval(p)
                except (ValueError, SyntaxError):
                    p = {}
            pv = (p or {}).get("ceiling_height") or (p or {}).get("ceiling")
            code, sid = (pv[0], pv[1]) if pv else ("", "")
            s = src.get(sid, {})
            hit = None
            if sid.startswith("RLS-") and s.get("document"):
                cand = by_file.get(s["document"], [])
                hit = cand[0] if cand else None
            gov_note = ""
            if sid.startswith("RLS-") and not hit and s.get("document") in any_file:
                old = any_file[s["document"]][0]
                g = gov_by_type.get((old["dept_no"], old["room_type_code"], old["variant"]))
                gov_note = (f"; governing issue of this room type: {g['height']:.3f} m ({g['file']}, {g['issue_date']}, {g['stage']})" if g
                            else "; no governing issue of this room type prints a height")
            if sid.startswith("RLS-"):
                status = hit["status"] if hit else ("NON-GOVERNING ISSUE" if s.get("document") in any_file else "CONFIRMED?")
                basis = f"RLS {s.get('document', '')} p{(s.get('page') or '').replace('page ', '')}: '{s.get('text_as_read', '')}'{gov_note}"
            else:
                status, basis = "NO RLS HEIGHT", "assumed 3.0 m (no room layout sheet height linked to this room)"
            rcode = re.sub(r"[^A-Z0-9]", "", ((s.get("location") or "").replace("room type ", "").split(";")[0]).upper())
            rd = rds.get((str(int(hit["dept_no"])) if hit and hit["dept_no"].isdigit() else "", rcode), []) if hit else []
            rooms.append(dict(workbook=wbname, no=r["number"], name=r.get("name"), storey=r.get("storey"), unit=r.get("ahu") or r.get("system_type") or "",
                              height=r.get("ceiling_height_m"), code=code, status=status, basis=basis,
                              stage=hit["stage"] if hit else "", issue_date=hit["issue_date"] if hit else "",
                              printed=", ".join(f"{x:.3f}" for x in hit["heights"]) if hit else "", several="Y" if hit and hit["several"] else "",
                              rls_dept=hit["dept"] if hit else "", rds=f"{rd[0]['revision']} {rd[0]['date']}".strip() if rd else ""))
    # candidate sheets for rooms with no RLS link: same department folder, same room name (for review; not applied)
    norm = lambda t: re.sub(r"[^a-z0-9]", "", re.sub(r"\(.*?\)", "", str(t or "").lower()))
    by_name = defaultdict(list)
    for t in rls:
        by_name[(t["dept_no"].zfill(2), norm(t["name"]))].append(t)
    for r in rooms:
        r["cand"] = ""
        r["cand_h"] = None
        if r["status"] != "NO RLS HEIGHT":
            continue
        hits = by_name.get((r["workbook"][1:3], norm(r["name"])), [])
        if hits:
            conf = [h for h in hits if h["status"] == "CONFIRMED"] or hits
            hs = sorted({h["height"] for h in conf})
            r["cand_h"] = hs[0] if len(hs) == 1 else None
            r["cand"] = "; ".join(f"{h['code']}{('/' + h['variant']) if h['variant'] else ''} {h['height']:.2f} m {h['status'].lower()} ({h['file']})" for h in conf[:3])
    # ------------------------------------------------------------------ workbook
    wb = openpyxl.Workbook()
    HF, HFILL = Font(name="Arial", bold=True, color="FFFFFF", size=9), PatternFill("solid", fgColor="2F4F6F")
    F9 = Font(name="Arial", size=9)
    COL = {"NON-GOVERNING ISSUE": "F8CBAD", "CONFIRMED": "E2EFDA", "NOT SIGNED OFF": "FFF2CC", "NO RLS HEIGHT": "F2F2F2", "CONFIRMED?": "FCE4D6"}

    def sheet(title, head, rows, widths, status_col=None, note=None):
        ws = wb.create_sheet(title)
        ws["A1"] = title
        ws["A1"].font = Font(name="Arial", bold=True, size=13)
        if note:
            ws["A2"] = note
            ws["A2"].font = F9
        for j, (h, w) in enumerate(zip(head, widths), 1):
            c = ws.cell(4, j, h)
            c.font, c.fill, c.alignment = HF, HFILL, Alignment(wrap_text=True, vertical="center")
            ws.column_dimensions[L(j)].width = w
        ws.row_dimensions[4].height = 30
        for i, row in enumerate(rows, 5):
            for j, v in enumerate(row, 1):
                c = ws.cell(i, j, v)
                c.font = F9
            if status_col:
                st = row[status_col - 1]
                if st in COL:
                    ws.cell(i, status_col).fill = PatternFill("solid", fgColor=COL[st])
        ws.freeze_panes = "C5"
        ws.auto_filter.ref = f"A4:{L(len(head))}{max(5, 4 + len(rows))}"
        ws.sheet_view.showGridLines = False
        return ws

    # summary by issued workbook (department)
    summ = defaultdict(Counter)
    hts = defaultdict(Counter)
    for r in rooms:
        summ[r["workbook"]][r["status"]] += 1
        summ[r["workbook"]]["rooms"] += 1
        summ[r["workbook"]]["cand"] += 1 if r.get("cand") else 0
        if r["status"].startswith("CONFIRMED"):
            hts[r["workbook"]][r["height"]] += 1
    srows = [[k, v["rooms"], v["CONFIRMED"] + v["CONFIRMED?"], v["NOT SIGNED OFF"], v["NON-GOVERNING ISSUE"], v["NO RLS HEIGHT"], v["cand"],
              round(100 * (v["CONFIRMED"] + v["CONFIRMED?"]) / v["rooms"]), ", ".join(f"{h:.2f} m x{n}" for h, n in sorted(hts[k].items()))]
             for k, v in sorted(summ.items())]
    tot = Counter()
    for k, v in summ.items():
        tot.update(v)
    srows.append(["TOTAL", tot["rooms"], tot["CONFIRMED"] + tot["CONFIRMED?"], tot["NOT SIGNED OFF"], tot["NON-GOVERNING ISSUE"], tot["NO RLS HEIGHT"], tot["cand"],
                  round(100 * (tot["CONFIRMED"] + tot["CONFIRMED?"]) / tot["rooms"]), ""])
    sheet("Summary by Department", ["Department workbook (R22)", "Rooms", "Confirmed RLS height", "RLS height, not signed off", "RLS height from a non-governing issue",
                                    "No RLS height (3.0 m assumed)", "of which with a candidate RLS by name", "Confirmed %", "Confirmed heights (rooms)"],
          srows, [44, 7, 10, 10, 11, 12, 11, 9, 60],
          note="Rooms of the R22 department workbooks. Confirmed = governing issue of the room layout sheet in a signed-off set (DD Closure, AH sign off, "
               "clean sheets to AH & Contractor).")
    del wb["Sheet"]
    rrows = [[r["workbook"], r["no"], r["name"], r["storey"], r["unit"], r["height"], r["status"], r["printed"], r["several"], r["stage"], r["issue_date"],
              r["rls_dept"], r["rds"], r["cand_h"], r["cand"], r["basis"]] for r in sorted(rooms, key=lambda x: (x["workbook"], x["no"]))]
    sheet("Rooms", ["Workbook", "Room", "Name", "Storey", "Unit / system", "Ceiling height used m", "Status", "Heights printed on RLS m",
                    "Several heights (D-035 highest)", "RLS set", "RLS issue date", "RLS department", "RDS revision (room type)",
                    "Candidate height m (to confirm)", "Candidate RLS by room name, same department (not applied)", "Basis"],
          rrows, [22, 17, 28, 6, 26, 8, 13, 12, 8, 18, 9, 26, 16, 9, 60, 80], status_col=7,
          note="One row per room. 'Ceiling height used' is the value in the R22 workbook. 'CONFIRMED?' = linked to an RLS but the sheet's set was not identified.")
    lrows = [[r["dept"], r["code"], r["variant"], r["number"], r["name"], r["height"], ", ".join(f"{x:.3f}" for x in r["heights"]), r["basis"], r["status"],
              r["stage"], r["issue_date"], r["revision"], r["drawing"], r["file"], r["page"], r["text"]]
             for r in sorted(rls, key=lambda x: (x["dept"], x["code"], x["variant"]))]
    sheet("RLS Room Types", ["Department (DD sign-off folder)", "Room type code", "Variant", "RLS no.", "Room name", "Ceiling height m", "All heights printed m",
                             "Basis", "Status", "Set", "Issue date", "Revision", "Drawing no.", "File", "Page", "Text as printed"],
          lrows, [30, 14, 9, 7, 34, 8, 14, 30, 13, 18, 9, 9, 26, 50, 5, 30], status_col=9,
          note="Governing issue of every room layout sheet that prints a ceiling height, all departments (Inpatient and Tower). One row per sheet.")
    crows = [[r["dept"], r["code"], r["variant"], r["name"], ", ".join(f"{x:.3f}" for x in r["heights"]), r["height"], r["file"], r["page"]]
             for r in rls if r["several"]]
    sheet("Several Heights", ["Department", "Room type code", "Variant", "Room name", "Heights printed m", "Taken m (highest, D-035)", "File", "Page"],
          crows, [30, 14, 9, 34, 16, 10, 50, 5], note="Sheets that print more than one ceiling height (ceiling bulkheads, local drops). Confirm the room's height.")
    dsum = defaultdict(Counter)
    for r in rls:
        dsum[r["dept"]][(r["status"], r["height"])] += 1
    drows = []
    for dname, c in sorted(dsum.items()):
        conf = Counter({h: n for (st, h), n in c.items() if st == "CONFIRMED"})
        nso = Counter({h: n for (st, h), n in c.items() if st != "CONFIRMED"})
        drows.append([dname, sum(conf.values()), ", ".join(f"{h:.2f} m x{n}" for h, n in sorted(conf.items())), sum(nso.values()),
                      ", ".join(f"{h:.2f} m x{n}" for h, n in sorted(nso.items()))])
    sheet("RLS by Department", ["Department", "Room types confirmed", "Confirmed heights (room types)", "Room types not signed off", "Heights not signed off"],
          drows, [34, 10, 60, 10, 50], note="All departments of the DD sign-off folders, including those outside the Inpatient workbooks (Tower).")
    wm = wb.create_sheet("Method")
    for i, line in enumerate((__doc__ or "").strip().splitlines(), 1):
        if "python3" in line or "``" in line:
            continue
        wm.cell(i, 1, line).font = F9
    wm.column_dimensions["A"].width = 150
    out = issue / "AIGH_IP_Ceiling_Heights_RLS_RDS.xlsx"
    wb.properties.creator = wb.properties.lastModifiedBy = "AIGH ACMV"
    wb.save(out)
    from src.sim.report import _neutral_props
    _neutral_props(out)
    print(out, "rooms", len(rooms), Counter(r["status"] for r in rooms), "rls types", len(rls), Counter(r["status"] for r in rls))


if __name__ == "__main__":
    main()
