#!/usr/bin/env python3
"""Работа с Яндекс.Вебмастером через бесплатный API.

    python3 tools/yandex_webmaster.py token    # сохранить OAuth-токен
    python3 tools/yandex_webmaster.py sitemap  # список сабмитов + добавить sitemap.xml
    python3 tools/yandex_webmaster.py queries  # запросы и позиции → data/queries.csv
    python3 tools/yandex_webmaster.py summary  # сводка по домену

Токен лежит в tools/.ym-token и НЕ попадает в git (см. .gitignore).

Как получить токен (один раз, бесплатно):
  1. Зарегистрировать приложение: https://oauth.yandex.ru/client/new
     → получить Client ID (достаточно публичного, секрет можно не указывать).
  2. Открыть в браузере (Client ID лежит в tools/.ym-client-id):
     https://oauth.yandex.ru/authorize?response_type=token&client_id=5100e9689aae4801a9bd19e8d002afe9&scope=ym%3Ametrics%20ym%3Aaccess%3Auser
  3. Скопировать значение access_token из адресной строки и выполнить:
     python3 tools/yandex_webmaster.py token
"""

import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT / "tools" / ".ym-token"
OUT = ROOT / "data" / "queries.csv"
API = "https://api.webmaster.yandex.net/v4"
SECRETS_FILE = ROOT / "tools" / ".secrets" / "yandex_webmaster.env"


def site_url():
    src = (ROOT / "js" / "brand.js").read_text(encoding="utf-8")
    m = re.search(r'const SITE = \{.*?url:\s*"([^"]+)"', src, re.S)
    return (m.group(1) if m else "https://kristinayars.ru").rstrip("/")


def _secret(name):
    """Значение из окружения или из tools/.secrets/yandex_webmaster.env."""
    val = os.environ.get(name, "").strip()
    if val:
        return val
    if SECRETS_FILE.exists():
        for line in SECRETS_FILE.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip("\"'")
    return ""


def token():
    t = (
        _secret("YANDEX_WEBMASTER_TOKEN")
        or _secret("YANDEX_WM_TOKEN")
        or (
            TOKEN_FILE.read_text(encoding="utf-8").strip()
            if TOKEN_FILE.exists()
            else ""
        )
    )
    if not t:
        print("Нет токена. Выполните: python3 tools/yandex_webmaster.py token")
        sys.exit(1)
    return t


def host_id():
    """ID сайта в Вебмастере, например https:www.kristinayars.ru:443."""
    return _secret("YANDEX_WEBMASTER_HOST") or re.sub(
        r"^https://([^/:]+).*", r"https:\1:443", site_url()
    )


def api(path, method="GET", body=None):
    url = f"{API}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"OAuth {token()}",
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "KRISTINAYARS-site/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        if "HOST_NOT_LOADED" in detail:
            print(
                "Сайт подтверждён в Вебмастере, но Яндекс ещё не загрузил данные "
                "по нему. Отчёты появятся через несколько дней после индексации."
            )
        elif e.code >= 500:
            print(
                f"Вебмастер временно недоступен (HTTP {e.code}). "
                "Сервис восстанавливают — повторите позже, без частых попыток."
            )
        else:
            print(f"Ошибка API {e.code}: {detail}")
        sys.exit(1)
    except Exception as exc:
        print(f"Не удалось выполнить запрос: {exc}")
        sys.exit(1)


def user_id():
    data = api("/user")
    if "user_id" in data:
        return data["user_id"], data
    users = data.get("users", [])
    if not users:
        print("Нет доступных сайтов. Проверьте токен и права в Вебмастере.")
        sys.exit(1)
    return users[0]["uid"], users[0]


def cmd_token():
    print("Вставьте access_token из oauth.yandex.ru (см. шапку файла):")
    t = input("Токен: ").strip()
    if not t:
        sys.exit("Пустой токен")
    TOKEN_FILE.write_text(t + "\n", encoding="utf-8")
    TOKEN_FILE.chmod(0o600)
    print(f"Сохранено в {TOKEN_FILE.relative_to(ROOT)}")


def cmd_sitemap():
    uid, _ = user_id()
    hid = host_id()
    print(f"Сайт: {hid}")
    data = api(f"/user/{uid}/hosts/{hid}/sitemaps")
    subs = data.get("sitemaps", [])
    if not subs:
        print("Сабмитов нет.")
    for s in subs:
        print(
            f"  {s.get('url', '')}  ошибок: {s.get('errors_count', 0)}  "
            f"статус: {s.get('status', '')}"
        )
    print("\nДобавляем sitemap.xml в отправку…")
    r = api(
        f"/user/{uid}/hosts/{hid}/user-added-sitemaps",
        method="POST",
        body={"url": f"{site_url()}/sitemap.xml"},
    )
    print("Ответ:", r or "принято")


def cmd_queries(days=30):
    uid, _ = user_id()
    hid = host_id()
    date_to = date.today()
    date_from = date_to - timedelta(days=days)
    qs = f"?order_by=TOTAL_SHOWS&limit=500&date_from={date_from}&date_to={date_to}"
    data = api(f"/user/{uid}/hosts/{hid}/search-queries/popular{qs}")
    top = data.get("queries", [])
    if not top:
        print("Данных по запросам нет (или ещё нет статистики).")
        return
    print(f"Топ запросов за {days} дней: {len(top)}")

    rows = []
    for q in top:
        ind = q.get("indicators", {})
        rows.append(
            [
                q.get("query_text", ""),
                round(ind.get("TOTAL_SHOWS", 0)),
                round(ind.get("TOTAL_CLICKS", 0)),
                round(ind.get("AVG_SHOW_POSITION", 0), 1),
            ]
        )

    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["запрос", "показов", "кликов", "ср. позиция"])
        w.writerows(rows)
    print(f"Отчёт: {OUT.relative_to(ROOT)}")

    print("\nТоп-20 запросов по показам:")
    for q, shows, clicks, pos in rows[:20]:
        print(f"  {shows:>7} показов · {clicks:>5} кликов · поз. {pos:>5} · {q}")


def cmd_summary():
    uid, _ = user_id()
    hid = host_id()
    data = api(f"/user/{uid}/hosts/{hid}/summary")
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "token":
        cmd_token()
    elif cmd == "sitemap":
        cmd_sitemap()
    elif cmd == "queries":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        cmd_queries(days)
    elif cmd == "summary":
        cmd_summary()
    else:
        print(__doc__)
        print("Команды: token | sitemap | queries [дней] | summary")


if __name__ == "__main__":
    main()
