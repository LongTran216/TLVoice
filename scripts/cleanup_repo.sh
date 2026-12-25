#!/usr/bin/env bash
# Safely archive historical VERIFY_RC*.bat / BENCHMARK_RC*.bat scripts into scripts/verify/legacy/.
set -euo pipefail
DRY_RUN="${1:-}"
DEST="scripts/verify/legacy"
mkdir -p "$DEST"
for f in VERIFY_RC*.bat BENCHMARK_RC*.bat; do
  [ -e "$f" ] || continue
  if [ "$DRY_RUN" = "--dry-run" ]; then
    echo "[DRY-RUN] mv $f $DEST/$f"
  else
    mv "$f" "$DEST/$f"
  fi
done
echo "Cleanup complete."
