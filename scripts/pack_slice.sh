#!/usr/bin/env bash
# pack_slice.sh — dong goi phan du lieu cua mot thiet ke thanh 1 file .zip de nop len Drive
# Cach dung:  bash pack_slice.sh <thiet_ke> <nguoi>      vi du: bash pack_slice.sh aes C
# Dau ra   :  ~/cross_pdk/out/slice_<thiet_ke>_<nguoi>.zip  (va mo thu muc do trong Windows neu dung WSL)
set -eu
D="${1:?Thieu ten thiet ke (aes|ibex|jpeg)}"
WHO="${2:?Thieu ten nguoi (C|T|D)}"
PROJ="${PROJ:-$HOME/cross_pdk}"
OUT="$PROJ/out"
STAGE="$OUT/slice_${D}_${WHO}"
rm -rf "$STAGE"; mkdir -p "$STAGE/samples" "$STAGE/qc" "$STAGE/logs"

N=$(ls "$PROJ"/data/samples/*_"${D}"_*.npz 2>/dev/null | wc -l)
[ "$N" -gt 0 ] || { echo "LOI: khong co file .npz nao cua $D trong $PROJ/data/samples"; exit 1; }
cp "$PROJ"/data/samples/*_"${D}"_*.npz "$STAGE/samples/"
cp "$PROJ"/data/qc/*_"${D}"_*.png "$STAGE/qc/" 2>/dev/null || true
cp "$PROJ/env/env_lock.md" "$STAGE/env_lock_${WHO}.md" 2>/dev/null || echo "CANH BAO: chua co env_lock.md"
# chi giu dong cua thiet ke nay trong runs.csv va manifest.csv
head -1 "$PROJ/logs/runs.csv" > "$STAGE/runs_${D}.csv"
grep ",${D}," "$PROJ/logs/runs.csv" >> "$STAGE/runs_${D}.csv" || true
if [ -f "$PROJ/data/manifest.csv" ]; then
  head -1 "$PROJ/data/manifest.csv" > "$STAGE/manifest_${D}.csv"
  grep "_${D}_" "$PROJ/data/manifest.csv" >> "$STAGE/manifest_${D}.csv" || true
fi
cp "$PROJ"/logs/*_"${D}"_*.make.log "$STAGE/logs/" 2>/dev/null || true

( cd "$OUT" && rm -f "slice_${D}_${WHO}.zip" && zip -qr "slice_${D}_${WHO}.zip" "slice_${D}_${WHO}" )
echo "Da dong goi $N mau -> $OUT/slice_${D}_${WHO}.zip"
ls -lh "$OUT/slice_${D}_${WHO}.zip"
if command -v explorer.exe >/dev/null 2>&1; then
  echo "Dang mo thu muc trong Windows (keo file zip len Google Drive)..."
  (cd "$OUT" && explorer.exe . ) || true
fi
