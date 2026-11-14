#!/usr/bin/env bash
# Зеркало сайта на GitHub Pages (запасной вариант, если основной хостинг
# недоступен из некоторых сетей).
#
# Что нужно один раз:
#   1. Аккаунт GitHub -> создать репозиторий "kristinayars" (Public, без README).
#   2. Создать токен: GitHub -> Settings -> Developer settings -> Personal access
#      tokens -> Generate new token (classic) -> галочка "repo" (или "public_repo").
#   3. Положить токен в файл tools/.gh-token (одна строка, файл в .gitignore).
#
# Запуск:
#   bash tools/deploy_github.sh [имя_репозитория]
#
# Что делает:
#   * собирает сайт в site/ (build_all.py);
#   * копирует содержимое site/ в отдельную папку .gh-pages;
#   * кладёт туда файл .nojekyll (чтобы GitHub не обрабатывал "_"-файлы);
#   * коммитит и отправляет в ветку gh-pages;
#   * печатает инструкцию, что включить Pages в репозитории (Source: gh-pages / root).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="${1:-kristinayars}"
TOKEN_FILE="$ROOT/tools/.gh-token"
BUILD="$ROOT/.gh-pages"

if [ ! -f "$TOKEN_FILE" ]; then
  echo "Нет файла $TOKEN_FILE — положите туда токен GitHub (одна строка)." >&2
  exit 1
fi
TOKEN="$(tr -d '\r\n' < "$TOKEN_FILE")"
if [ -z "$TOKEN" ]; then
  echo "Токен пустой." >&2
  exit 1
fi

echo "==> Сборка сайта"
python3 "$ROOT/tools/build_all.py" --out site >/dev/null

echo "==> Подготовка папки $BUILD"
rm -rf "$BUILD"
mkdir -p "$BUILD"
cp -a "$ROOT/site/." "$BUILD/"
touch "$BUILD/.nojekyll"

# 404.html ссылается на ассеты от корня («/css/…», «/js/…») — на зеркале
# проекта путь начинается с имени репозитория, поэтому подставляем его.
python3 - "$BUILD/404.html" "${REPO##*/}" <<'PY'
import re, sys
path, repo = sys.argv[1], sys.argv[2]
p = f"/{repo}/"
s = open(path, encoding="utf-8").read()
s = s.replace('href="/', f'href="{p}').replace('src="/', f'src="{p}').replace('action="/', f'action="{p}')
open(path, "w", encoding="utf-8").write(s)
print(f"404.html адаптирован под {p}")
PY

echo "==> Коммит"
cd "$BUILD"
git init -q
git config user.email "site@kristinayars.ru"
git config user.name "KRISTINAYARS deploy"
git checkout -q -B gh-pages
git add -A
if git diff --cached --quiet; then
  echo "Изменений нет — деплой не требуется."
else
  git commit -q -m "Обновление сайта $(date '+%Y-%m-%d %H:%M')"
fi

echo "==> Отправка в GitHub"
URL="https://x-access-token:${TOKEN}@github.com/${REPO}.git"
if ! git ls-remote "$URL" >/dev/null 2>&1; then
  echo "Репозиторий $REPO не найден или токен не даёт доступ." >&2
  exit 1
fi
git push -q --force "$URL" gh-pages

echo
echo "Готово. Осталось один раз в репозитории $REPO:"
echo "  Settings -> Pages -> Build and deployment -> Source: Deploy from a branch"
echo "  -> ветка gh-pages, папка / (root) -> Save"
echo
echo "Когда GitHub выпустит адрес (обычно https://${REPO}.github.io),"
echo "его можно использовать как зеркало или как основной сайт."
