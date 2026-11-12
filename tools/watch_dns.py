#!/usr/bin/env python3
"""Фоновая проверка: пока DNS не переключён на CNAME → Pages, домен не поднимется.

    python3 tools/watch_dns.py --minutes 120

Каждую минуту:
  1. проверяет, что CNAME для kristinayars.ru / www.kristinayars.ru ведёт
     на kristinayars.pages.dev (через авторитетные NS Cloudflare);
  2. как только переключение сделано — перепривязывает домены к Pages-проекту
     (иначе они останутся в статусе pending);
  3. проверяет, что сайт отвечает 200 по HTTPS;
  4. останавливается.
"""

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT / "tools" / ".cf-token"
ACCOUNT_ID = "9be165416be24b63bfa90014de17efa2"
PROJECT = "kristinayars"
PAGES_DOMAIN = "kristinayars.pages.dev"
HOSTS = ["kristinayars.ru", "www.kristinayars.ru"]
API = "https://api.cloudflare.com/client/v4"


def token():
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text(encoding="utf-8").strip()
    import os

    return os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()


def api(path, method="GET", body=None):
    req = urllib.request.Request(
        f"{API}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={
            "Authorization": f"Bearer {token()}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {
            "success": False,
            "errors": [{"message": e.read().decode("utf-8", "replace")[:160]}],
        }
    except Exception as exc:
        return {"success": False, "errors": [{"message": str(exc)}]}


def ns_servers():
    z = api("/zones?name=kristinayars.ru").get("result") or []
    return z[0]["name_servers"] if z else []


def resolve_via_ns(host, ns):
    """Резолвит A/CNAME через авторитетный NS Cloudflare (без локального кэша)."""
    import subprocess as sp

    out = ""
    for q, t in (("CNAME", "CNAME"), ("A", "A")):
        r = sp.run(
            ["dig", f"@{ns[0]}", host, t, "+short"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        out += r.stdout
    return out.strip()


def site_status():
    """Проверка через актуальный IP (локальный DNS-кеш может быть устаревшим)."""
    import subprocess as sp
    r = sp.run(["dig", "@1.1.1.1", "+short", "kristinayars.ru", "A"],
               capture_output=True, text=True, timeout=20)
    ips = [x for x in r.stdout.split() if x.count(".") == 3]
    if not ips:
        return 0
    for ip in ips[:2]:
        c = sp.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                    "--resolve", f"kristinayars.ru:443:{ip}", "--max-time", "20",
                    "https://kristinayars.ru/"],
                   capture_output=True, text=True, timeout=40)
        code = c.stdout.strip()
        if code and code != "000":
            return int(code)
    return 0


def reattach():
    for d in HOSTS:
        api(
            f"/accounts/{ACCOUNT_ID}/pages/projects/{PROJECT}/domains/{d}",
            method="DELETE",
        )
    time.sleep(3)
    for d in HOSTS:
        api(
            f"/accounts/{ACCOUNT_ID}/pages/projects/{PROJECT}/domains",
            method="POST",
            body={"name": d},
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=int, default=120)
    args = ap.parse_args()
    deadline = time.time() + args.minutes * 60
    last_status = None

    while time.time() < deadline:
        ns = ns_servers()
        stamp = time.strftime("%H:%M:%S")
        if not ns:
            print(f"{stamp}  не могу получить NS зоны")
            time.sleep(60)
            continue

        rec = resolve_via_ns(HOSTS[0], ns)
        cname_ok = PAGES_DOMAIN in rec
        code = site_status()
        print(
            f"{stamp}  CNAME→Pages: {'да' if cname_ok else 'нет'} | "
            f"сайт: {code} | записи: {rec.replace(chr(10), ' ')[:80]}"
        )

        if code == 200:
            print("\nСайт работает ✓")
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "check_site.py"),
                    "https://kristinayars.ru",
                ]
            )
            return

        if cname_ok and last_status != "reattach":
            print("   CNAME настроен — перепривязываю домены к Pages")
            reattach()
            last_status = "reattach"
        time.sleep(60)

    print(
        "Время вышло. Проверка DNS вручную: "
        f"dig @jaxson.ns.cloudflare.com kristinayars.ru CNAME"
    )


if __name__ == "__main__":
    main()
