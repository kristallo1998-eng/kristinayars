#!/usr/bin/env python3
"""Отчёты Google Search Console через API и существующий service account.

    .venv/bin/python tools/gsc.py summary 30
    .venv/bin/python tools/gsc.py queries 30
    .venv/bin/python tools/gsc.py pages 30

Сайт: sc-domain:kristinayars.ru (доменный ресурс). Именно он используется
и для чтения отчётов, и для записи — URL-prefix ресурс даёт 403 на PUT.
Сервисный аккаунт из tools/.secrets/gsc-service-account.json должен иметь
«Полный доступ» в GSC → Настройки → Пользователи и разрешения.

    .venv/bin/python tools/gsc.py submit
"""

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta

from ga4 import token

SITE = "sc-domain:kristinayars.ru"
API = "https://searchconsole.googleapis.com/webmasters/v3/sites/"
SCOPE = "https://www.googleapis.com/auth/webmasters"
SITEMAP = "https://www.kristinayars.ru/sitemap.xml"


def report(dimensions, days, limit=20):
    url = API + urllib.parse.quote(SITE, safe="") + "/searchAnalytics/query"
    body = {
        "startDate": (date.today() - timedelta(days=days)).isoformat(),
        "endDate": date.today().isoformat(),
        "dimensions": list(dimensions),
        "rowLimit": limit,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + token(SCOPE),
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"GSC HTTP {e.code}: {e.read()[:400].decode('utf-8', 'ignore')}")


def totals(days):
    rows = report(["query"], days, 1000).get("rows", [])
    views = sum(r.get("impressions", 0) for r in rows)
    clicks = sum(r.get("clicks", 0) for r in rows)
    pos = (
        sum(r.get("position", 0) * r.get("impressions", 0) for r in rows) / views
        if views
        else 0
    )
    return clicks, views, (clicks / views if views else 0), pos


def show(dimensions, days, limit, label):
    d = report(dimensions, days, limit)
    print(f"{label} за {days} дней:")
    for row in d.get("rows", []):
        key = " · ".join(row.get("keys", []))
        print(
            f"  {row.get('impressions', 0):>6} показов · {row.get('clicks', 0):>4} кликов · "
            f"CTR {row.get('ctr', 0) * 100:4.1f}% · поз. {row.get('position', 0):4.1f} · {key}"
        )
    if not d.get("rows"):
        print("  данных пока нет")


def submit_sitemap():
    url = (
        API
        + urllib.parse.quote(SITE, safe="")
        + "/sitemaps/"
        + urllib.parse.quote(SITEMAP, safe="")
    )
    req = urllib.request.Request(
        url,
        method="PUT",
        headers={"Authorization": "Bearer " + token(SCOPE)},
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            print(f"Sitemap отправлен: {SITEMAP} (HTTP {r.status})")
    except urllib.error.HTTPError as e:
        sys.exit(f"GSC HTTP {e.code}: {e.read()[:400].decode('utf-8', 'ignore')}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "summary"
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    if cmd == "summary":
        clicks, views, ctr, pos = totals(days)
        print(f"GSC {SITE} за {days} дней")
        print(
            f"  показы: {views}, клики: {clicks}, CTR: {ctr * 100:.2f}%, средняя позиция: {pos:.1f}"
        )
    elif cmd == "queries":
        show(["query"], days, 30, "Поисковые запросы")
    elif cmd == "pages":
        show(["page"], days, 30, "Страницы")
    elif cmd == "submit":
        submit_sitemap()
    else:
        sys.exit("Команды: summary, queries, pages, submit")
