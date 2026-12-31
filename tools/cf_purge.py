#!/usr/bin/env python3
"""Очистка кеша Cloudflare после деплоя.

HTML на краю кешируется на 10 минут (правило «HTML edge cache 10 min»).
После публикации вызываем purge_everything, чтобы посетители сразу видели
новую версию, а не ждали истечения TTL.

    python3 tools/cf_purge.py
"""

import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.cloudflare.com/client/v4"
ZONE_NAME = os.environ.get("CF_ZONE_NAME", "kristinayars.ru")


def token() -> str:
    value = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if value:
        return value
    path = ROOT / "tools" / ".cf-token"
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def auth_headers() -> dict:
    value = token()
    # Глобальный API-ключ (cfk_...) работает через X-Auth-Key + X-Auth-Email,
    # а scopes-токен (cfut...) — через Authorization: Bearer.
    if value.startswith("cfk_"):
        return {
            "X-Auth-Key": value,
            "X-Auth-Email": os.environ.get(
                "CLOUDFLARE_EMAIL", "Kristallo1998@gmail.com"
            ),
        }
    return {"Authorization": "Bearer " + value}


def api(path: str, data=None, method="GET"):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    headers = {"Content-Type": "application/json"}
    headers.update(auth_headers())
    req = urllib.request.Request(
        API + path,
        data=body,
        method=method,
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    if not token():
        print("Нет токена Cloudflare (tools/.cf-token).", file=sys.stderr)
        return 1
    zones = api("/zones?name=" + urllib.parse.quote(ZONE_NAME))
    if not zones.get("success") or not zones.get("result"):
        print("Зона не найдена:", zones.get("errors"), file=sys.stderr)
        return 1
    zone_id = zones["result"][0]["id"]
    result = api(
        f"/zones/{zone_id}/purge_cache", {"purge_everything": True}, method="POST"
    )
    if not result.get("success"):
        print("Ошибка очистки кеша:", result.get("errors"), file=sys.stderr)
        return 1
    print("Кеш Cloudflare очищен")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
