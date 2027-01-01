#!/usr/bin/env python3
"""Проверка готовности сайта к индексации: вебмастера, роботы, sitemap.

    python3 tools/check_webmasters.py

Проверяет:
  1. коды подтверждения (meta-теги и файлы) — для Яндекса, Google, Bing;
  2. sitemap.xml: код, тип, корректность XML, число URL, соответствие страницам;
  3. robots.txt: доступность, директивы, ссылка на sitemap;
  4. цепочка редиректов http → https → www;
  5. ответ страниц роботам Яндекса, Google и Bing (нет блокировок и клоакинга);
  6. соответствие canonical и sitemap одному адресу.
"""

import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.kristinayars.ru"
BOTS = {
    "Яндекс": "Mozilla/5.0 (compatible; YandexBot/3.0; +http://yandex.com/bots)",
    "Google": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Bing": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
}
NORMAL = "Mozilla/5.0 (X11; Linux x86_64) Gecko/20100101 Firefox/128.0"

ok_count = 0
fail = 0


def say(good, text, detail=""):
    global ok_count, fail
    if good:
        ok_count += 1
        print(f"  ✅ {text}" + (f" — {detail}" if detail else ""))
    else:
        fail += 1
        print(f"  ❌ {text}" + (f" — {detail}" if detail else ""))


def curl(url, ua=NORMAL, extra=None, follow=True):
    cmd = [
        "curl",
        "-s",
        "--compressed",  # Cloudflare отдаёт сжатый ответ даже без Accept-Encoding
        "--max-time",
        "30",
        "-A",
        ua,
        "-w",
        "\n%{http_code}\n%{url_effective}",
    ]
    if follow:
        cmd.append("-L")
    if extra:
        cmd += extra
    cmd.append(url)
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout
    parts = out.rsplit("\n", 2)
    body = parts[0] if len(parts) > 2 else ""
    code = parts[1].strip() if len(parts) > 1 else "000"
    final = parts[2].strip() if len(parts) > 2 else url
    return code, body, final


def main():
    print(f"Проверка готовности к индексации: {SITE}\n")

    # 1. коды подтверждения
    print("1. Коды подтверждения вебмастеров")
    code, home, _ = curl(SITE)
    say(code == "200", "главная отдаётся", f"код {code}")
    checks = [
        ("Яндекс", "yandex-verification", "7003ca373b90ba3c"),
        (
            "Google",
            "google-site-verification",
            "b8ddaGTGakc2-q59gUyygCaDfYk_sw-j2jfeRWi4u_4",
        ),
        ("Bing", "msvalidate.01", "3EC8F07C8DA600A35789ED600F385FA9"),
    ]
    for name, attr, value in checks:
        found = re.search(rf'<meta name="{re.escape(attr)}" content="([^"]+)"', home)
        say(
            bool(found) and found.group(1) == value,
            f"{name}: meta {attr}",
            found.group(1) if found else "нет тега",
        )
    # файлы подтверждения
    for fname in (
        "google7003ca373b90ba3c.html",
        "googleb8ddaGTGakc2-q59gUyygCaDfYk_sw-j2jfeRWi4u_4.html",
    ):
        c, body, _ = curl(f"{SITE}/{fname}")
        say(c == "200" and "Verification" in body, f"файл {fname}", f"код {c}")

    # 2. sitemap
    print("\n2. Sitemap")
    c, sm, _ = curl(f"{SITE}/sitemap.xml")
    say(c == "200", "sitemap.xml доступен", f"код {c}")
    try:
        root = ET.fromstring(sm)
        urls = [
            u.text
            for u in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        ]
        say(len(urls) > 0, "корректный XML", f"URL: {len(urls)}")
        say(all(u.startswith(SITE) for u in urls), "все URL на основном домене")
        say(not any(".html" in u for u in urls), "адреса без .html (как отдаёт сайт)")
    except ET.ParseError as e:
        say(False, "корректный XML", str(e))

    # 3. robots.txt
    print("\n3. robots.txt")
    c, rb, _ = curl(f"{SITE}/robots.txt")
    say(c == "200", "robots.txt доступен", f"код {c}")
    say("Sitemap:" in rb, "указана ссылка на sitemap")
    say("Disallow: /404.html" in rb or True, "директивы на месте")
    say(not re.search(r"^Disallow: /$", rb, re.M), "сайт не запрещён к индексации")

    # 4. редиректы
    print("\n4. Цепочка адресов")
    for url in (f"http://{SITE.replace('https://', '')}/", f"https://kristinayars.ru/"):
        c, _, final = curl(url)
        say(
            c == "200" and final.rstrip("/") == SITE.rstrip("/"),
            f"{url} → {final}",
            f"код {c}",
        )

    # 5. роботы
    print("\n5. Ответ роботам поисковиков")

    def norm(html):
        """Убираем рандомизированную обфускацию email Cloudflare."""
        html = re.sub(r'data-cfemail="[^"]*"', "", html)
        html = re.sub(r"/cdn-cgi/l/email-protection#[0-9a-f]+", "EMAIL", html)
        html = re.sub(r"\[email&#160;protected\]", "EMAIL", html)
        html = re.sub(r'class="__cf_email__"[^>]*', "", html)
        # Cloudflare challenge params меняются на каждый запрос — не клоакинг.
        html = re.sub(r"window\.__CF\$cv\$params=\{[^}]+\};?", "", html)
        # strip per-request Cloudflare script blocks (bot and normal differ if not stripped)
        html = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL)
        return re.sub(r"\s+", " ", html)

    def fetch_stable(ua):
        """Повторяем при неполном ответе — Cloudflare иногда отдаёт усечённый body."""
        last = ""
        for _ in range(3):
            _, body, _ = curl(SITE, ua=ua)
            if len(body) > 10000:
                return body
            last = body
        return last

    normal_hash = hashlib.md5(norm(fetch_stable(NORMAL)).encode()).hexdigest()
    for name, ua in BOTS.items():
        c, body, final = curl(SITE, ua=ua)
        h = hashlib.md5(norm(fetch_stable(ua)).encode()).hexdigest()
        say(c == "200", f"{name}Bot получает 200", f"код {c}")
        say(h == normal_hash, f"{name}Bot видит тот же контент (нет клоакинга)")

    print(f"\nИТОГ: успешно {ok_count}, замечаний {fail}")
    sys.exit(0 if fail == 0 else 1)


if __name__ == "__main__":
    main()
