# 01_split.py - assign development/holdout split (run once, before any agent run)
# Rule: within each label, 2 development and 4 holdout scenarios.
# If a label has subtle scenarios, the development set gets 1 clear and 1 subtle scenario
# (drawn at random within each difficulty), so both the development and holdout sets keep
# subtle scenarios for that label. Labels with no subtle scenarios: 2 drawn at random.
# Revised 2026-11-20 before any agent run: the first version stratified only the experimental
# labels, which put both subtle IV and both subtle staggered DID scenarios into development.
import csv
import random

SEED = 20261120

path = "scenarios.csv"
with open(path, encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
fields = list(rows[0].keys())

rng = random.Random(SEED)
for label in sorted({r["label"] for r in rows}):
    group = sorted([r for r in rows if r["label"] == label], key=lambda r: r["id"])
    clear = [r for r in group if r["difficulty"] == "clear"]
    subtle = [r for r in group if r["difficulty"] == "subtle"]
    if subtle:
        dev_ids = {rng.choice(clear)["id"], rng.choice(subtle)["id"]}
    else:
        dev_ids = {r["id"] for r in rng.sample(group, 2)}
    for r in group:
        r["split"] = "development" if r["id"] in dev_ids else "holdout"

with open(path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)

# check: 20 development / 40 holdout, 2 development per label
for label in sorted({r["label"] for r in rows}):
    dev = [r["id"] + "(" + r["difficulty"] + ")" for r in rows if r["label"] == label and r["split"] == "development"]
    print(f"{label:26s} dev: {', '.join(dev)}")
for sp in ("development", "holdout"):
    sub = [r for r in rows if r["split"] == sp]
    print(sp, len(sub), "| subtle:", sum(r["difficulty"] == "subtle" for r in sub))
