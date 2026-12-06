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
- 8 mẫu, trạng thái QC `dat`, overflow = 0.0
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

Tham số chạy: `GRT_SEED=1`, `ROUTING_LAYER_ADJUSTMENT=0.5`, `SKIP_INCREMENTAL_REPAIR=1`. `OFFSETS` được cộng vào `CORE_UTILIZATION` mặc định của từng thiết kế.

## Môi trường

- ORFS commit `158a667d11a75fd707a537c5d8df5576f9601871`
- OpenROAD commit `6932b6296c65aebaadae64850f5a23265758ead0` (26Q4-1798)
- Yosys 0.68
- Ubuntu 24.04 trên WSL2

Ghi chú: `logs/runs.csv` có 2 dòng `fail` đầu tiên do lần chạy đầu bị lỗi cấu hình, đã sửa và chạy lại thành công.
