#!/usr/bin/env python3
"""Отчёты GA4 через Data API и существующий service account.

    .venv/bin/python tools/ga4.py summary
    .venv/bin/python tools/ga4.py pages 30

Зависимости: google-auth, requests (установлены в .venv).
Ключ: tools/.secrets/gsc-service-account.json (тот же, что для Search Console).
ID свойства: tools/.secrets/ga4.env (GA4_PROPERTY_ID).
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CREDS = ROOT / "tools" / ".secrets" / "gsc-service-account.json"
ENV = ROOT / "tools" / ".secrets" / "ga4.env"
API = "https://analyticsdata.googleapis.com/v1beta/properties/"

SCOPES = ["https://www.googleapis.com/auth/analytics.readonly"]


def token(scope=None):
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account

    creds = service_account.Credentials.from_service_account_file(
        str(CREDS), scopes=[scope] if scope else SCOPES
    )
    creds.refresh(Request())
    return creds.token


def property_id():
    if ENV.exists():
        for line in ENV.read_text(encoding="utf-8").splitlines():
            if line.startswith("GA4_PROPERTY_ID="):
                return line.split("=", 1)[1].strip().strip("\"'")
    sys.exit("Нет GA4_PROPERTY_ID в tools/.secrets/ga4.env")


def report(metrics, dimensions=(), days=7, limit=10):
    body = {
        "dateRanges": [{"startDate": f"{days}daysAgo", "endDate": "today"}],
        "metrics": [{"name": m} for m in metrics],
        "dimensions": [{"name": d} for d in dimensions],
        "limit": limit,
    }
    url = API + property_id() + ":runReport"
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + token(),
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"GA4 HTTP {e.code}: {e.read()[:300].decode('utf-8', 'ignore')}")


def values(row):
    return [v.get("value", "") for v in row.get("dimensionValues", [])] + [
        v.get("value", "") for v in row.get("metricValues", [])
    ]


def norm_path(p):
    """Обрезаем исторические дубли URL: /x.html → /x, /index.html → /.

    Сайт уже отдаёт 301 с .html на чистые URL (коммит 5f376ec0), старые
    визиты в GA4 остаются с расширением — склеиваем их в отчёте.
    """
    if p.endswith("/index.html"):
        return p[: -len("index.html")]
    if p.endswith(".html"):
        return p[: -len(".html")]
    return p


def summary(days):
    data = report(
        [
            "sessions",
            "totalUsers",
            "screenPageViews",
            "bounceRate",
            "averageSessionDuration",
        ],
        days=days,
    )
    row = data.get("rows", [{}])[0]
    v = values(row)
    print(f"GA4 за {days} дней (свойство {property_id()})")
    print(f"  сеансы: {v[0]}")
    print(f"  пользователи: {v[1]}")
    print(f"  просмотры страниц: {v[2]}")
    print(f"  отказы: {float(v[3] or 0) * 100:.1f}%")
    print(f"  средняя длительность: {float(v[4] or 0) / 60:.1f} мин")


def events(days):
    data = report(["eventCount", "totalUsers"], ["eventName"], days=days, limit=30)
    print(f"События за {days} дней:")
    for row in data.get("rows", []):
        name, count, users = values(row)
        print(f"  {count:>6} · {users:>5} юзеров · {name}")


def pages(days):
    data = report(
        ["screenPageViews", "sessions", "totalUsers"],
        ["pagePath"],
        days=days,
        limit=20,
    )
    print(f"Топ страниц за {days} дней:")
    agg = {}
    for row in data.get("rows", []):
        path, views, sessions, users = values(row)
        path = norm_path(path)
        a = agg.setdefault(path, [0, 0, 0])
        a[0] += int(views or 0)
        a[1] += int(sessions or 0)
        a[2] += int(users or 0)
    for path, (views, sessions, users) in sorted(agg.items(), key=lambda kv: -kv[1][0]):
        print(
            f"  {views:>6} просмотров · {sessions:>5} сеансов · {users:>5} юзеров · {path}"
        )


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "summary"
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    if cmd == "summary":
        summary(days)
    elif cmd == "pages":
        pages(days)
    elif cmd == "events":
        events(days)
    else:
        sys.exit("Команды: summary, pages, events")
