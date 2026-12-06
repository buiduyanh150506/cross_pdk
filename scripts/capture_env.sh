set -u
: "${ORFS_ROOT:?Chua dat bien ORFS_ROOT (xem muc 5)}"
PROJ="${PROJ:-$HOME/cross_pdk}"
OUT="$PROJ/env/env_lock.md"
mkdir -p "$PROJ/env"
source "$ORFS_ROOT/env.sh" >/dev/null 2>&1
{
  echo "# env_lock — $(date '+%Y-%m-%d %H:%M')"
  echo "- May: $(hostname)"
  echo "- He dieu hanh: $(. /etc/os-release && echo "$PRETTY_NAME")"
  echo "- CPU: $(nproc) luong; $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)"
  echo "- RAM: $(free -h | awk '/Mem:/{print $2}')"
  echo "- O dia trong (home): $(df -h "$HOME" | awk 'NR==2{print $4}')"
  echo "- ORFS commit: $(git -C "$ORFS_ROOT" rev-parse HEAD)"
  echo "- OpenROAD commit: $(git -C "$ORFS_ROOT/tools/OpenROAD" rev-parse HEAD 2>/dev/null || echo 'khong co (ban cai san)')"
  echo "- openroad -version: $(openroad -version 2>/dev/null | head -1)"
  echo "- yosys -V: $(yosys -V 2>/dev/null | head -1)"
} > "$OUT"
cat "$OUT"
