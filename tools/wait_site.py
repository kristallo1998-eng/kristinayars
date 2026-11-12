#!/usr/bin/env python3
"""Ожидание переключения NS на Cloudflare и запуск сайта на своём домене.

    python3 tools/wait_site.py            # ждать до 3 часов
    python3 tools/wait_site.py --timeout 30   # ждать 30 минут

Что делает:
  1. ждёт, пока зона в Cloudflare станет active (это произойдёт после
     смены NS-серверов в панели регистратора);
  2. привязывает kristinayars.ru и www.kristinayars.ru к Pages-проекту;
  3. ждёт выпуска сертификата;
  4. проверяет сайт снаружи (tools/check_site.py).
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
DOMAINS = ["kristinayars.ru", "www.kristinayars.ru"]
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
            "errors": [{"message": e.read().decode("utf-8", "replace")[:200]}],
        }
    except Exception as exc:
        return {"success": False, "errors": [{"message": str(exc)}]}


def zone_status():
    d = api("/zones?name=kristinayars.ru")
    zones = d.get("result") or []
    return zones[0]["status"] if zones else "нет зоны"


def attach(domain):
    d = api(
        f"/accounts/{ACCOUNT_ID}/pages/projects/{PROJECT}/domains",
        method="POST",
        body={"name": domain},
    )
    if d.get("success"):
        return (d.get("result") or {}).get("status", "?")
    return None


def domain_statuses():
    d = api(f"/accounts/{ACCOUNT_ID}/pages/projects/{PROJECT}")
    proj = d.get("result") or {}
    return proj.get("domains", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--timeout",
        type=int,
        default=180,
        help="сколько минут ждать (по умолчанию 180)",
    )
    args = ap.parse_args()

    if not token():
        sys.exit("Нет токена: tools/.cf-token или CLOUDFLARE_API_TOKEN")

    deadline = time.time() + args.timeout * 60
    print(f"Ждём переключения NS (до {args.timeout} мин)…")

    while time.time() < deadline:
        status = zone_status()
        print(f"  {time.strftime('%H:%M:%S')}  зона: {status}")
        if status == "active":
            print("Зона активирована ✓")
            break
        time.sleep(60)
    else:
        print("Зона не актививировалась — проверьте NS в панели регистратора.")
        sys.exit(1)

    for dom in DOMAINS:
        st = attach(dom)
        print(f"  {dom}: привязан, статус {st}")

    print("Ждём выпуска сертификата…")
    while time.time() < deadline:
        doms = domain_statuses()
        print(f"  {time.strftime('%H:%M:%S')}  домены: {doms}")
        if all(d not in doms for d in DOMAINS) or doms:
            break
        time.sleep(30)

    print("\nПроверка сайта снаружи:")
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools" / "check_site.py"),
            "https://kristinayars.ru",
        ]
    )


if __name__ == "__main__":
    main()
