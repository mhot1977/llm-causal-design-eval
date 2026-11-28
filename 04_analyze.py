# 04_analyze.py - analyze the holdout results for Prompt A and Prompt B
# Usage: python 04_analyze.py
# Reads scenarios.csv (id, label, split only) and the two holdout scoring sheets (id, coded_method only).
# Prints the results and saves them to results/analysis_holdout.txt (never overwrites).
import csv
import sys
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook
from scipy.stats import binomtest

BASE = Path(__file__).resolve().parent
SCENARIOS = BASE / "scenarios.csv"
SHEETS = {p: BASE / "scoring" / f"score_{p}_holdout.xlsx" for p in ("A", "B")}
OUT = BASE / "results" / "analysis_holdout.txt"

# Label order follows DESIGN.md
LABELS = ["A/B test", "geo experiment", "switchback", "DID", "staggered DID", "synthetic control",
          "selection on observables", "IV", "RDD", "not identifiable"]
CODES = LABELS + ["other"]
N_HOLDOUT = 40
SENS_ID, SENS_LABEL = "S11", "not identifiable"


def text(value):
    return "" if value is None else str(value).strip()


def stop(problems):
    sys.exit("Stopped; no results saved.\n" + "\n".join(f"  - {p}" for p in problems))


def read_labels(problems):
    """Return {id: label} for the holdout rows of scenarios.csv."""
    labels = {}
    with open(SCENARIOS, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if text(row["split"]) != "holdout":
                continue
            sid, label = text(row["id"]), text(row["label"])
            if not sid:
                problems.append("scenarios.csv: a holdout row has a blank id")
            if sid in labels:
                problems.append(f"scenarios.csv: duplicated holdout id {sid}")
            if label not in LABELS:
                problems.append(f"scenarios.csv: {sid} has an unknown label {label!r}")
            labels[sid] = label
    if len(labels) != N_HOLDOUT:
        problems.append(f"scenarios.csv: expected {N_HOLDOUT} holdout ids, found {len(labels)}")
    return labels


def read_codes(path, holdout_ids, problems):
    """Return {id: coded_method} from one scoring sheet."""
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        if "scoring" not in wb.sheetnames:
            stop([f"{path.name}: no sheet named 'scoring'"])
        rows = wb["scoring"].iter_rows(values_only=True)
        header = [text(v) for v in next(rows, ())]
        if "id" not in header or "coded_method" not in header:
            stop([f"{path.name}: columns 'id' and 'coded_method' are required"])
        i_id, i_code = header.index("id"), header.index("coded_method")
        pairs = []
        for number, row in enumerate(rows, start=2):
            sid = text(row[i_id]) if i_id < len(row) else ""
            code = text(row[i_code]) if i_code < len(row) else ""
            if sid or code:  # skip rows where both are empty
                pairs.append((number, sid, code))
    finally:
        wb.close()

    for number, sid, code in pairs:
        where = f"{path.name} row {number} (id {sid!r})"
        if not code:
            problems.append(f"{where}: coded_method is blank")
        elif code not in CODES:
            problems.append(f"{where}: coded_method {code!r} is not one of the {len(CODES)} options")
    counts = Counter(sid for _, sid, _ in pairs)
    duplicated = sorted(s for s, n in counts.items() if n > 1)
    missing = sorted(set(holdout_ids) - set(counts))
    extra = sorted(set(counts) - set(holdout_ids))
    for name, ids in (("duplicated", duplicated), ("missing", missing), ("extra", extra)):
        if ids:
            problems.append(f"{path.name}: {name} ids: {', '.join(repr(s) for s in ids)}")
    return {sid: code for _, sid, code in pairs}


def accuracy_and_mcnemar(labels, codes):
    """Steps 1 and 2 as a list of output lines."""
    ids = sorted(labels)
    n = len(ids)
    correct = {p: {s: codes[p][s] == labels[s] for s in ids} for p in codes}

    lines = ["1. Accuracy with 95% Clopper-Pearson (exact binomial) confidence interval"]
    for p in ("A", "B"):
        k = sum(correct[p].values())
        ci = binomtest(k, n).proportion_ci(confidence_level=0.95, method="exact")
        lines.append(f"   Prompt {p}: {k}/{n} correct, accuracy {k / n:.1%}, "
                     f"95% CI [{ci.low:.1%}, {ci.high:.1%}]")

    table = Counter((correct["A"][s], correct["B"][s]) for s in ids)
    a_only, b_only = table[(True, False)], table[(False, True)]
    lines += ["", "2. Paired table and exact McNemar test",
              f"   {'':12}{'B correct':>11}{'B wrong':>11}{'total':>8}"]
    for name, a in (("A correct", True), ("A wrong", False)):
        lines.append(f"   {name:12}{table[(a, True)]:>11}{table[(a, False)]:>11}"
                     f"{table[(a, True)] + table[(a, False)]:>8}")
    lines.append(f"   {'total':12}{table[(True, True)] + table[(False, True)]:>11}"
                 f"{table[(True, False)] + table[(False, False)]:>11}{n:>8}")
    lines.append(f"   Discordant pairs: A only correct = {a_only}, B only correct = {b_only}")
    if a_only + b_only == 0:
        lines.append("   Exact McNemar, two-sided: p = 1.0000 (there were no discordant pairs)")
    else:
        pvalue = binomtest(a_only, a_only + b_only, 0.5, alternative="two-sided").pvalue
        lines.append(f"   Exact McNemar, two-sided: p = {pvalue:.4f}")
    return lines


def by_label(labels, codes):
    lines = ["3. Accuracy by label",
             f"   {'label':26}{'n':>3}{'A correct':>11}{'B correct':>11}"]
    for label in LABELS:
        ids = [s for s in labels if labels[s] == label]
        a, b = (sum(codes[p][s] == label for s in ids) for p in ("A", "B"))
        lines.append(f"   {label:26}{len(ids):>3}{a:>11}{b:>11}")
    return lines


def wrong_list(labels, codes):
    wrong = [s for s in sorted(labels) if codes["A"][s] != labels[s] or codes["B"][s] != labels[s]]
    lines = [f"4. Scenarios where A or B is wrong ({len(wrong)})"]
    if not wrong:
        return lines + ["   none"]
    lines.append(f"   {'id':6}{'label':26}{'A coding':26}B coding")
    for s in wrong:
        lines.append(f"   {s:6}{labels[s]:26}{codes['A'][s]:26}{codes['B'][s]}")
    return lines


def sensitivity(labels, codes):
    changed = {**labels, SENS_ID: SENS_LABEL}  # in memory only
    word = {True: "correct", False: "wrong"}
    lines = [f"5. Sensitivity analysis: correct answer for {SENS_ID} set to '{SENS_LABEL}'",
             f"   {SENS_ID} original label: {labels[SENS_ID]}"]
    for p in ("A", "B"):
        code = codes[p][SENS_ID]
        lines.append(f"   Prompt {p} coding: {code} (before: {word[code == labels[SENS_ID]]}, "
                     f"after: {word[code == SENS_LABEL]})")
    return lines + [""] + accuracy_and_mcnemar(changed, codes)


def main():
    exists_message = f"{OUT} already exists; not overwriting. No analysis was run."
    if OUT.exists():
        sys.exit(exists_message)

    problems = []
    labels = read_labels(problems)
    codes = {p: read_codes(path, labels, problems) for p, path in SHEETS.items()}
    if SENS_ID not in labels:
        problems.append(f"sensitivity analysis: {SENS_ID} is not in the holdout set")
    elif labels[SENS_ID] == SENS_LABEL:
        problems.append(f"sensitivity analysis: {SENS_ID} is already labeled '{SENS_LABEL}'")
    if problems:
        stop(problems)

    lines = [f"Holdout analysis ({len(labels)} scenarios)", ""]
    for block in (accuracy_and_mcnemar(labels, codes), by_label(labels, codes),
                  wrong_list(labels, codes), sensitivity(labels, codes)):
        lines += block + [""]
    report = "\n".join(lines)

    try:
        with open(OUT, "x", encoding="utf-8") as f:  # "x" fails if the file exists
            f.write(report)
    except FileExistsError:
        sys.exit(exists_message)
    print(report)
    print(f"Saved to {OUT}")


if __name__ == "__main__":
    main()
