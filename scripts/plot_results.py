#!/usr/bin/env python3
"""Ve congestion vs CORE_UTILIZATION (mean +- std qua cac GRT seed)."""
import sys
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").expanduser()
m = pd.read_csv(root / "data" / "manifest.csv")
m = m[m["status"] == "dat"]
cols = ["y_median", "y_p95", "corr_rudy_y"]

g = m.groupby(["platform", "core_utilization"])[cols].agg(["mean", "std", "count"])
g.columns = [f"{a}_{b}" for a, b in g.columns]
g = g.reset_index()
(root / "figures").mkdir(exist_ok=True)
g.round(5).to_csv(root / "figures" / "summary_by_utilization.csv", index=False)

titles = {
    "y_median": "Median usage/capacity",
    "y_p95": "P95 usage/capacity",
    "corr_rudy_y": "Pearson r (RUDY, Y)",
}
fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
for ax, c in zip(axes, cols):
    for plat, d in g.groupby("platform"):
        ax.errorbar(d["core_utilization"], d[f"{c}_mean"],
                    yerr=d[f"{c}_std"].fillna(0), marker="o", capsize=3, label=plat)
    ax.set_xlabel("CORE_UTILIZATION (%)")
    ax.set_title(titles[c])
    ax.grid(alpha=0.3)
axes[0].legend()
fig.suptitle("jpeg: congestion vs utilization (mean +/- std, 3 GRT seeds)")
fig.tight_layout()
out = root / "figures" / "utilization_vs_congestion.png"
fig.savefig(out, dpi=150)
print("Da ghi", out)
print(g.round(4).to_string(index=False))
