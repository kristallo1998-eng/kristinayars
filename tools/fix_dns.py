#!/usr/bin/env python3
"""Замена A-записей на CNAME → Pages-проект (нужно для Cloudflare Pages).

    python3 tools/fix_dns.py

Что делает:
  1. удаляет A/AAAA-записи kristinayars.ru и www.kristinayars.ru в зоне;
  2. создаёт CNAME на kristinayars.pages.dev (proxied).

Требуется токен с правом Zone → DNS → Edit.
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT / "tools" / ".cf-token"
API = "https://api.cloudflare.com/client/v4"
PROJECT = "kristinayars.pages.dev"
HOSTS = ["kristinayars.ru", "www.kristinayars.ru"]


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


def main():
    if not token():
        sys.exit("Нет токена (tools/.cf-token)")

    z = api("/zones?name=kristinayars.ru")
    zones = z.get("result") or []
    if not zones:
        print("Зона не найдена:", z.get("errors"))
        sys.exit(1)
    zid = zones[0]["id"]
    print(f"Зона: {zones[0]['name']} ({zid})")

    recs = api(f"/zones/{zid}/dns_records")
    if not recs.get("success"):
        print("Нет доступа к DNS-записям:", recs.get("errors"))
        print("Добавьте в токен право Zone → DNS → Edit и повторите.")
        sys.exit(1)

    for r in recs["result"]:
        if r["name"] in HOSTS and r["type"] in ("A", "AAAA"):
            d = api(f"/zones/{zid}/dns_records/{r['id']}", method="DELETE")
            print(
                f"  удалено {r['type']} {r['name']} → {r['content']}: "
                f"{'ок' if d.get('success') else d.get('errors')}"
            )

    for host in HOSTS:
        existing = [
            r
            for r in api(f"/zones/{zid}/dns_records").get("result", [])
            if r["name"] == host and r["type"] == "CNAME"
        ]
        for r in existing:
            api(f"/zones/{zid}/dns_records/{r['id']}", method="DELETE")
        c = api(
            f"/zones/{zid}/dns_records",
            method="POST",
            body={
                "type": "CNAME",
                "name": host,
                "content": PROJECT,
                "ttl": 1,
                "proxied": True,
            },
        )
        print(
            f"  CNAME {host} → {PROJECT}: "
            f"{'ок' if c.get('success') else c.get('errors')}"
        )

    print("\nГотово. Сертификат выпустится в течение минуты.")


if __name__ == "__main__":
    main()
