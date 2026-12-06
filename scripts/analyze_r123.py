#!/usr/bin/env python3
"""analyze_r123.py — tinh cac con so R1, R2, R3 cho abstract tu cac file .npz.

Cach dung:
  python3 analyze_r123.py --data ~/cross_pdk_all            (thu muc chua cac .npz, tim de quy)
  python3 analyze_r123.py --demo /tmp/demo_npz               (tao du lieu GIA de thu script)
  python3 analyze_r123.py --data /tmp/demo_npz --out /tmp/kq (ghi ket qua vao thu muc khac)

Dau vao : moi file <pdk>_<design>_<variant>.npz do build_dataset.py tao ra
          X (3,H,W) = [cell density, pin density, RUDY]; Y (H,W) = usage/capacity; mask (H,W)
Dau ra  : in 8 con so theo thu tu trong abstract, ghi results_r123.csv va results_r123.json

Dinh nghia (giu nguyen khi viet bai):
  QC mau        : coverage(mask) >= 0.99 va std(Y) > 1e-3 (cung tieu chi voi build_dataset.py)
  R1            : khoang cach Kolmogorov-Smirnov D giua phan bo RUDY cua hai PDK (gop moi GCell hop le)
  R2 overflow   : so GCell co Y > 1 chia tong so GCell hop le, tinh rieng cho tung PDK (gop moi mau)
  R2 r          : he so tuong quan Pearson giua RUDY va Y tren cac GCell hop le, rieng tung PDK
  R3            : Y_hat = a*RUDY + b, hoc bang binh phuong toi thieu; leave-one-design-out
                  trong mien   : hoc tren 2 thiet ke con lai cua cung PDK, thu tren thiet ke bi giu lai
                  zero-shot    : hoc tren 2 thiet ke con lai cua PDK nguon, thu tren thiet ke bi giu lai o PDK dich
                  NRMSE        : RMSE / (max(Y_that) - min(Y_that)) tren tap thu
                  khoang cach  : NRMSE(zero-shot) - NRMSE(trong mien), lay trung binh tren cac thiet ke
  R3b           : nhu R3 nhung RUDY duoc chuan hoa z-score theo tung PDK (khong dung nhan Y)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

PDKS = ("sky130hd", "asap7")
SHORT = {"sky130hd": "SKY130", "asap7": "ASAP7"}


# ------------------------------------------------------------------ du lieu
def load_samples(root):
    out, rejected = [], []
    for f in sorted(Path(root).rglob("*.npz")):
        sid = f.stem
        parts = sid.split("_")
        if len(parts) < 3 or parts[0] not in PDKS:
            rejected.append((sid, "ten_file_khong_dung_dinh_dang"))
            continue
        z = np.load(f, allow_pickle=False)
        X, Y, mask = z["X"], z["Y"], z["mask"].astype(bool)
        ok = mask & np.isfinite(Y) & np.isfinite(X).all(axis=0)
        cov = float(mask.mean())
        std = float(Y[mask].std()) if mask.any() else 0.0
        if cov < 0.99 or std <= 1e-3:
            rejected.append((sid, f"QC khong dat (coverage={cov:.3f}, y_std={std:.4f})"))
            continue
        out.append({
            "id": sid, "pdk": parts[0], "design": parts[1], "variant": "_".join(parts[2:]),
            "cell": X[0][ok].astype(np.float64), "pin": X[1][ok].astype(np.float64),
            "rudy": X[2][ok].astype(np.float64), "y": Y[ok].astype(np.float64),
        })
    return out, rejected


def pool(samples, pdk=None, design=None, exclude_design=None, key="rudy"):
    sel = [s[key] for s in samples
           if (pdk is None or s["pdk"] == pdk)
           and (design is None or s["design"] == design)
           and (exclude_design is None or s["design"] != exclude_design)]
    return np.concatenate(sel) if sel else np.array([])


# ------------------------------------------------------------------ thong ke
def ks_stat(a, b):
    a, b = np.sort(a), np.sort(b)
    v = np.concatenate([a, b])
    return float(np.max(np.abs(np.searchsorted(a, v, side="right") / a.size
                               - np.searchsorted(b, v, side="right") / b.size)))


def pearson(a, b):
    a, b = a - a.mean(), b - b.mean()
    den = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / den) if den > 0 else float("nan")


def fit_line(x, y):
    xm, ym = x.mean(), y.mean()
    a = ((x - xm) * (y - ym)).sum() / ((x - xm) ** 2).sum()
    return float(a), float(ym - a * xm)


def nrmse(y_true, y_pred):
    rng = y_true.max() - y_true.min()
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)) / rng)


def r3(samples, zscore=False):
    """Tra ve (gap[src->dst], chi tiet) cho moi huong, leave-one-design-out."""
    designs = sorted(set(s["design"] for s in samples if s["pdk"] == PDKS[0])
                     & set(s["design"] for s in samples if s["pdk"] == PDKS[1]))
    stats = None
    if zscore:
        stats = {p: (pool(samples, pdk=p).mean(), pool(samples, pdk=p).std()) for p in PDKS}
    res = {}
    for src, dst in ((PDKS[0], PDKS[1]), (PDKS[1], PDKS[0])):
        rows = []
        for d in designs:
            if len([s for s in samples if s["pdk"] == src and s["design"] != d]) == 0:
                continue
            xs = pool(samples, pdk=src, exclude_design=d)
            ys = pool(samples, pdk=src, exclude_design=d, key="y")
            xd = pool(samples, pdk=dst, exclude_design=d)
            yd = pool(samples, pdk=dst, exclude_design=d, key="y")
            xt = pool(samples, pdk=dst, design=d)
            yt = pool(samples, pdk=dst, design=d, key="y")
            if min(xs.size, xd.size, xt.size) == 0:
                continue
            # trong mien: hoc va thu o PDK dich
            xd_f, xt_f = xd, xt
            if zscore:
                m, s_ = stats[dst]
                xd_f, xt_f = (xd - m) / s_, (xt - m) / s_
            a, b = fit_line(xd_f, yd)
            e_in = nrmse(yt, a * xt_f + b)
            # zero-shot: hoc o PDK nguon, thu o PDK dich
            xs_f, xt_z = xs, xt
            if zscore:
                ms, ss = stats[src]
                md, sd = stats[dst]
                xs_f, xt_z = (xs - ms) / ss, (xt - md) / sd
            a2, b2 = fit_line(xs_f, ys)
            e_zs = nrmse(yt, a2 * xt_z + b2)
            rows.append({"design": d, "nrmse_in": e_in, "nrmse_zero_shot": e_zs, "gap": e_zs - e_in})
        res[(src, dst)] = rows
    return res


# ------------------------------------------------------------------ chinh
def analyze(samples):
    R = {"n_layouts": len(samples)}
    rud = {p: pool(samples, pdk=p) for p in PDKS}
    cel = {p: pool(samples, pdk=p, key="cell") for p in PDKS}
    pin = {p: pool(samples, pdk=p, key="pin") for p in PDKS}
    yy = {p: pool(samples, pdk=p, key="y") for p in PDKS}
    for p in PDKS:
        if rud[p].size == 0:
            sys.exit(f"Khong co mau nao cua {p}. Can du lieu ca hai PDK.")
    R["r1_ks_rudy"] = ks_stat(rud[PDKS[0]], rud[PDKS[1]])
    R["r1_ks_cell_density"] = ks_stat(cel[PDKS[0]], cel[PDKS[1]])
    R["r1_ks_pin_density"] = ks_stat(pin[PDKS[0]], pin[PDKS[1]])
    for p in PDKS:
        R[f"r2_overflow_{p}"] = float((yy[p] > 1.0).mean())
        R[f"r2_p95_y_{p}"] = float(np.percentile(yy[p], 95))
        R[f"r2_median_y_{p}"] = float(np.median(yy[p]))
        R[f"r2_pearson_rudy_y_{p}"] = pearson(rud[p], yy[p])
        R[f"n_layouts_{p}"] = sum(1 for s in samples if s["pdk"] == p)
        R[f"rudy_median_{p}"] = float(np.median(rud[p]))
    for key, zs in (("r3", False), ("r3b", True)):
        out = r3(samples, zscore=zs)
        for (src, dst), rows in out.items():
            tag = f"{key}_gap_{src}_to_{dst}"
            R[tag] = float(np.mean([r["gap"] for r in rows])) if rows else float("nan")
            R[f"{key}_designs_{src}_to_{dst}"] = rows
    # chi tiet theo thiet ke: KS rieng tung thiet ke
    R["r1_ks_rudy_by_design"] = {
        d: ks_stat(pool(samples, pdk=PDKS[0], design=d), pool(samples, pdk=PDKS[1], design=d))
        for d in sorted(set(s["design"] for s in samples))
        if pool(samples, pdk=PDKS[0], design=d).size and pool(samples, pdk=PDKS[1], design=d).size}
    R["overflow_by_variant"] = {s["id"]: float((s["y"] > 1.0).mean()) for s in samples}
    return R


def print_block(R):
    a, b = PDKS
    print("\n=== 8 CON SO THEO THU TU TRONG ABSTRACT ===")
    print(f"1. So layout dat QC                          : {R['n_layouts']}"
          f"   ({SHORT[a]}: {R['n_layouts_' + a]}, {SHORT[b]}: {R['n_layouts_' + b]})")
    print(f"2. R1  KS(RUDY) {SHORT[a]} vs {SHORT[b]}                : {R['r1_ks_rudy']:.3f}")
    print(f"3. R2  GCell tran (Y>1) {SHORT[a]}                : {100 * R['r2_overflow_' + a]:.1f}%")
    print(f"4. R2  GCell tran (Y>1) {SHORT[b]}                 : {100 * R['r2_overflow_' + b]:.1f}%")
    print(f"5. R2  r(RUDY, Y) {SHORT[a]}                      : {R['r2_pearson_rudy_y_' + a]:.2f}")
    print(f"6. R2  r(RUDY, Y) {SHORT[b]}                       : {R['r2_pearson_rudy_y_' + b]:.2f}")
    print(f"7. R3  tang NRMSE zero-shot {SHORT[a]} -> {SHORT[b]}    : {R[f'r3_gap_{a}_to_{b}']:+.2f}")
    print(f"8. R3  tang NRMSE zero-shot {SHORT[b]} -> {SHORT[a]}    : {R[f'r3_gap_{b}_to_{a}']:+.2f}")
    print("\n--- Thong tin them (khong nam trong abstract) ---")
    print(f"R1 KS cell density: {R['r1_ks_cell_density']:.3f}   KS pin density: {R['r1_ks_pin_density']:.3f}")
    print("R1 KS RUDY theo thiet ke: " + ", ".join(f"{d}={v:.3f}" for d, v in R["r1_ks_rudy_by_design"].items()))
    for p in PDKS:
        print(f"{SHORT[p]}: median RUDY={R['rudy_median_' + p]:.4g}  median Y={R['r2_median_y_' + p]:.3f}"
              f"  P95 Y={R['r2_p95_y_' + p]:.3f}")
    print(f"R3b (RUDY chuan hoa theo PDK): {SHORT[a]}->{SHORT[b]} {R[f'r3b_gap_{a}_to_{b}']:+.2f},"
          f"  {SHORT[b]}->{SHORT[a]} {R[f'r3b_gap_{b}_to_{a}']:+.2f}")
    for src, dst in ((a, b), (b, a)):
        print(f"\nR3 chi tiet {SHORT[src]} -> {SHORT[dst]} (leave-one-design-out):")
        for r in R[f"r3_designs_{src}_to_{dst}"]:
            print(f"   giu lai {r['design']:<6} NRMSE trong mien={r['nrmse_in']:.3f}  zero-shot={r['nrmse_zero_shot']:.3f}"
                  f"  tang={r['gap']:+.3f}")
    print("\nLuu y khi viet: neu r(PDK dich) > r(PDK nguon) thi doi chu 'decreases' thanh 'changes'.")


def write_outputs(R, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "results_r123.json", "w") as f:
        json.dump(R, f, indent=2)
    a, b = PDKS
    rows = [("n_layouts", R["n_layouts"]), ("r1_ks_rudy", R["r1_ks_rudy"]),
            (f"r2_overflow_{a}", R[f"r2_overflow_{a}"]), (f"r2_overflow_{b}", R[f"r2_overflow_{b}"]),
            (f"r2_pearson_{a}", R[f"r2_pearson_rudy_y_{a}"]), (f"r2_pearson_{b}", R[f"r2_pearson_rudy_y_{b}"]),
            (f"r3_gap_{a}_to_{b}", R[f"r3_gap_{a}_to_{b}"]), (f"r3_gap_{b}_to_{a}", R[f"r3_gap_{b}_to_{a}"]),
            (f"r3b_gap_{a}_to_{b}", R[f"r3b_gap_{a}_to_{b}"]), (f"r3b_gap_{b}_to_{a}", R[f"r3b_gap_{b}_to_{a}"])]
    with open(outdir / "results_r123.csv", "w") as f:
        f.write("key,value\n")
        for k, v in rows:
            f.write(f"{k},{v}\n")
    print(f"\nDa ghi {outdir / 'results_r123.csv'} va results_r123.json")


def make_demo(outdir):
    """Tao du lieu GIA (chi de thu script, KHONG phai ket qua that)."""
    rng = np.random.default_rng(0)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    for pdk, scale, noise in (("sky130hd", 1.0, 0.10), ("asap7", 2.5, 0.18)):
        for di, design in enumerate(("aes", "ibex", "jpeg")):
            for u in (-20, -10, 0, 10):
                H, W = 50 + 6 * di, 55 + 5 * di
                base = rng.gamma(2.0, 0.5, (H, W)) * scale * (1 + 0.15 * di)
                rudy = base * (1 + 0.01 * u)
                cell = np.clip(rng.normal(0.5 + 0.004 * u, 0.15, (H, W)), 0, 1)
                pin = np.clip(rng.normal(0.4, 0.2, (H, W)), 0, None)
                y = np.clip(0.35 * rudy / scale + rng.normal(0, noise, (H, W)) + 0.02 * u / 10, 0, None)
                mask = np.ones((H, W), bool)
                np.savez_compressed(out / f"{pdk}_{design}_u{u + 40}_s1.npz",
                                    X=np.stack([cell, pin, rudy]), Y=y, mask=mask)
    print(f"Da tao du lieu GIA o {out}  (24 file). KHONG dung cho abstract.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", help="thu muc chua cac .npz (tim de quy)")
    ap.add_argument("--out", help="thu muc ghi ket qua (mac dinh: thu muc --data)")
    ap.add_argument("--demo", help="tao du lieu gia vao thu muc nay roi thoat")
    args = ap.parse_args()
    if args.demo:
        make_demo(args.demo)
        sys.exit(0)
    if not args.data:
        ap.error("can --data THU_MUC (hoac --demo THU_MUC de thu)")
    samples, rejected = load_samples(args.data)
    print(f"Doc {len(samples)} mau dat QC; loai {len(rejected)} mau.")
    for sid, why in rejected:
        print(f"   LOAI {sid}: {why}")
    if not samples:
        sys.exit("Khong co mau nao dat QC.")
    R = analyze(samples)
    print_block(R)
    write_outputs(R, args.out or args.data)
