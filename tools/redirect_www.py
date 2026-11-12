#!/usr/bin/env python3
"""Редирект www.kristinayars.ru → kristinayars.ru (301) через API Cloudflare.

    python3 tools/redirect_www.py

Нужен токен с правом Zone → Zone Settings → Edit (или Rulesets).
Основной адрес задан в js/brand.js (SITE.url) — он же в canonical и sitemap.
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT / "tools" / ".cf-token"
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


def main():
    if not token():
        sys.exit("Нет токена")

    src = (ROOT / "js" / "brand.js").read_text(encoding="utf-8")
    import re

    m = re.search(r'const SITE = \{.*?url:\s*"([^"]+)"', src, re.S)
    main_domain = (
        (m.group(1) if m else "https://kristinayars.ru")
        .replace("https://", "")
        .replace("http://", "")
        .rstrip("/")
    )
    www = "www." + main_domain

    # зона в Cloudflare может называться без www
    zone_name = main_domain[4:] if main_domain.startswith("www.") else main_domain
    z = api("/zones?name=" + zone_name)
    zones = z.get("result") or []
    if not zones:
        print("Зона не найдена:", zone_name, z.get("errors"))
        sys.exit(1)
    zid = zones[0]["id"]

    # список существующих правил
    rules = api(f"/zones/{zid}/rulesets")
    if not rules.get("success"):
        print("Нет доступа к правилам:", rules.get("errors"))
        print("Нужно право в токене: Zone → Transform Rules → Edit")
        print("(оно нужно для правил редиректа Cloudflare)")
        sys.exit(1)

    for rs in rules["result"]:
        for r in rs.get("rules", []):
            if (
                r.get("action_parameters", {})
                .get("from", {})
                .get("value", {})
                .get("host")
                == www
            ):
                print("Правило уже есть:", r.get("id"))
                return

    body = {
        "name": f"www → {main_domain} (301)",
        "kind": "zone",
        "phase": "http_request_dynamic_redirect",
        "rules": [
            {
                "action": "redirect",
                "action_parameters": {
                    "from": {"value": {"host": www}},
                    "to": {"value": {"host": main_domain, "status_code": 301}},
                },
                "expression": f'(http.host eq "{www}")',
                "description": "Основной адрес сайта — без www",
            }
        ],
    }
    body["phase"] = "http_request_dynamic_redirect"
    r = api(f"/zones/{zid}/rulesets/phases/http_request_dynamic_redirect/entrypoint",
            method="POST", body=body)
    if not r.get("success"):
        r = api(f"/zones/{zid}/rulesets", method="POST", body=body)
    if r.get("success"):
        print(f"Правило создано: {www} → {main_domain} (301)")
    else:
        print("Ошибка:", r.get("errors"))


if __name__ == "__main__":
    main()
