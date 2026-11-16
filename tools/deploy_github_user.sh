#!/usr/bin/env bash
# Зеркало сайта на пользовательском GitHub Pages — без префикса в адресе:
#   https://kristallo1998-eng.github.io/  (а не .../kristinayars/)
#
# Нужен отдельный репозиторий kristallo1998-eng.github.io (создан один раз).
# Токен — тот же, что в tools/.gh-token.
#
# Запуск: bash tools/deploy_github_user.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="kristallo1998-eng.github.io"
TOKEN_FILE="$ROOT/tools/.gh-token"
BUILD="$ROOT/.gh-pages-user"

if [ ! -f "$TOKEN_FILE" ]; then
  echo "Нет файла $TOKEN_FILE" >&2
  exit 1
fi
TOKEN="$(tr -d '\r\n' < "$TOKEN_FILE")"

echo "==> Сборка сайта"
python3 "$ROOT/tools/build_all.py" --out site >/dev/null

echo "==> Подготовка $BUILD"
rm -rf "$BUILD"
mkdir -p "$BUILD"
cp -a "$ROOT/site/." "$BUILD/"
touch "$BUILD/.nojekyll"

echo "==> Коммит"
cd "$BUILD"
git init -q
git config user.email "site@kristinayars.ru"
git config user.name "KRISTINAYARS deploy"
git checkout -q -B main
git add -A
if git diff --cached --quiet; then
  echo "Изменений нет."
else
  git commit -q -m "Обновление сайта $(date '+%Y-%m-%d %H:%M')"
fi

echo "==> Отправка в GitHub"
URL="https://x-access-token:${TOKEN}@github.com/kristallo1998-eng/${REPO}.git"
git push -q --force "$URL" main

echo "==> Включение GitHub Pages"
code=$(curl -sS --max-time 30 -o /tmp/gh-pages.json -w "%{http_code}" -X POST \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"source":{"branch":"main","path":"/"}}' \
  "https://api.github.com/repos/kristallo1998-eng/${REPO}/pages")
if [ "$code" = "201" ] || [ "$code" = "422" ]; then
  echo "Pages включены (код $code). Первый выпуск занимает 1–2 минуты."
else
  echo "Ответ Pages: $code"
  head -c 300 /tmp/gh-pages.json
  echo
fi

echo
echo "Зеркало: https://${REPO}/"
