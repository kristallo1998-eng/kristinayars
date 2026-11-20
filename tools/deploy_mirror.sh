#!/usr/bin/env bash
# Обновление обоих зеркал на GitHub Pages:
#   1) kristallo1998-eng.github.io            — короткий адрес (основное зеркало);
#   2) kristallo1998-eng.github.io/kristinayars/ — запасной вариант.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash "$ROOT/tools/deploy_github_user.sh"
echo
bash "$ROOT/tools/deploy_github.sh" kristallo1998-eng/kristinayars

echo
python3 "$ROOT/tools/indexnow_changed.py" || true
