#!/usr/bin/env bash
# Публикация сайта на Cloudflare Pages (бесплатный хостинг).
#
#   export CLOUDFLARE_API_TOKEN=...   # токен из панели Cloudflare
#   bash tools/deploy_cf.sh
#
# Что делает:
#   1. находит аккаунт Cloudflare по токену;
#   2. создаёт Pages-проект (если ещё нет);
#   3. загружает собранный сайт из site/;
#   4. привязывает домены kristinayars.ru и www.kristinayars.ru;
#   5. отправляет sitemap через IndexNow.
#
# Токен можно положить в tools/.cf-token (в git не попадает).

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CF_DIR="${CF_DIR:-$HOME/.cache/cf-deploy}"
PROJECT="${CF_PROJECT:-kristinayars}"
TOKEN_FILE="$ROOT/tools/.cf-token"

if [[ -z "${CLOUDFLARE_API_TOKEN:-}" && -f "$TOKEN_FILE" ]]; then
    CLOUDFLARE_API_TOKEN="$(cat "$TOKEN_FILE")"
    export CLOUDFLARE_API_TOKEN
fi

if [[ -z "${CLOUDFLARE_API_TOKEN:-}" ]]; then
    echo "Нет токена. Создайте его: https://dash.cloudflare.com/profile/api-tokens"
    echo "и выполните: export CLOUDFLARE_API_TOKEN=... (или положите в tools/.cf-token)"
    exit 1
fi

WRANGLER="$CF_DIR/node_modules/.bin/wrangler"
[[ -x "$WRANGLER" ]] || { echo "Нет wrangler: cd $CF_DIR && npm install wrangler@3"; exit 1; }

# Глобальный API-ключ (cfk_...) авторизуется через X-Auth-Key + X-Auth-Email
# и для wrangler передаётся как CLOUDFLARE_API_KEY / CLOUDFLARE_EMAIL.
if [[ "$CLOUDFLARE_API_TOKEN" == cfk_* ]]; then
    CLOUDFLARE_EMAIL="${CLOUDFLARE_EMAIL:-Kristallo1998@gmail.com}"
    export CLOUDFLARE_API_KEY="$CLOUDFLARE_API_TOKEN" CLOUDFLARE_EMAIL
    unset CLOUDFLARE_API_TOKEN
    CF_AUTH_ARGS=(-H "X-Auth-Key: $CLOUDFLARE_API_KEY" -H "X-Auth-Email: $CLOUDFLARE_EMAIL")
else
    CF_AUTH_ARGS=("${CF_AUTH_ARGS[@]}")
fi

echo "→ Сборка сайта"
python3 "$ROOT/tools/build_all.py" --out site >/dev/null

echo "→ Аккаунт Cloudflare"
ACCOUNT_ID="${CLOUDFLARE_ACCOUNT_ID:-}"
if [[ -z "$ACCOUNT_ID" ]]; then
    ACCOUNT_ID=$(curl -s --max-time 30 \
        "${CF_AUTH_ARGS[@]}" \
        "https://api.cloudflare.com/client/v4/accounts" \
      | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['result'][0]['id'] if d.get('success') and d.get('result') else '')")
fi
if [[ -z "$ACCOUNT_ID" ]]; then
    echo "Не удалось получить аккаунт — проверьте токен и права (Account Settings: Read)."
    exit 1
fi
export CLOUDFLARE_ACCOUNT_ID="$ACCOUNT_ID"
echo "  аккаунт: $ACCOUNT_ID"

echo "→ Pages-проект"
if curl -s --max-time 30 -o /dev/null -w "%{http_code}" \
    "${CF_AUTH_ARGS[@]}" \
    "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/pages/projects/$PROJECT" | grep -q 200; then
    echo "  уже существует: $PROJECT"
else
    curl -s --max-time 60 -X POST \
        "${CF_AUTH_ARGS[@]}" \
        -H "Content-Type: application/json" \
        --data '{"name":"'"$PROJECT"'","production_branch":"main"}' \
        "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/pages/projects" \
      | python3 -c "import json,sys; d=json.load(sys.stdin); print('  создан:', d['result']['name'] if d.get('success') else d.get('errors'))"
fi

echo "→ Загрузка сайта"
# Wrangler 3 при наличии HTTP(S)_PROXY «зависает» на /pages/assets/check-missing
# (5 таймаутов по 5 минут). Для прямого запроса к Cloudflare прокси отключаем.
# Деплой из каталога site/ с путём ".", иначе wrangler не подхватит functions/.
(
    cd "$ROOT/site"
    env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
        -u http_proxy -u https_proxy -u all_proxy \
        "$WRANGLER" pages deploy . --project-name "$PROJECT" --branch main --commit-dirty=true --skip-caching
)

echo "→ Привязка доменов"
for DOMAIN in kristinayars.ru www.kristinayars.ru; do
    CODE=$(curl -s --max-time 30 -o /tmp/cf_domain.json -w "%{http_code}" -X POST \
        "${CF_AUTH_ARGS[@]}" \
        -H "Content-Type: application/json" \
        --data '{"name":"'"$DOMAIN"'"}' \
        "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/pages/projects/$PROJECT/domains")
    STATUS=$(python3 -c "
import json
try:
    d = json.load(open('/tmp/cf_domain.json'))
    print((d.get('result') or {}).get('status', ''))
except Exception:
    print('')
")
    if [[ "$CODE" == "200" ]]; then
        echo "  $DOMAIN — добавлен (статус: ${STATUS:-?})"
        if [[ "$STATUS" == "initializing" || "$STATUS" == "pending" ]]; then
            echo "    ⚠ Cloudflare ждёт, пока NS домена будут переключены на него"
        fi
    else
        echo "  $DOMAIN — не привязан (код $CODE), добавьте вручную в панели Pages"
    fi
done

echo "→ Очистка кеша Cloudflare"
python3 "$ROOT/tools/cf_purge.py" || true

echo "→ IndexNow"
python3 "$ROOT/tools/indexnow.py" || true

echo
echo "Готово. Адрес проекта: https://$PROJECT.pages.dev"
echo "Проверка: python3 tools/check_site.py https://kristinayars.ru"
