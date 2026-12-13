#!/usr/bin/env python3
"""Статистика Яндекс.Метрики через официальный API.

    python3 tools/metrika.py summary 30
    python3 tools/metrika.py pages 30

Токен берётся из tools/.metrika-token (или YANDEX_METRIKA_TOKEN).
У токена обязательно должен быть scope metrika:read — права администратора
в интерфейсе Метрики сами по себе scope не меняют. Отдельный файл нужен,
чтобы токен Метрики не заменял рабочий токен Вебмастера.
"""

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from yandex_webmaster import token as webmaster_token

ROOT = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT / "tools" / ".metrika-token"
API = "https://api-metrika.yandex.net"
COUNTER = 114216743


def token():
    """Отдельный токен Метрики, чтобы не ломать доступ к Вебмастеру."""
    if TOKEN_FILE.exists():
        for line in TOKEN_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                return line
    value = os.environ.get("YANDEX_METRIKA_TOKEN", "").strip()
    if value:
        return value
    return webmaster_token()


def get(path, params=None):
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": "OAuth " + token(),
            "User-Agent": "KRISTINAYARS-site/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        if e.code in (401, 403):
            raise SystemExit(
                "Ошибка доступа к Метрике: у токена нет scope metrika:read.\n"
                "Получите токен с доступом metrika:read и сохраните его в "
                "tools/.metrika-token (одной строкой).\n"
                f"Ответ API: {body[:200]}"
            )
        raise SystemExit(f"Метрика: HTTP {e.code}: {body[:200]}")


def period(days):
    end = date.today()
    return str(end - timedelta(days=days)), str(end)


def summary(days):
    d1, d2 = period(days)
    data = get(
        "/stat/v1/data",
        {
            "ids": COUNTER,
            "metrics": "ym:s:visits,ym:s:users,ym:s:pageviews,ym:s:bounceRate,ym:s:avgVisitDurationSeconds",
            "date1": d1,
            "date2": d2,
        },
    )
    totals = data["totals"]
    v = totals[0] if totals and isinstance(totals[0], list) else totals
    print(f"Яндекс.Метрика (счётчик {COUNTER}), {d1} — {d2}")
    print(f"  визиты: {v[0]}")
    print(f"  пользователи: {v[1]}")
    print(f"  просмотры: {v[2]}")
    print(f"  отказы: {float(v[3] or 0):.1f}%")
    print(f"  средняя длительность: {float(v[4] or 0) / 60:.1f} мин")


def pages(days):
    d1, d2 = period(days)
    data = get(
        "/stat/v1/data",
        {
            "ids": COUNTER,
            "metrics": "ym:pv:pageviews,ym:pv:users",
            "dimensions": "ym:pv:URLPath",
            "date1": d1,
            "date2": d2,
            "limit": 20,
        },
    )
    print(f"Топ страниц Метрики, {d1} — {d2}:")
    for row in data.get("data", []):
        dim = row["dimensions"][0].get("name", "")
        met = row["metrics"]
        print(f"  {met[0]:>5} просмотров · {met[1]:>5} пользователей · {dim}")


def top_products(days=30, limit=10):
    """Топ товаров по просмотрам → data/top_products.json.

    Из этого JSON build_home.py собирает блок «Часто смотрят» на главной.
    """
    d1, d2 = period(days)
    data = get(
        "/stat/v1/data",
        {
            "ids": COUNTER,
            "metrics": "ym:pv:pageviews,ym:pv:users",
            "dimensions": "ym:pv:URLPath",
            "date1": d1,
            "date2": d2,
            "sort": "-ym:pv:pageviews",
            "limit": 1000,
        },
    )
    views = {}
    for row in data.get("data", []):
        path = row["dimensions"][0].get("name", "")
        m = re.search(r"/product/(\d+)", path)
        if not m:
            continue
        pid = int(m.group(1))
        v = row["metrics"][0] or 0
        views[pid] = views.get(pid, 0) + v  # .html и query-варанты URL складываем
    items = sorted(views.items(), key=lambda kv: -kv[1])[:limit]
    out = ROOT / "data" / "top_products.json"
    out.write_text(
        json.dumps(
            {
                "days": days,
                "date1": d1,
                "date2": d2,
                "items": [{"id": pid, "views": v} for pid, v in items],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Топ товаров {d1} — {d2}: {len(items)} позиций → data/top_products.json")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "summary"
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    if cmd == "summary":
        summary(days)
    elif cmd == "pages":
        pages(days)
    elif cmd == "top-products":
        top_products(days)
    else:
        raise SystemExit("Команды: summary, pages, top-products")
