#!/usr/bin/env python3
"""Бесплатная SEO-автоматизация KRISTINAYARS (без платных сервисов).

    .venv/bin/python tools/automation.py domain   # домен и SSL
    .venv/bin/python tools/automation.py report   # еженедельный отчёт GSC+GA4+GMC
    .venv/bin/python tools/automation.py check    # проверка собранного сайта
    .venv/bin/python tools/automation.py yandex   # повтор отправки sitemap в Яндекс
    .venv/bin/python tools/automation.py all      # всё сразу

Результаты пишутся в listing/automation/ (каталог игнорируется git).
"""

import json
import re
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import ga4  # noqa: E402
import gsc  # noqa: E402
import yandex_webmaster as yw  # noqa: E402

OUT = ROOT / "listing" / "automation"
DOMAIN = "kristinayars.ru"
SITE_HOST = "www.kristinayars.ru"
MERCHANT_ID = "5906925636"
GMC_SCOPE = "https://www.googleapis.com/auth/content"


def log(name, text):
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{stamp}] {text.strip()}\n"
    print(line, end="")
    with (OUT / f"{name}.log").open("a", encoding="utf-8") as f:
        f.write(line)


def alert(name, text):
    log(name, "ВНИМАНИЕ: " + text)


# ---------- домен и SSL ----------


def whois_raw(domain):
    with socket.create_connection(("whois.ripn.net", 43), timeout=20) as s:
        s.sendall((domain + "\r\n").encode("ascii"))
        chunks = []
        while True:
            part = s.recv(4096)
            if not part:
                break
            chunks.append(part)
    raw = b"".join(chunks)
    for enc in ("utf-8", "cp1251", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def parse_whois(text):
    result = {}
    for key in ("paid-till", "free-date", "state"):
        m = re.search(rf"^{key}:\s*(.+)$", text, re.I | re.M)
        if m:
            result[key] = m.group(1).strip()
    return result


def ssl_expiry(host):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=20) as raw:
        with ctx.wrap_socket(raw, server_hostname=host) as s:
            cert = s.getpeercert()
    return datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(
        tzinfo=timezone.utc
    )


def days_left(dt, now):
    return (dt - now).days


def domain_check():
    now = datetime.now(timezone.utc)
    info = parse_whois(whois_raw(DOMAIN))
    paid = info.get("paid-till", "")
    state = info.get("state", "")
    critical = False

    if paid:
        try:
            until = datetime.fromisoformat(paid.replace("Z", "+00:00"))
            left = days_left(until, now)
            log("domain", f"Домен {DOMAIN}: paid-till {paid} (через {left} дн.)")
            if left < 30:
                alert("domain", f"домен истекает через {left} дн. ({paid})")
                critical = True
        except ValueError:
            alert("domain", f"не удалось разобрать paid-till: {paid}")
    else:
        alert("domain", "в whois нет поля paid-till")
        critical = True

    if state:
        log("domain", f"Состояние: {state}")
        if "UNVERIFIED" in state.upper():
            alert(
                "domain",
                "данные владельца не подтверждены (UNVERIFIED) — проверить в RU-CENTER",
            )

    try:
        expiry = ssl_expiry(SITE_HOST)
        left = days_left(expiry, now)
        log("domain", f"SSL {SITE_HOST}: до {expiry.date()} (через {left} дн.)")
        if left < 30:
            alert("domain", f"SSL истекает через {left} дн. ({expiry.date()})")
            critical = True
    except Exception as exc:
        alert("domain", f"не удалось проверить SSL: {exc}")
        critical = True

    if not critical:
        log("domain", "Домен и SSL в порядке")
    return not critical


# ---------- еженедельный отчёт ----------


def gsc_block(days):
    clicks, views, ctr, pos = gsc.totals(days)
    top = gsc.report(["query"], days, 10).get("rows", [])
    lines = [
        f"- Показы: {views}",
        f"- Клики: {clicks}",
        f"- CTR: {ctr * 100:.2f}%",
        f"- Средняя позиция: {pos:.1f}",
        "",
        "Топ запросов:",
    ]
    for row in top:
        key = " · ".join(row.get("keys", []))
        lines.append(
            f"- {key}: {row.get('impressions', 0)} показов, "
            f"{row.get('clicks', 0)} кликов, поз. {row.get('position', 0):.1f}"
        )
    return "\n".join(lines)


def ga4_block(days):
    data = ga4.report(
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
    v = ga4.values(row)
    events = ga4.report(
        ["eventCount", "totalUsers"], ["eventName"], days=days, limit=10
    ).get("rows", [])
    lines = [
        f"- Сеансы: {v[0]}",
        f"- Пользователи: {v[1]}",
        f"- Просмотры страниц: {v[2]}",
        f"- Отказы: {float(v[3] or 0) * 100:.1f}%",
        f"- Средняя длительность: {float(v[4] or 0) / 60:.1f} мин",
        "",
        "События:",
    ]
    for event in events:
        name, count, users = ga4.values(event)
        lines.append(f"- {name}: {count} ({users} юзеров)")
    return "\n".join(lines)


def merchant_block():
    t = ga4.token(GMC_SCOPE)
    url = (
        f"https://shoppingcontent.googleapis.com/content/v2.1/{MERCHANT_ID}/products"
        "?maxResults=250"
    )
    products = []
    while url:
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + t})
        with urllib.request.urlopen(req, timeout=45) as r:
            data = json.loads(r.read())
        products.extend(data.get("resources", []))
        token_page = data.get("nextPageToken")
        url = (
            f"https://shoppingcontent.googleapis.com/content/v2.1/{MERCHANT_ID}/products"
            f"?maxResults=250&pageToken={token_page}"
            if token_page
            else None
        )
    lines = [
        f"- Товаров в аккаунте: {len(products)}",
        "- Фиды и предупреждения по изображениям проверяются в UI Merchant Center.",
    ]
    return "\n".join(lines)


def weekly_report(days=7):
    text = (
        f"# SEO-отчёт KRISTINAYARS за {days} дней\n\n"
        f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
        "## GSC\n\n" + gsc_block(days) + "\n\n"
        "## GA4\n\n" + ga4_block(days) + "\n\n"
        "## Merchant Center\n\n" + merchant_block() + "\n"
    )
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "weekly-report.md"
    path.write_text(text, encoding="utf-8")
    log("report", f"Отчёт сохранён: {path}")
    return True


# ---------- проверка сайта ----------


def site_check():
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "check_site.py"), str(ROOT / "site")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=300,
    )
    output = (result.stdout + result.stderr).strip()
    log("check", output[-2000:] or "check_site не вернул вывода")
    # Крупные изображения — известное информационное замечание, не ошибка.
    if result.returncode != 0 or re.search(r"ОШИБКА|КРИТИЧНО", output, re.I):
        alert(
            "check",
            "есть ошибки в проверке сайта — см. listing/automation/check.log",
        )
        return False
    return True


# ---------- Яндекс: повтор sitemap ----------


def yandex_sitemap(attempts=3, delays=(0, 10, 45)):
    uid, _ = yw.user_id()
    hid = yw.host_id()
    endpoint = f"{yw.API}/user/{uid}/hosts/{hid}/user-added-sitemaps"
    sitemap_url = f"{yw.site_url()}/sitemap.xml"

    # Если sitemap уже добавлен — повторно отправлять не нужно.
    try:
        current = yw.api(f"/user/{uid}/hosts/{hid}/user-added-sitemaps")
        for item in current.get("sitemaps", []):
            if item.get("url") == sitemap_url:
                log("yandex", f"Sitemap уже добавлен: {sitemap_url}")
                return True
    except SystemExit:
        pass

    body = json.dumps({"url": sitemap_url}).encode()
    last = ""
    for i in range(attempts):
        if delays[i]:
            time.sleep(delays[i])
        req = urllib.request.Request(
            endpoint,
            data=body,
            method="POST",
            headers={
                "Authorization": "OAuth " + yw.token(),
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": "KRISTINAYARS-site/1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                answer = r.read().decode("utf-8", "replace")
                log(
                    "yandex",
                    f"Sitemap отправлен (попытка {i + 1}, HTTP {r.status}): {answer[:200]}",
                )
                return True
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:200]
            last = f"HTTP {exc.code}: {detail}"
            if exc.code == 409:
                log("yandex", f"Sitemap уже добавлен (409): {sitemap_url}")
                return True
            log("yandex", f"Попытка {i + 1}: {last}")
        except Exception as exc:
            last = str(exc)
            log("yandex", f"Попытка {i + 1}: {last}")
    alert(
        "yandex",
        f"API Яндекса не принял sitemap после {attempts} попыток ({last}) — "
        "отправить вручную в Вебмастере",
    )
    return False


COMMANDS = {
    "domain": domain_check,
    "report": weekly_report,
    "check": site_check,
    "yandex": yandex_sitemap,
}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "all":
        results = []
        for name, fn in COMMANDS.items():
            try:
                results.append(fn())
            except Exception as exc:
                alert(name, f"исключение: {exc}")
                results.append(False)
        sys.exit(0 if all(results) else 1)
    if cmd not in COMMANDS:
        sys.exit("Команды: domain, report, check, yandex, all")
    try:
        ok = COMMANDS[cmd]()
    except Exception as exc:
        alert(cmd, f"исключение: {exc}")
        sys.exit(1)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
