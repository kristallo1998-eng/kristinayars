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
  2. Открыть в браузере (подставить свой Client ID):
     https://oauth.yandex.ru/authorize?response_type=token&client_id=ВАШ_CLIENT_ID&scope=ym%3Ametrics%20ym%3Aaccess%3Auser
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
API = "https://api.webmaster.yandex.ru/v4"


def site_url():
    src = (ROOT / "js" / "brand.js").read_text(encoding="utf-8")
    m = re.search(r'const SITE = \{.*?url:\s*"([^"]+)"', src, re.S)
    return (m.group(1) if m else "https://kristinayars.ru").rstrip("/")


def token():
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text(encoding="utf-8").strip()
    env = os.environ.get("YANDEX_WM_TOKEN")
    if env:
        return env.strip()
    print("Нет токена. Выполните: python3 tools/yandex_webmaster.py token")
    sys.exit(1)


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
        print(f"Ошибка API {e.code}: {detail}")
        sys.exit(1)
    except Exception as exc:
        print(f"Не удалось выполнить запрос: {exc}")
        sys.exit(1)


def user_id():
    data = api("/user")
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
    uid, user = user_id()
    print(f"Сайт: {user.get('displayName', uid)}")
    data = api(f"/user/{uid}/sitemap")
    subs = data.get("sitemap", [])
    if not subs:
        print("Сабмитов нет.")
    for s in subs:
        print(
            f"  {s.get('sitemap_url')}  ошибок: {s.get('errors_count', 0)}  "
            f"в индексе: {s.get('sitemap_id', '')[:8]}…"
        )
    print("\nДобавляем sitemap.xml в отправку…")
    sm_url = site_url()
    enc = urllib.parse.quote(f"{sm_url}/sitemap.xml", safe="")
    r = api(f"/user/{uid}/sitemap/{enc}/add", method="POST")
    print("Ответ:", r or "принято")


def cmd_queries(days=30):
    uid, _ = user_id()
    date_to = date.today()
    date_from = date_to - timedelta(days=days)
    qs = f"date_from={date_from}&date_to={date_to}"

    top = api(f"/user/{uid}/search-queries/top?{qs}").get("queries", [])
    if not top:
        print("Данных по запросам нет (или ещё нет статистики).")
        return
    print(f"Топ запросов за {days} дней: {len(top)}")

    # позиции по этим запросам
    positions = api(
        f"/user/{uid}/search-queries/positions?{qs}",
        method="POST",
        body={"queries": [q["query"] for q in top[:100]]},
    ).get("positions", [])

    pos_by_query = {}
    for p in positions:
        q = p.get("query", "")
        urls = p.get("positions", [])
        our = None
        for u in urls:
            if "kristinayars.ru" in u.get("url", ""):
                our = u.get("position")
                break
        if our is not None:
            pos_by_query[q] = our

    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["запрос", "показов", "кликов", "ctr", "позиция"])
        for q in top:
            w.writerow(
                [
                    q.get("query", ""),
                    q.get("show", 0),
                    q.get("clicks", 0),
                    round(q.get("ctr", 0) * 100, 2),
                    pos_by_query.get(q.get("query", ""), ""),
                ]
            )
    print(f"Отчёт: {OUT.relative_to(ROOT)}")

    print("\nЗапросы, где сайт уже в топ-10 (используйте их в заголовках):")
    for q in top:
        p = pos_by_query.get(q.get("query", ""))
        if p and p <= 10:
            print(f"  {p:>3}. {q['query']}  показов: {q.get('show', 0)}")

    print("\nЗапросы без позиции — их стоит продвигать:")
    for q in top:
        if q.get("query", "") not in pos_by_query:
            print(f"      {q['query']}  показов: {q.get('show', 0)}")


def cmd_summary():
    uid, _ = user_id()
    data = api(f"/user/{uid}/summary")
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
