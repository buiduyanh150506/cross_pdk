#!/usr/bin/env bash
# status.sh — xem tien do cua phan viec cua minh: bao nhieu lan chay xong, bao nhieu mau dat QC
# Cach dung:  bash status.sh <thiet_ke>      vi du: bash status.sh aes     (mong doi 8 lan chay)
set -u
D="${1:?Thieu ten thiet ke}"
PROJ="${PROJ:-$HOME/cross_pdk}"
RUNS="$PROJ/logs/runs.csv"
echo "== Lan chay flow ($D) trong $RUNS =="
if [ -f "$RUNS" ]; then
  awk -F, -v d="$D" 'NR==1{next} $2==d{n++; if($8=="ok")ok++; else bad++; printf "  %-9s u=%-3s %-5s %6ss\n",$1,$4,$8,$9}
       END{printf "  -> %d dong, ok=%d, fail=%d (can 8 dong ok)\n", n, ok, bad}' "$RUNS"
else echo "  chua co runs.csv"; fi
echo "== Du lieu tho (data/raw) =="
ls -d "$PROJ"/data/raw/*_"${D}"_* 2>/dev/null | wc -l | xargs echo "  so thu muc:"
echo "== Mau da ghep (data/samples) =="
ls "$PROJ"/data/samples/*_"${D}"_*.npz 2>/dev/null | wc -l | xargs echo "  so file .npz:"
if [ -f "$PROJ/data/manifest.csv" ]; then
  echo "== Trang thai QC trong manifest.csv =="
  python3 - "$PROJ/data/manifest.csv" "$D" <<'PY'
import sys, csv
rows = [r for r in csv.DictReader(open(sys.argv[1])) if f"_{sys.argv[2]}_" in r["sample_id"]]
for r in rows:
    print(f"  {r['sample_id']:<28} {r['status']:<12} overflow={r.get('frac_overflow','')}  r(RUDY,Y)={r.get('corr_rudy_y','')}")
print(f"  -> {sum(r['status']=='dat' for r in rows)}/{len(rows)} dat QC")
PY
fi
