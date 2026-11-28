import csv, shutil, subprocess, sys, tempfile
from math import comb
from pathlib import Path
from openpyxl import Workbook

SRC = Path(sys.argv[1])
TMP = tempfile.TemporaryDirectory(prefix="test_analyze_")  # in the system temp folder; deleted on exit
L = ["A/B test", "geo experiment", "switchback", "DID", "staggered DID", "synthetic control",
     "selection on observables", "IV", "RDD", "not identifiable"]
IDS = [f"S{i:02d}" for i in range(1, 41)]
TRUE = {s: L[i % 10] for i, s in enumerate(IDS)}


def wrong_for(label):
    return "other" if label != "other" else "IV"


def base():
    a, b = dict(TRUE), dict(TRUE)
    for s in ["S01", "S02", "S03", "S04", "S05", "S06"]:
        a[s] = wrong_for(TRUE[s])
    a["S11"] = "not identifiable"
    for s in ["S05", "S06", "S07"]:
        b[s] = wrong_for(TRUE[s])
    a["S08"] = f"  {a['S08']}  "  # padding must still match
    return dict(TRUE), list(a.items()), list(b.items())


def run(labels, a, b, split_override={}, existing=None):
    d = Path(tempfile.mkdtemp(dir=TMP.name))
    shutil.copy(SRC, d / "04_analyze.py")
    (d / "scoring").mkdir(); (d / "results").mkdir()
    with open(d / "scenarios.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "text", "label", "split"])
        for s, lab in labels.items():
            w.writerow([s, "made up", lab, split_override.get(s, "holdout")])
        w.writerow(["D01", "made up", "junk", "development"])
    for p, rows in (("A", a), ("B", b)):
        wb = Workbook(); ws = wb.active; ws.title = "scoring"
        ws.append(["id", "answer", "coded_method", "notes"])
        for s, c in rows:
            ws.append([s, "made up", c, ""])
        wb.save(d / "scoring" / f"score_{p}_holdout.xlsx")
    out = d / "results" / "analysis_holdout.txt"
    if existing is not None:
        out.write_text(existing)
    r = subprocess.run([sys.executable, str(d / "04_analyze.py")], capture_output=True, text=True)
    return r, (out.read_text() if out.exists() else None)


def cp(k, n):
    cdf = lambda x, p: sum(comb(n, i) * p**i * (1 - p)**(n - i) for i in range(x + 1))
    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if f(m) else (lo, m)
        return lo
    low = 0.0 if k == 0 else solve(lambda p: 1 - cdf(k - 1, p) < 0.025)
    high = 1.0 if k == n else solve(lambda p: cdf(k, p) > 0.025)
    return f"{k}/{n} correct, accuracy {k/n:.1%}, 95% CI [{low:.1%}, {high:.1%}]"


fails = 0
def check(name, cond):
    global fails
    fails += not cond
    print("PASS" if cond else "FAIL", name)


r, saved = run(*base())
print(r.stdout, r.stderr)
main, sens = r.stdout.split("5. Sensitivity")
check("exit ok", r.returncode == 0)
check("saved equals printed", saved is not None and r.stdout.startswith(saved))
check("main A", "Prompt A: " + cp(33, 40) in main)
check("main B", "Prompt B: " + cp(37, 40) in main)
check("main discordant", "A only correct = 1, B only correct = 5" in main)
check("main p", f"p = {14/64:.4f}" in main)
check("sens A", "Prompt A: " + cp(34, 40) in sens)
check("sens B", "Prompt B: " + cp(36, 40) in sens)
check("sens discordant", "A only correct = 2, B only correct = 4" in sens)
check("sens p", f"p = {44/64:.4f}" in sens)
rows = {l[3:29].strip(): l[29:].split() for l in main.splitlines() if l[3:29].strip() in L}
exp = {lab: [str(4), str(sum(c.strip() == lab for s, c in base()[1] if TRUE[s] == lab)),
             str(sum(c == lab for s, c in base()[2] if TRUE[s] == lab))] for lab in L}
check("by label", rows == exp)
check("wrong list count", "A or B is wrong (8)" in main)

t = dict(TRUE)
r, _ = run(t, list(t.items()), list(t.items()))
check("no discordant", r.returncode == 0 and "there were no discordant pairs" in r.stdout and cp(40, 40) in r.stdout)


def stops(name, expect, labels=None, a=None, b=None, **kw):
    l0, a0, b0 = base()
    r, saved = run(labels or l0, a or a0, b or b0, **kw)
    check(name, r.returncode != 0 and saved is None and expect in r.stderr)
    if expect not in r.stderr:
        print(r.stderr)


l0, a0, b0 = base()
stops("blank code", "is blank", a=[(s, "" if s == "S09" else c) for s, c in a0])
stops("wrong case", "not one of", b=[(s, "did" if s == "S04" else c) for s, c in b0])
stops("bad label", "unknown label", labels={**l0, "S09": "Rdd"})
stops("missing id", "missing ids", a=a0[:-1])
stops("extra id", "extra ids", a=a0 + [("S99", "IV")])
stops("duplicate id", "duplicated ids", b=b0 + [b0[0]])
stops("S11 not holdout", "S11 is not in the holdout", split_override={"S11": "development"})
stops("S11 already NI", "already labeled", labels={**l0, "S11": "not identifiable"})
r, saved = run(*base(), existing="keep me")
check("no overwrite", r.returncode != 0 and saved == "keep me" and "already exists" in r.stderr)
print("failures:", fails)
