#!/usr/bin/env bash
# Выкладка сайта на сервер и отправка sitemap в IndexNow.
#
#   ./tools/deploy.sh user@host            # rsync на сервер
#   ./tools/deploy.sh user@host --check    # выложить и сразу проверить
#
# На сервере нужен каталог /var/www/kristinayars и nginx-конфиг
# из tools/nginx-kristinayars.conf.

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${1:-}"
REMOTE_PATH="/var/www/kristinayars"
SKIP="--exclude tools --exclude data --exclude .git --exclude .gitignore --exclude README.md --exclude SEO.md --exclude _*"

if [[ -z "$TARGET" ]]; then
    echo "Использование: $0 user@host [--check]"
    exit 1
fi

echo "→ Сборка"
python3 "$ROOT/tools/build_all.py" >/dev/null

echo "→ Выкладка на $TARGET:$REMOTE_PATH"
rsync -az --delete $SKIP "$ROOT/" "$TARGET:$REMOTE_PATH/"

echo "→ Проверка на сервере"
if command -v curl >/dev/null; then
    curl -sI "https://kristinayars.ru/" | head -1 || true
    curl -s "https://kristinayars.ru/robots.txt" | head -3 || true
fi

echo "→ IndexNow"
python3 "$ROOT/tools/indexnow.py" || echo "  (IndexNow пропущен — это не критично)"

if [[ "${2:-}" == "--check" ]]; then
    echo "→ Полная проверка сайта"
    python3 "$ROOT/tools/check_site.py" https://kristinayars.ru
fi

echo "Готово."
