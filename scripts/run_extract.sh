#!/usr/bin/env bash
# run_extract.sh — với mỗi lần chạy thành công trong logs/runs.csv:
#   1) xuất nhãn Y từ 5_1_grt.odb
#   2) đọc kích thước GCell từ Y
#   3) xuất đặc trưng X từ 3_place.odb trên cùng kích thước lưới
# Cách dùng: bash run_extract.sh
set -u
: "${ORFS_ROOT:?Chua dat bien ORFS_ROOT (xem muc 5)}"
PROJ="${PROJ:-$HOME/cross_pdk}"
FLOW="$ORFS_ROOT/flow"
RUNS="$PROJ/logs/runs.csv"
export UNIFORM_FR="$PROJ/config/fastroute_uniform.tcl"
source "$ORFS_ROOT/env.sh"
[ -x "$PROJ/.venv/bin/python3" ] || { echo "LOI: chua co $PROJ/.venv (xem buoc B3.1)"; exit 1; }

tail -n +2 "$RUNS" | while IFS=, read -r P D V U PD SEED RLA STATUS SEC DATE; do
  [ "$STATUS" = "ok" ] || continue
  OUT="$PROJ/data/raw/${P}_${D}_${V}"
  [ -f "$OUT/X_rudy.csv" ] && { echo "Da co: $OUT"; continue; }
  mkdir -p "$OUT"
  COMMON=(-C "$FLOW" DESIGN_CONFIG="./designs/$P/$D/config.mk" FLOW_VARIANT="$V"
          ROUTING_LAYER_ADJUSTMENT="$RLA" FASTROUTE_TCL="$UNIFORM_FR")

  echo ">>> Y: $P/$D/$V"
  DATA_OUT="$OUT" make "${COMMON[@]}" RUN_SCRIPT="$PROJ/scripts/extract_y.tcl" \
      RUN_LOG_NAME_STEM=extract_y run > "$OUT/extract_y.log" 2>&1 \
      || { echo "    loi extract_y (xem $OUT/extract_y.log)"; continue; }

  read GX GY < <("$PROJ/.venv/bin/python3" - "$OUT/Y_congestion_all.csv" <<'PY'
import sys, pandas as pd
d = pd.read_csv(sys.argv[1]); d.columns = ["x0","y0","x1","y1","v"]
print(round((d.x1-d.x0).median(), 4), round((d.y1-d.y0).median(), 4))
PY
)
  echo "    GCell = ${GX} x ${GY} um"

  echo ">>> X: $P/$D/$V"
  DATA_OUT="$OUT" GCELL_X_UM="$GX" GCELL_Y_UM="$GY" make "${COMMON[@]}" \
      RUN_SCRIPT="$PROJ/scripts/extract_x.tcl" RUN_LOG_NAME_STEM=extract_x run \
      > "$OUT/extract_x.log" 2>&1 \
      || { echo "    loi extract_x (xem $OUT/extract_x.log)"; continue; }

  printf "platform %s\ndesign %s\nvariant %s\ncore_utilization %s\nplace_density %s\ngrt_seed %s\nrouting_layer_adjustment %s\ngcell_um %s %s\n" \
    "$P" "$D" "$V" "$U" "$PD" "$SEED" "$RLA" "$GX" "$GY" > "$OUT/meta_run.txt"
done
echo "Xong. Du lieu tho trong $PROJ/data/raw"
