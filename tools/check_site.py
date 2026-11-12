#!/usr/bin/env python3
"""Внешняя проверка сайта — запускать после публикации.

    python3 tools/check_site.py                     # проверка kristinayars.ru
    python3 tools/check_site.py https://site.ru     # другой адрес
    python3 tools/check_site.py --local            # локальная копия (http://localhost:8765)

Проверяет: коды ответов всех страниц из sitemap, robots.txt, sitemap.xml,
время ответа, размер страниц, битые внутренние ссылки, canonical и h1.
"""

import argparse
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (compatible; KRISTINAYARS-check/1.0)"}


def fetch(url, timeout=30):
    t0 = time.time()
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            return r.status, body, time.time() - t0, None
    except urllib.error.HTTPError as e:
        return e.code, "", time.time() - t0, str(e.reason)
    except Exception as exc:
        return 0, "", time.time() - t0, str(exc)


def check_page(url):
    status, body, dt, err = fetch(url)
    return {
        "url": url,
        "status": status,
        "time": dt,
        "size": len(body),
        "error": err,
        "canonical": bool(re.search(r'<link rel="canonical"', body)),
        "h1": len(re.findall(r"<h1[^>]*>", body)),
        "title": bool(re.search(r"<title>", body)),
        "desc": bool(re.search(r'name="description"', body)),
        "links": re.findall(r'(?<![-\w])(?:href|src)="([^"]+)"', body),
        "body": body,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base", nargs="?", default="https://kristinayars.ru")
    ap.add_argument("--local", action="store_true", help="проверять локальную копию")
    args = ap.parse_args()

    base = args.base.rstrip("/")
    if args.local:
        base = "http://localhost:8765"

    print(f"Проверка: {base}\n")

    # --- robots.txt и sitemap.xml
    for path in ("/robots.txt", "/sitemap.xml"):
        status, body, dt, err = fetch(base + path)
        ok = "OK " if status == 200 else "!! "
        print(f"{ok}{path:16s} код {status}, {dt:.2f} с, {len(body)} байт {err or ''}")
        if path == "/robots.txt" and status == 200:
            for line in body.splitlines():
                if line.lower().startswith("sitemap"):
                    print(f"   → {line}")

    # --- страницы из sitemap
    status, sm, _, _ = fetch(base + "/sitemap.xml")
    urls = re.findall(r"<loc>(.*?)</loc>", sm) if status == 200 else []
    if not urls:
        print("!! Не удалось получить список страниц из sitemap.xml")
        sys.exit(1)
    print(f"\nСтраниц в sitemap: {len(urls)}")

    local = args.local
    targets = [
        u.replace("https://kristinayars.ru", base).replace(
            "http://kristinayars.ru", base
        )
        for u in urls
    ]

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(check_page, targets))

    problems = []
    for r in results:
        if r["status"] != 200:
            problems.append(f"код {r['status']} — {r['url']} {r['error'] or ''}")
        if not r["title"]:
            problems.append(f"нет <title> — {r['url']}")
        if not r["desc"]:
            problems.append(f"нет description — {r['url']}")
        if not r["canonical"]:
            problems.append(f"нет canonical — {r['url']}")
        if r["h1"] != 1:
            problems.append(f"h1: {r['h1']} — {r['url']}")

    slow = sorted(results, key=lambda x: -x["time"])[:5]
    big = sorted(results, key=lambda x: -x["size"])[:5]
    avg = sum(r["time"] for r in results) / len(results)

    print(
        f"\nОтвет: 200 — {sum(1 for r in results if r['status'] == 200)} из {len(results)}"
    )
    print(f"Среднее время: {avg:.2f} с")
    print("\nСамые медленные:")
    for r in slow:
        print(f"  {r['time']:.2f} с  {r['url']}")
    print("\nСамые большие:")
    for r in big:
        print(f"  {r['size'] / 1024:.0f} КБ  {r['url']}")

    # --- битые внутренние ссылки
    print("\nПроверка внутренних ссылок…")
    checked, broken = set(), []
    for r in results:
        for link in r["links"]:
            if link.startswith(("http", "mailto", "tel", "#", "data:")):
                continue
            path = link.split("?")[0].split("#")[0]
            if not path:
                continue
            # относительные ссылки считаем от адреса страницы
            absolute = urljoin(r["url"], path)
            if absolute in checked:
                continue
            checked.add(absolute)
            st, _, _, err = fetch(absolute)
            if st != 200:
                broken.append(f"{st or '??'} — {absolute}")
    print(f"Уникальных внутренних ссылок: {len(checked)}, битых: {len(broken)}")
    for b in broken[:20]:
        print("  !!", b)

    if problems:
        print(f"\nЗамечаний: {len(problems)}")
        for p in problems[:30]:
            print("  !!", p)
    else:
        print("\nКритичных замечаний нет.")

    ok = not problems and not broken
    print("\nИТОГ:", "всё в порядке" if ok else "нужно исправить")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
