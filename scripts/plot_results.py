#!/usr/bin/env python3
"""Ve congestion vs CORE_UTILIZATION (mean +- std).
Hang tren : bien thien theo seed global route (GRT_SEED 1,2,3).
Hang duoi : bien thien theo seed placement (GPL_RANDOM_SEED mac dinh, 2, 3; GRT_SEED=1)."""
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
titles = {"y_median": "Median usage/capacity",
          "y_p95": "P95 usage/capacity",
          "corr_rudy_y": "Pearson r (RUDY, Y)"}

groups = {
    "GRT seed (1, 2, 3)": m[m["variant"].str.fullmatch(r"u\d+_s\d+")],
    "Placement seed (mac dinh, 2, 3)": m[m["variant"].str.fullmatch(r"u\d+_s1(_p\d+)?")],
}

rows = []
for name, df in groups.items():
    g = df.groupby(["platform", "core_utilization"])[cols].agg(["mean", "std", "count"])
    g.columns = [f"{a}_{b}" for a, b in g.columns]
    g = g.reset_index()
    g.insert(0, "group", name)
    rows.append(g)
summary = pd.concat(rows, ignore_index=True)
(root / "figures").mkdir(exist_ok=True)
summary.round(5).to_csv(root / "figures" / "summary_by_utilization.csv", index=False)

fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharey="col")
for r, (name, _) in enumerate(groups.items()):
    g = summary[summary["group"] == name]
    for c_i, c in enumerate(cols):
        ax = axes[r][c_i]
        for plat, d in g.groupby("platform"):
            ax.errorbar(d["core_utilization"], d[f"{c}_mean"],
                        yerr=d[f"{c}_std"].fillna(0), marker="o", capsize=3, label=plat)
        ax.grid(alpha=0.3)
        if r == 0:
            ax.set_title(titles[c])
        if r == 1:
            ax.set_xlabel("CORE_UTILIZATION (%)")
        if c_i == 0:
            ax.set_ylabel(name)
axes[0][0].legend()
fig.suptitle("jpeg: congestion vs utilization (mean +/- std, 3 seeds moi hang)")
fig.tight_layout()
out = root / "figures" / "utilization_vs_congestion.png"
fig.savefig(out, dpi=150)
print("Da ghi", out)
pd.set_option("display.width", 250)
print(summary.round(4).drop(columns=[c for c in summary.columns if c.endswith("_count") and c != "y_median_count"]).to_string(index=False))
