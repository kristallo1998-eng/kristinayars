#!/usr/bin/env python3
"""Верификация сайта в Google Search Console / Bing Webmaster Tools через DNS.

Google и Bing подтверждают права на домен TXT-записью в DNS. Так как домен
на Cloudflare, запись добавляется через API — без доступа к панели хостинга.

Пример (Google):
    python3 tools/verify_dns.py google google1234567890abcdef
    python3 tools/verify_dns.py bing msft=XXXXXXXX

Затем отправляет sitemap в IndexNow, чтобы адреса быстрее переобходлись.
"""

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CF_TOKEN = (ROOT / "tools" / ".cf-token").read_text(encoding="utf-8").strip()
ACCOUNT = "9be165416be24b63bfa90014de17efa2"
ZONE = "001b7aa1d8950be32ec1134159790e8f"

HOSTS = {
    "google": ("google-site-verification", "google{code}"),
    "bing": ("msft", "msft={code}"),
    "yandex": ("yandex-verification", "yandex-verification={code}"),
}


def api(path, method="GET", payload=None):
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4{path}",
        data=json.dumps(payload).encode() if payload else None,
        method=method,
        headers={
            "Authorization": f"Bearer {CF_TOKEN}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    kind, code = sys.argv[1].lower(), sys.argv[2]
    if kind not in HOSTS:
        print("Неизвестный сервис. Доступны: " + ", ".join(HOSTS))
        sys.exit(1)
    name, template = HOSTS[kind]
    value = template.format(code=code) if "{code}" in template else template

    zone = api(f"/zones/{ZONE}")
    dns = zone["result"]["name_servers"][0]
    print(f"Домен: {zone['result']['name']} (NS: {dns})")

    # удалить прежнюю запись с таким именем, если была
    existing = api(f"/zones/{ZONE}/dns_records?type=TXT&name={name}")
    for rec in existing.get("result", []):
        print("Удаляю прежнюю запись:", rec["id"], rec["content"][:40])
        api(f"/zones/{ZONE}/dns_records/{rec['id']}", "DELETE")

    res = api(
        f"/zones/{ZONE}/dns_records",
        "POST",
        {
            "type": "TXT",
            "name": name,
            "content": value,
            "ttl": 3600,
            "comment": f"Верификация {kind} Search Console",
        },
    )
    if res.get("success"):
        print("✅ TXT-запись добавлена:", name, "=", value)
        print("   Проверка может занять от нескольких минут до суток.")
        print("   После подтверждения нажмите «Отправить карту сайта» →")
        print("   https://www.kristinayars.ru/sitemap.xml")
    else:
        print("❌ Ошибка:", res.get("errors"))


if __name__ == "__main__":
    main()
