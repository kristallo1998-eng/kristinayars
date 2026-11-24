#!/usr/bin/env python3
"""Отчёт из Bing Webmaster Tools через JSON API.

    python3 tools/bing_webmaster.py           # сводка по сайту
    python3 tools/bing_webmaster.py sitemap   # отправить sitemap.xml повторно

Ключ берётся из tools/.secrets/bing_webmaster.env (BING_WEBMASTER_API_KEY).
Официальный SOAP/POX API объявлен устаревшим, но JSON-методы на
ssl.bing.com/webmaster/api.svc/json/ по-прежнему отвечают (2019–2026).
Некоторые методы retirement-списка (GetSites и др.) уже возвращают 404 —
используются актуальные аналоги: GetUserSites, GetFeeds и т.д.
"""

import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / "tools" / ".secrets" / "bing_webmaster.env"
BASE = "https://ssl.bing.com/webmaster/api.svc/json/"


def api_key():
    val = __import__("os").environ.get("BING_WEBMASTER_API_KEY", "").strip()
    if not val and SECRETS.exists():
        for line in SECRETS.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("BING_WEBMASTER_API_KEY="):
                val = line.split("=", 1)[1].strip().strip("\"'")
    if not val:
        sys.exit("Нет ключа Bing. Проверьте tools/.secrets/bing_webmaster.env")
    return val


def api(method, **params):
    params["apikey"] = api_key()
    url = BASE + method + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=40) as r:
            return json.loads(r.read()).get("d")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:200]
        print(f"Метод {method}: HTTP {e.code} {detail}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"Метод {method}: {e}", file=sys.stderr)
        return None


def msdate(value):
    n = re.search(r"\d+", value or "")
    if not n:
        return "—"
    ts = int(n.group()) / 1000
    if ts <= 0:
        return "—"
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def main():
    sites = api("GetUserSites") or []
    if not sites:
        sys.exit("В Bing нет добавленных сайтов или ключ недействителен.")
    site = sites[0]
    url = site["Url"]
    print(f"Сайт: {url}")
    print(f"  подтверждён: {'да' if site.get('IsVerified') else 'НЕТ'}")
    print(f"  код подтверждения: {site.get('AuthenticationCode', '—')}")
    print(f"  DNS-код: {site.get('DnsVerificationCode', '—')}")

    feeds = api("GetFeeds", siteUrl=url) or []
    print(f"\nSitemap в Bing: {len(feeds)}")
    for f in feeds:
        print(
            f"  {f.get('Url')} — {f.get('Status')}, URL: {f.get('UrlCount', 0)}, "
            f"отправлен {msdate(f.get('Submitted'))}, прочитан {msdate(f.get('LastCrawled'))}"
        )

    quota = api("GetUrlSubmissionQuota", siteUrl=url) or {}
    print(
        f"\nЛимит отправки URL: {quota.get('DailyQuota', 0)}/день, "
        f"{quota.get('MonthlyQuota', 0)}/месяц"
    )

    stats = api("GetCrawlStats", siteUrl=url) or []
    if stats:
        total = {
            k: sum(x.get(k, 0) for x in stats)
            for k in ("CrawledPages", "CrawlErrors", "Code4xx", "Code5xx", "InIndex")
        }
        print(
            f"\nОбход: {total['CrawledPages']} страниц, ошибок {total['CrawlErrors']} "
            f"(4xx: {total['Code4xx']}, 5xx: {total['Code5xx']}), "
            f"в индексе: {total['InIndex']}"
        )
        last = stats[-1]
        print(
            f"  последний день: {msdate(last.get('Date'))} — {last.get('CrawledPages')} страниц"
        )

    issues = api("GetCrawlIssues", siteUrl=url) or []
    print(f"\nПроблемы обхода: {len(issues)}")
    for i in issues[:5]:
        print("  ", json.dumps(i, ensure_ascii=False)[:180])

    queries = api("GetQueryStats", siteUrl=url) or []
    traffic = api("GetRankAndTrafficStats", siteUrl=url) or []
    clicks = sum(x.get("Clicks", 0) for x in traffic)
    shows = sum(x.get("Impressions", 0) for x in traffic)
    print(f"\nЗапросы: {len(queries)}, показы: {shows}, клики: {clicks}")
    if not queries and not clicks:
        print("  статистика появится после индексации страниц (обычно 1–3 недели)")


def submit_sitemap():
    sites = api("GetUserSites") or []
    if not sites:
        sys.exit("Нет сайтов в Bing")
    url = sites[0]["Url"].rstrip("/")
    result = api("SubmitFeed", siteUrl=sites[0]["Url"], feedUrl=f"{url}/sitemap.xml")
    print("Ответ:", result or "принято")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sitemap":
        submit_sitemap()
    else:
        main()
