#!/usr/bin/env python3
"""build_dataset.py — ghép X, Y thành mẫu dữ liệu, kiểm chất lượng, ghi manifest.

Cách dùng:  python3 build_dataset.py            (mặc định PROJ = ~/cross_pdk)
            python3 build_dataset.py /duong/dan/cross_pdk

Đầu vào : data/raw/<pdk>_<design>_<variant>/  (CSV do extract_x.tcl, extract_y.tcl ghi)
Đầu ra  : data/samples/<id>.npz   X (C,H,W), Y (H,W), Y_h, Y_v, mask (H,W)
          data/qc/<id>.png        hình kiểm tra: mật độ cell, RUDY, nhãn Y
          data/manifest.csv       một dòng cho mỗi mẫu, kèm kết quả kiểm tra
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJ = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "cross_pdk"
RAW, SAMPLES, QC = PROJ / "data/raw", PROJ / "data/samples", PROJ / "data/qc"
SAMPLES.mkdir(parents=True, exist_ok=True)
QC.mkdir(parents=True, exist_ok=True)

X_CHANNELS = ["placement", "pin", "rudy"]   # thứ tự kênh của X


def read_heatmap(path):
    """Đọc CSV của gui::dump_heatmap: x0,y0,x1,y1,value (đơn vị)."""
    df = pd.read_csv(path)
    unit = df.columns[4]
    df.columns = ["x0", "y0", "x1", "y1", "value"]
    return df, unit


def grid_edges(df):
    """Mép trái (x) và mép dưới (y) của các ô, lấy từ lưới GCell của nhãn Y."""
    return np.unique(df.x0.round(4).values), np.unique(df.y0.round(4).values)


def to_grid(df, xs, ys):
    """Đưa giá trị heatmap về lưới (H, W) của Y; ô không có dữ liệu = NaN."""
    H, W = len(ys), len(xs)
    cx = ((df.x0 + df.x1) / 2).values
    cy = ((df.y0 + df.y1) / 2).values
    ix = np.searchsorted(xs, cx, side="right") - 1
    iy = np.searchsorted(ys, cy, side="right") - 1
    ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
    s, n = np.zeros((H, W)), np.zeros((H, W))
    np.add.at(s, (iy[ok], ix[ok]), df.value.values[ok])
    np.add.at(n, (iy[ok], ix[ok]), 1)
    out = np.full((H, W), np.nan)
    out[n > 0] = s[n > 0] / n[n > 0]
    return out


def read_meta(path):
    meta = {}
    if path.exists():
        for line in path.read_text().splitlines():
            k, *v = line.split()
            meta[k] = " ".join(v)
    return meta


rows = []
for run in sorted(p for p in RAW.iterdir() if p.is_dir()):
    need = ["Y_congestion_all.csv", "Y_congestion_horizontal.csv",
            "Y_congestion_vertical.csv"] + [f"X_{c}.csv" for c in X_CHANNELS]
    missing = [f for f in need if not (run / f).exists()]
    sid = run.name
    meta = {**read_meta(run / "meta_run.txt"), **read_meta(run / "meta_y.txt"),
            **read_meta(run / "meta_x.txt")}
    if missing:
        rows.append({"sample_id": sid, "status": "thieu_file", "note": ";".join(missing), **meta})
        continue

    y_all, unit_y = read_heatmap(run / "Y_congestion_all.csv")
    xs, ys = grid_edges(y_all)
    Y = to_grid(y_all, xs, ys) / 100.0                       # % -> ty le utilization
    Yh = to_grid(read_heatmap(run / "Y_congestion_horizontal.csv")[0], xs, ys) / 100.0
    Yv = to_grid(read_heatmap(run / "Y_congestion_vertical.csv")[0], xs, ys) / 100.0

    X, units = [], {}
    for c in X_CHANNELS:
        df, u = read_heatmap(run / f"X_{c}.csv")
        X.append(to_grid(df, xs, ys))
        units[c] = u
    X = np.stack(X)                                          # (C, H, W)
    mask = ~np.isnan(Y)

    # ---- Kiem tra chat luong (tieu chi 4, 5 va mot phan tieu chi 6) ----
    yv = Y[mask]
    qc = {
        "H": Y.shape[0], "W": Y.shape[1],
        "coverage_Y": round(mask.mean(), 4),                 # tieu chi 4: du luoi
        "y_min": round(float(yv.min()), 4) if yv.size else None,
        "y_median": round(float(np.median(yv)), 4) if yv.size else None,
        "y_p95": round(float(np.percentile(yv, 95)), 4) if yv.size else None,
        "y_max": round(float(yv.max()), 4) if yv.size else None,
        "frac_overflow": round(float((yv > 1.0).mean()), 4) if yv.size else None,
        "y_std": round(float(yv.std()), 4) if yv.size else None,   # tieu chi 5
        "nan_X": int(np.isnan(X).sum()),
        "corr_rudy_y": round(float(pd.Series(X[2][mask]).corr(pd.Series(yv))), 3) if yv.size > 2 else None,
    }
    passed = (qc["coverage_Y"] >= 0.99) and (qc["y_std"] or 0) > 1e-3
    status = "dat" if passed else "can_xem_lai"

    np.savez_compressed(SAMPLES / f"{sid}.npz", X=X, Y=Y, Y_h=Yh, Y_v=Yv, mask=mask,
                        x_edges=xs, y_edges=ys, channels=np.array(X_CHANNELS))

    # Hinh kiem tra: cell density, RUDY, nhan Y dat canh nhau (tieu chi 6)
    fig, ax = plt.subplots(1, 3, figsize=(12, 4))
    for a, img, title in zip(ax, [X[0], X[2], Y],
                             [f"Cell density {units['placement']}", f"RUDY {units['rudy']}",
                              "Y = utilization (max H,V)"]):
        im = a.imshow(img, origin="lower", cmap="viridis")
        a.set_title(title, fontsize=9)
        fig.colorbar(im, ax=a, fraction=0.046)
    fig.suptitle(sid)
    fig.tight_layout()
    fig.savefig(QC / f"{sid}.png", dpi=110)
    plt.close(fig)

    rows.append({"sample_id": sid, "status": status, "note": "",
                 **meta, **qc, "unit_y": unit_y,
                 **{f"unit_{k}": v for k, v in units.items()}})
    print(f"{sid}: {status}  H×W={qc['H']}×{qc['W']}  coverage={qc['coverage_Y']}  "
          f"y_p95={qc['y_p95']}  overflow={qc['frac_overflow']}")

pd.DataFrame(rows).to_csv(PROJ / "data/manifest.csv", index=False)
print(f"Da ghi {len(rows)} dong vao {PROJ / 'data/manifest.csv'}")

