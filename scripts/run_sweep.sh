#!/usr/bin/env bash
# run_sweep.sh — chạy ORFS đến hết global route cho mọi tổ hợp
#                thiết kế × PDK × mức CORE_UTILIZATION
# Cách dùng:  bash run_sweep.sh            (chạy toàn bộ)
#             DESIGNS="aes" PLATFORMS="sky130hd" bash run_sweep.sh   (chạy một phần)
set -u
: "${ORFS_ROOT:?Chua dat bien ORFS_ROOT (xem muc 5)}"
PROJ="${PROJ:-$HOME/cross_pdk}"
FLOW="$ORFS_ROOT/flow"

# ---- Tham số thí nghiệm (đổi ở đây, không sửa trong vòng lặp) ----
DESIGNS=(${DESIGNS:-aes ibex jpeg})        # thiết kế có cùng top trên hai PDK
PLATFORMS=(${PLATFORMS:-sky130hd asap7})
OFFSETS=(${OFFSETS:--20 -10 0 10})          # cộng vào CORE_UTILIZATION mặc định (D-14: không mức nào vượt 85)
MAX_UTIL=85
SEED=${SEED:-1}                            # GRT_SEED
GPLSEED=${GPLSEED:-}                       # GPL_RANDOM_SEED (de trong = mac dinh cua ORFS)
RLA=${RLA:-0.5}                            # ROUTING_LAYER_ADJUSTMENT dùng chung
FR_TCL="$PROJ/config/fastroute_uniform.tcl"
GRT_ARGS="-congestion_report_iter_step 5 -verbose -allow_congestion"
# ------------------------------------------------------------------

mkdir -p "$PROJ/logs"
RUNS="$PROJ/logs/runs.csv"
[ -f "$RUNS" ] || echo "platform,design,variant,core_utilization,place_density,grt_seed,routing_layer_adjustment,status,seconds,date" > "$RUNS"

source "$ORFS_ROOT/env.sh"

cfg_value () {   # đọc giá trị mặc định "export NAME = value" trong config.mk
  grep -E "^export $2[[:space:]]*=" "$1" | head -1 | cut -d= -f2 | tr -d ' '
}

for P in "${PLATFORMS[@]}"; do
  for D in "${DESIGNS[@]}"; do
    CFG_FILE="$FLOW/designs/$P/$D/config.mk"
    [ -f "$CFG_FILE" ] || { echo "Bo qua $P/$D: khong co config.mk"; continue; }
    BASE=$(cfg_value "$CFG_FILE" CORE_UTILIZATION)
    PD_DEFAULT=$(cfg_value "$CFG_FILE" PLACE_DENSITY)
    for O in "${OFFSETS[@]}"; do
      U=$(( BASE + O ))
      if [ "$U" -gt "$MAX_UTIL" ] || [ "$U" -lt 10 ]; then continue; fi
      V="u${U}_s${SEED}"
      [ -n "$GPLSEED" ] && V="${V}_p${GPLSEED}"

      # Nếu thiết kế cố định PLACE_DENSITY và utilization được tăng lên (O > 0),
      # nâng mật độ mục tiêu để placement không thất bại. Cấu hình gốc (O <= 0) giữ nguyên.
      PD_ARG=""; PD_USED="${PD_DEFAULT:-auto}"
      if [ -n "$PD_DEFAULT" ] && [ "$O" -gt 0 ]; then
        NEED=$(awk -v u="$U" 'BEGIN{d=u/100+0.05; if(d>0.95)d=0.95; printf "%.2f", d}')
        if awk -v a="$NEED" -v b="$PD_DEFAULT" 'BEGIN{exit !(a>b)}'; then
          PD_ARG="PLACE_DENSITY=$NEED"; PD_USED="$NEED"
        fi
      fi

      echo ">>> $P / $D / $V"
      T0=$(date +%s)
      if make -C "$FLOW" \
           DESIGN_CONFIG="./designs/$P/$D/config.mk" \
           FLOW_VARIANT="$V" \
           CORE_UTILIZATION="$U" $PD_ARG \
           GRT_SEED="$SEED" \
           ${GPLSEED:+GPL_RANDOM_SEED=$GPLSEED} \
           ROUTING_LAYER_ADJUSTMENT="$RLA" \
           FASTROUTE_TCL="$FR_TCL" \
           SKIP_INCREMENTAL_REPAIR=1 \
           GLOBAL_ROUTE_ARGS="$GRT_ARGS" \
           grt > "$PROJ/logs/${P}_${D}_${V}.make.log" 2>&1
      then S=ok; else S=fail; fi
      echo "$P,$D,$V,$U,$PD_USED,$SEED,$RLA,$S,$(( $(date +%s) - T0 )),$(date +%F)" >> "$RUNS"
      echo "    -> $S"
    done
  done
done
echo "Xong. Xem $RUNS"
