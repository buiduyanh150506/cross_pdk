#!/usr/bin/env bash
# run_all.sh — chạy trọn quy trình sinh dữ liệu bằng một lệnh
#   1) ghi môi trường  2) chạy flow  3) xuất X, Y  4) ghép dữ liệu + kiểm tra
# Cách dùng: bash run_all.sh
set -u
PROJ="${PROJ:-$HOME/cross_pdk}"
bash "$PROJ/scripts/capture_env.sh"
bash "$PROJ/scripts/run_sweep.sh"
bash "$PROJ/scripts/run_extract.sh"
source "$PROJ/.venv/bin/activate"
python3 "$PROJ/scripts/build_dataset.py" "$PROJ"
