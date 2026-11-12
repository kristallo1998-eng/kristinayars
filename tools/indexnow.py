#!/usr/bin/env python3
"""Отправка URL в IndexNow (бесплатно, без регистрации).

    python3 tools/indexnow.py              # все URL из sitemap.xml
    python3 tools/indexnow.py --new        # только главная и новые страницы

IndexNow — открытый протокол мгновенного оповещения поисковиков об изменениях
сайта. Поддерживают Bing, Яндекс, Seznam и другие поисковики.

Ключ хранится в tools/.indexnow-key, а его публичная копия <ключ>.txt
кладётся в корень сайта — она должна быть доступна по HTTPS.
"""

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY_FILE = ROOT / "tools" / ".indexnow-key"
API = "https://api.indexnow.org/indexnow"
UA = "KRISTINAYARS-site/1.0"


def site_url():
    src = (ROOT / "js" / "brand.js").read_text(encoding="utf-8")
    m = re.search(r'const SITE = \{.*?url:\s*"([^"]+)"', src, re.S)
    return (m.group(1) if m else "https://kristinayars.ru").rstrip("/")


def get_key():
    if KEY_FILE.exists():
        return KEY_FILE.read_text(encoding="utf-8").strip()
    import secrets

    key = secrets.token_hex(16)
    KEY_FILE.write_text(key + "\n", encoding="utf-8")
    (ROOT / f"{key}.txt").write_text(key + "\n", encoding="utf-8")
    print(f"Создан ключ IndexNow: {key}")
    print(f"Файл для публикации: {key}.txt (в корне сайта)")
    return key


def urls_from_sitemap():
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    return re.findall(r"<loc>(.*?)</loc>", sm)


def main():
    host = site_url()
    key = get_key()
    urls = urls_from_sitemap()
    if "--new" in sys.argv:
        urls = [f"{host}/"] + [u for u in urls if "/category/" in u or "faq" in u]

    payload = {
        "host": host.replace("https://", "").replace("http://", ""),
        "key": key,
        "keyLocation": f"{host}/{key}.txt",
        "urlList": urls,
    }
    req = urllib.request.Request(
        API,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"Отправлено URL: {len(urls)}, ответ {r.status} {r.reason}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        print(f"Ошибка {e.code}: {body}")
        if e.code in (400, 403, 422):
            print("Проверьте, что файл %s.txt доступен по адресу %s/%s.txt"
                  % (key, host, key))
            print("Частая причина: по http файл отдаёт 301 на https, а IndexNow")
            print("не всегда следует за редиректом. На индексацию это не влияет —")
            print("карта сайта всё равно отправляется через вебмастера.")
    except Exception as exc:
        print(f"Не удалось отправить: {exc}")


if __name__ == "__main__":
    main()
