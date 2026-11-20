#!/usr/bin/env python3
"""Оповещает IndexNow только об изменённых URL сайта.

Состояние предыдущей отправки хранится в data/.indexnow-sent.json.
Вызывается автоматически после деплоя (deploy_cloudflare.sh, deploy_mirror.sh).

    python3 tools/indexnow_changed.py
"""

import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from indexnow import API, ROOT, UA, get_key, site_url  # noqa: E402

STATE = ROOT / "data" / ".indexnow-sent.json"


def local_file(url, host):
    rel = url.replace(host, "").strip("/")
    if not rel:
        return ROOT / "index.html"
    candidates = [ROOT / rel, ROOT / (rel + ".html"), ROOT / rel / "index.html"]
    for p in candidates:
        if p.is_file():
            return p
    return None


def digest(path):
    if path is None:
        return "missing"
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sitemap_urls():
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    return re.findall(r"<loc>(.*?)</loc>", sm)


def main():
    host = site_url()
    key = get_key()
    current = {}
    changed = []
    for url in sitemap_urls():
        current[url] = digest(local_file(url, host))
    if STATE.exists():
        try:
            previous = json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            previous = {}
    else:
        # первый запуск: отправляем все адреса один раз
        previous = {}

    changed = [u for u, h in current.items() if previous.get(u) != h]
    if not changed:
        print("IndexNow: изменений нет")
        return

    payload = {
        "host": host.replace("https://", "").replace("http://", ""),
        "key": key,
        "keyLocation": f"{host}/{key}.txt",
        "urlList": changed,
    }
    req = urllib.request.Request(
        API,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: отправлено {len(changed)} URL, ответ {r.status}")
            STATE.write_text(
                json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8"
            )
    except Exception as exc:
        print(f"IndexNow: не удалось отправить: {exc}")


if __name__ == "__main__":
    main()
