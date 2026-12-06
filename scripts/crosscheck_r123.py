#!/usr/bin/env python3
"""crosscheck_r123.py — tinh lai 8 con so bang cach viet KHAC (scipy, np.polyfit) de doi chieu.

Dung boi nguoi kiem cheo (T). Cung dinh nghia voi analyze_r123.py, khac ma nguon:
  KS bang scipy.stats.ks_2samp, Pearson bang scipy.stats.pearsonr, duong thang bang np.polyfit.
Cach dung:
  python3 crosscheck_r123.py --data THU_MUC_NPZ                    (in 8 con so)
  python3 crosscheck_r123.py --data THU_MUC_NPZ --compare results_r123.json   (so voi ket qua cua D)
Ket luan: moi con so lech < 0.001 la KHOP. Lech hon thi tim loi truoc khi dung con so vao bai.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

A, B = "sky130hd", "asap7"


def load(root):
    rows = []
    for f in sorted(Path(root).rglob("*.npz")):
        p = f.stem.split("_")
        if p[0] not in (A, B):
            continue
        z = np.load(f)
        m = z["mask"].astype(bool)
        if m.mean() < 0.99 or z["Y"][m].std() <= 1e-3:
            continue
        ok = m & np.isfinite(z["Y"]) & np.isfinite(z["X"]).all(axis=0)
        rows.append((p[0], p[1], z["X"][2][ok], z["Y"][ok]))
    return rows


def cat(rows, pdk, design=None, skip=None, col=2):
    sel = [r[col] for r in rows
           if r[0] == pdk and (design is None or r[1] == design) and (skip is None or r[1] != skip)]
    return np.concatenate(sel)


def nrmse(t, p):
    return np.sqrt(np.mean((t - p) ** 2)) / (t.max() - t.min())


def gap(rows, src, dst):
    designs = sorted({r[1] for r in rows if r[0] == A} & {r[1] for r in rows if r[0] == B})
    g = []
    for d in designs:
        cd, yd = cat(rows, dst, skip=d), cat(rows, dst, skip=d, col=3)
        ct, yt = cat(rows, dst, design=d), cat(rows, dst, design=d, col=3)
        cs, ys = cat(rows, src, skip=d), cat(rows, src, skip=d, col=3)
        k_in = np.polyfit(cd, yd, 1)
        k_zs = np.polyfit(cs, ys, 1)
        g.append(nrmse(yt, np.polyval(k_zs, ct)) - nrmse(yt, np.polyval(k_in, ct)))
    return float(np.mean(g))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--compare")
    a = ap.parse_args()
    rows = load(a.data)
    if not rows:
        sys.exit("Khong co mau dat QC.")
    out = {
        "n_layouts": len(rows),
        "r1_ks_rudy": stats.ks_2samp(cat(rows, A), cat(rows, B)).statistic,
        f"r2_overflow_{A}": float((cat(rows, A, col=3) > 1).mean()),
        f"r2_overflow_{B}": float((cat(rows, B, col=3) > 1).mean()),
        f"r2_pearson_rudy_y_{A}": stats.pearsonr(cat(rows, A), cat(rows, A, col=3))[0],
        f"r2_pearson_rudy_y_{B}": stats.pearsonr(cat(rows, B), cat(rows, B, col=3))[0],
        f"r3_gap_{A}_to_{B}": gap(rows, A, B),
        f"r3_gap_{B}_to_{A}": gap(rows, B, A),
    }
    print("=== CROSSCHECK (cach tinh khac) ===")
    for k, v in out.items():
        print(f"{k:<28} {v:.4f}" if k != "n_layouts" else f"{k:<28} {v}")
    if a.compare:
        ref = json.load(open(a.compare))
        print("\n=== SO VOI", a.compare, "===")
        bad = 0
        for k, v in out.items():
            d = abs(float(v) - float(ref[k]))
            flag = "KHOP" if d < 1e-3 else "LECH"
            bad += flag == "LECH"
            print(f"{k:<28} crosscheck={float(v):.4f}  ban_chinh={float(ref[k]):.4f}  {flag}")
        print("\nKET LUAN:", "tat ca KHOP" if bad == 0 else f"{bad} so LECH - chua duoc dung vao bai")


if __name__ == "__main__":
    main()
