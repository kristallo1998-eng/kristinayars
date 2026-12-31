#!/usr/bin/env bash
# Деплой сайта на Cloudflare Pages + обновление зеркал на GitHub Pages.
#
# ВАЖНО: деплой выполняется из каталога site/ с путём ".",
# иначе wrangler не подхватит functions/ (приёмник заказов
# Telegram /api/tg-webhook перестанет работать).
#
# Перед деплоем: python3 tools/build_all.py --out site && python3 tools/check_site.py site

set -e
cd "$(dirname "$0")/.."
python3 tools/build_all.py --out site | tail -1
python3 tools/check_site.py site | head -1
cd site
# Node/wrangler не работает через локальный прокси 127.0.0.1:1080,
# а API Cloudflare доступен напрямую — для деплоя отключаем proxy-переменные.
# Глобальный API-ключ (cfk_...) передаётся как CLOUDFLARE_API_KEY + CLOUDFLARE_EMAIL,
# scopes-токен — как CLOUDFLARE_API_TOKEN.
CF_KEY="$(tr -d '\r\n' < ../tools/.cf-token)"
if [[ "$CF_KEY" == cfk_* ]]; then
  CF_AUTH_ENV=(CLOUDFLARE_API_KEY="$CF_KEY" CLOUDFLARE_EMAIL="${CLOUDFLARE_EMAIL:-Kristallo1998@gmail.com}")
else
  CF_AUTH_ENV=(CLOUDFLARE_API_TOKEN="$CF_KEY")
fi
env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy \
  -u ALL_PROXY -u all_proxy NO_PROXY='*' no_proxy='*' \
  "${CF_AUTH_ENV[@]}" \
  CLOUDFLARE_ACCOUNT_ID=9be165416be24b63bfa90014de17efa2 \
  ~/.cache/cf-deploy/node_modules/.bin/wrangler pages deploy . \
  --project-name kristinayars --branch main --commit-dirty=true --skip-caching
cd ..
python3 tools/indexnow_changed.py || true
.venv/bin/python tools/gsc.py submit || true

# Зеркала на GitHub Pages (kristallo1998-eng.github.io + /kristinayars/).
# Чтобы не забывать выкладывать зеркало отдельно после деплоя на Cloudflare.
if [ -f tools/.gh-token ]; then
  bash tools/deploy_mirror.sh
else
  echo "⚠ GitHub-зеркала пропущены: нет tools/.gh-token" >&2
fi
