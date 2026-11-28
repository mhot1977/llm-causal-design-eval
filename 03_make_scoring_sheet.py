# 03_make_scoring_sheet.py - make a blind scoring sheet from a results file
# Usage: python 03_make_scoring_sheet.py A development
# The sheet has the answers only; the true labels are not included (blind scoring by the author).
import csv
import os
import sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

prompt, split = sys.argv[1], sys.argv[2]
src = os.path.join("results", f"results_prompt_{prompt}_{split}.csv")
out = os.path.join("scoring", f"score_{prompt}_{split}.xlsx")
if os.path.exists(out):
    sys.exit(f"{out} already exists; not overwriting.")

with open(src, encoding="utf-8", newline="") as f:
    rows = sorted(csv.DictReader(f), key=lambda r: r["id"])

options = ["A/B test", "geo experiment", "switchback", "DID", "staggered DID", "synthetic control",
           "selection on observables", "IV", "RDD", "not identifiable", "other"]

wb = Workbook()
ws = wb.active
ws.title = "scoring"
ws.append(["id", "answer", "coded_method", "notes"])
for r in rows:
    ws.append([r["id"], r["answer"], "", ""])

for c in ws[1]:
    c.font = Font(bold=True)
ws.column_dimensions["A"].width = 6
ws.column_dimensions["B"].width = 110
ws.column_dimensions["C"].width = 24
ws.column_dimensions["D"].width = 40
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "B2"

lists = wb.create_sheet("options")
for o in options:
    lists.append([o])
dv = DataValidation(type="list", formula1=f"=options!$A$1:$A${len(options)}", allow_blank=True)
ws.add_data_validation(dv)
dv.add(f"C2:C{len(rows) + 1}")

wb.save(out)
print(f"saved {out} with {len(rows)} answers")
