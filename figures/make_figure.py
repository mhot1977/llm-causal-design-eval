# Holdout accuracy with 95% Clopper-Pearson CI (values recomputed from counts)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import binomtest

n = 40
rows = [("Prompt B", 39), ("Prompt A", 36)]          # top to bottom: B, A
BLUE, TXT, TXT2, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"

fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=200)
fig.patch.set_facecolor("white")
for y, (name, k) in enumerate(rows):
    ci = binomtest(k, n).proportion_ci(confidence_level=0.95, method="exact")
    lo, hi, p = 100*ci.low, 100*ci.high, 100*k/n
    ax.plot([lo, hi], [y, y], color=BLUE, lw=2, solid_capstyle="round", zorder=2)
    ax.scatter([p], [y], s=70, color=BLUE, edgecolor="white", linewidth=2, zorder=3)
    ax.text(hi + 1.2, y, f"{k}/{n} = {p:.1f}%   [{lo:.1f}, {hi:.1f}]",
            va="center", ha="left", fontsize=9, color=TXT)
ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=10, color=TXT)
ax.set_ylim(-0.6, len(rows) - 0.4)
ax.set_xlim(60, 125)
ax.set_xticks([60, 70, 80, 90, 100])
ax.set_xlabel("Accuracy on 40 holdout scenarios (%), with 95% Clopper-Pearson CI", fontsize=9, color=TXT2)
ax.tick_params(axis="x", colors=TXT2, labelsize=9, length=0)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.set_title("Holdout accuracy by prompt", loc="left", fontsize=11, color=TXT, pad=8)
fig.text(0.01, 0.02, "Paired comparison (same 40 scenarios): B only correct 4, A only correct 1; exact McNemar p = 0.375.",
         fontsize=8, color=TXT2)
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig("holdout_accuracy.png", facecolor="white")
