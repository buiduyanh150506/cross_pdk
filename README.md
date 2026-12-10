# cross_pdk

**Tác giả:** Bui Duy Anh

**Mục đích:** Chạy thử thiết kế `jpeg` trên hai PDK (`sky130hd` và `asap7`) ở 8 cấu hình CORE_UTILIZATION khác nhau (mỗi PDK 4 mức) để so sánh mức utilization ảnh hưởng thế nào đến tắc nghẽn định tuyến (routing congestion) sau global route. Kết quả của mỗi cấu hình được lưu thành một mẫu dữ liệu gồm đặc trưng X và nhãn Y.

| PDK | Các mức utilization (%) |
|---|---|
| sky130hd | 30, 40, 50, 60 |
| asap7 | 50, 60, 70, 80 |

Chạy bằng OpenROAD-flow-scripts (ORFS), các tham số khác giữ cố định để chỉ có utilization thay đổi.

## Nội dung

- Thiết kế: `jpeg`
- PDK: `sky130hd` (utilization 30, 40, 50, 60) và `asap7` (utilization 50, 60, 70, 80)
- Mỗi mẫu gồm đặc trưng X (pin, placement, RUDY) và nhãn Y (congestion) sau global route
- 40 mẫu (8 cấu hình × 5 lần chạy: `GRT_SEED` 1, 2, 3 và `GPL_RANDOM_SEED` 2, 3), trạng thái QC `dat`, overflow = 0.0
- Tương quan RUDY và Y: 0.58 đến 0.69 (sky130hd), 0.80 đến 0.88 (asap7)

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `scripts/` | Chạy flow, trích xuất X/Y, ghép dữ liệu, đóng gói |
| `config/` | `fastroute_uniform.tcl`: cấu hình global route dùng chung cho hai PDK |
| `data/samples/` | Các mẫu `.npz` đã ghép |
| `data/qc/` | Ảnh kiểm tra chất lượng |
| `data/manifest.csv` | Thống kê và trạng thái QC của từng mẫu |
| `logs/runs.csv` | Lịch sử các lần chạy flow |
| `env/env_lock.md` | Phiên bản công cụ và cấu hình máy |

## Tái tạo

Cần ORFS đã cài và biến `ORFS_ROOT` trỏ tới thư mục ORFS.

    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    source $ORFS_ROOT/env.sh
    DESIGNS="jpeg" OFFSETS="-20 -10 0 10" bash scripts/run_sweep.sh
    bash scripts/run_extract.sh
    .venv/bin/python scripts/build_dataset.py ~/cross_pdk
    bash scripts/status.sh jpeg
    # seed bổ sung: SEED=2 hoặc SEED=3 (seed global route), GPLSEED=2 hoặc GPLSEED=3 (seed placement),
    # ví dụ: GPLSEED=2 DESIGNS=jpeg bash scripts/run_sweep.sh; rồi chạy lại extract + build
    .venv/bin/python scripts/plot_results.py ~/cross_pdk   # vẽ figures/

Tham số chạy: `GRT_SEED=1`, `ROUTING_LAYER_ADJUSTMENT=0.5`, `SKIP_INCREMENTAL_REPAIR=1`. `OFFSETS` được cộng vào `CORE_UTILIZATION` mặc định của từng thiết kế.

## Môi trường

- ORFS commit `158a667d11a75fd707a537c5d8df5576f9601871`
- OpenROAD commit `6932b6296c65aebaadae64850f5a23265758ead0` (26Q4-1798)
- Yosys 0.68
- Ubuntu 24.04 trên WSL2

Ghi chú: `logs/runs.csv` có 2 dòng `fail` đầu tiên do lần chạy đầu bị lỗi cấu hình, đã sửa và chạy lại thành công.

## Kết quả sơ bộ

| PDK | Util (%) | y_median | y_p95 | y_std | corr(RUDY, Y) |
|---|---|---|---|---|---|
| asap7 | 50 | 0.667 | 0.829 | 0.098 | 0.884 |
| asap7 | 60 | 0.694 | 0.833 | 0.097 | 0.851 |
| asap7 | 70 | 0.714 | 0.857 | 0.093 | 0.812 |
| asap7 | 80 | 0.750 | 0.861 | 0.095 | 0.804 |
| sky130hd | 30 | 0.783 | 0.955 | 0.091 | 0.689 |
| sky130hd | 40 | 0.826 | 0.957 | 0.080 | 0.601 |
| sky130hd | 50 | 0.864 | 0.969 | 0.079 | 0.591 |
| sky130hd | 60 | 0.909 | 1.000 | 0.075 | 0.577 |

- Utilization tăng thì tắc nghẽn (y_median, y_p95) tăng ở cả hai PDK.
- Không cấu hình nào có overflow (frac_overflow = 0.0).
- Tương quan RUDY và Y giảm dần khi utilization tăng.
- Bảng trên chỉ là seed = 1. Kết quả nhiều seed ở mục dưới.

## Kết quả với nhiều seed

![Congestion theo utilization](figures/utilization_vs_congestion.png)

- Hàng trên: biến thiên theo seed global route (`GRT_SEED` = 1, 2, 3).
- Hàng dưới: biến thiên theo seed placement (bản mặc định, `GPL_RANDOM_SEED` = 2, 3; `GRT_SEED` = 1).
- Mỗi điểm là trung bình ± độ lệch chuẩn của 3 mẫu. Số liệu nằm ở `figures/summary_by_utilization.csv`.

Nhận xét:

- Seed global route gần như không làm đổi kết quả: độ lệch chuẩn của `y_median` và `y_p95` bằng 0 ở hầu hết cấu hình (lớn nhất 0.0017); của `corr(RUDY, Y)` tối đa 0.006.
- Seed placement tạo biến thiên thật: `y_p95` lệch chuẩn tối đa 0.018 (sky130hd u50), `corr(RUDY, Y)` tối đa 0.015 (sky130hd u60). Bản đồ Y cục bộ đổi nhiều (lệch tối đa mỗi ô 0.29 đến 0.38), dù thống kê tổng hợp đổi ít. `y_median` ít nhạy vì giá trị bị lượng tử hóa.
- Xu hướng chính không phụ thuộc seed: congestion tăng theo utilization; sky130hd cao hơn asap7 ở mọi mức; `corr(RUDY, Y)` của asap7 (0.80 đến 0.88) cao hơn sky130hd (0.57 đến 0.69).
- Cần thận trọng với chênh lệch nhỏ: `corr` của sky130hd ở u40, u50, u60 (0.601, 0.590, 0.589 ở seed 1) không phân biệt được với nhau; `y_p95` của asap7 giữa u60 và u70 chênh 0.006, nhỏ hơn độ lệch chuẩn 0.014. Chỉ xu hướng giảm của asap7 (0.883 xuống 0.801) và bước u30 sang u40 của sky130hd là rõ.

Giới hạn:

- Mỗi cấu hình chỉ có 3 mẫu mỗi loại seed, nên độ lệch chuẩn là ước lượng thô.
- Bản "mặc định" là lần chạy không truyền `GPL_RANDOM_SEED`, chưa chắc trùng với seed 1 tường minh; coi nó là một lần chạy độc lập.
- Mới thử một thiết kế (`jpeg`).

## Định dạng dữ liệu

Mỗi mẫu là `data/samples/<platform>_<design>_u<util>_s<seed>[_p<seed>].npz` (hậu tố `_p<seed>` nếu đổi seed placement). Đọc bằng:

    import numpy as np
    d = np.load("data/samples/asap7_jpeg_u50_s1.npz")
    X, Y = d["X"], d["Y"]

| Khóa | Kích thước | Ý nghĩa |
|---|---|---|
| `X` | (3, H, W) | Đặc trưng theo thứ tự kênh trong `channels`: `placement`, `pin`, `rudy` |
| `Y` | (H, W) | Nhãn congestion = usage / capacity của GCell sau global route. Là tỉ lệ, không cắt trần; giá trị > 1 là overflow; NaN nếu capacity = 0 |
| `Y_h`, `Y_v` | (H, W) | Thành phần hướng ngang và hướng dọc của Y |
| `mask` | (H, W) | `True` ở ô có nhãn hợp lệ (không NaN) |
| `x_edges`, `y_edges` | (W,), (H,) | Tọa độ GCell theo trục x và y |
| `channels` | (3,) | Tên các kênh của `X` |

Kích thước GCell: 6.9 µm (sky130hd), 0.57 µm (asap7). Lưới có kích thước khác nhau giữa các cấu hình, vì vậy H và W đọc từ từng file. Thống kê và trạng thái QC của từng mẫu nằm trong `data/manifest.csv`.
