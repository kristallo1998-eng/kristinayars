#!/usr/bin/env python3
"""Сбор опубликованных пинов Pinterest → привязка к товарам.

    python3 tools/pinterest_collect.py список_пинов.txt
    python3 tools/pinterest_collect.py --from-csv listing/pinterest-bulk.csv

Для каждой ссылки на пин открывает страницу пина, достаёт адрес товара
на kristinayars.ru и записывает соответствие в data/pinterest.json:

    {"14864083": "https://ru.pinterest.com/pin/1130473944006633915/", ...}

Дальше страница товара и модалка показывают кнопку «Смотреть в Pinterest».
"""

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "pinterest.json"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Gecko/20100101 Firefox/128.0"}
PIN_RE = re.compile(r"pinterest\.(?:com|ru)/pin/(\d+)")


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def product_id_from_html(html):
    """Ищем в разметке пина ссылку на страницу товара."""
    for m in re.finditer(r"https?://(?:www\.)?kristinayars\.ru/product/(\d+)", html):
        return m.group(1)
    for m in re.finditer(r"/product/(\d+)", html):
        return m.group(1)
    return None


def pin_urls_from_args(argv):
    urls = []
    for arg in argv:
        p = Path(arg)
        if p.exists():
            text = p.read_text(encoding="utf-8")
            urls += PIN_RE.findall(text)
        else:
            urls += PIN_RE.findall(arg)
    # из CSV: колонка Link не нужна, нужны пины — но если есть, берём всё подряд
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(
            "Использование: python3 tools/pinterest_collect.py файл_со_списком_пинов.txt"
        )
    ids = pin_urls_from_args(args)
    print(f"Найдено пин��в: {len(ids)}")

    data = {}
    if OUT.exists():
        data = json.loads(OUT.read_text(encoding="utf-8"))

    import time
    for n, pid in enumerate(ids, 1):
        url = f"https://ru.pinterest.com/pin/{pid}/"
        try:
            html = fetch(url)
            time.sleep(0.7)   # не нагружаем Pinterest
        except Exception as exc:
            print(f"  !! {pid}: {exc}")
            continue
        prod = product_id_from_html(html)
        if prod:
            # берём самый свежий пин: у Pinterest ID растёт со временем
            prev = data.get(prod)
            if prev is None or int(PIN_RE.search(prev).group(1)) < int(pid):
                data[prod] = url
            print(f"  [{n}/{len(ids)}] ✓ {url} → товар {prod}", flush=True)
        else:
            print(
                f"  ?? {url} — не нашёл ссылку на товар (пин может быть не опубликован)"
            )

    OUT.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\nЗаписано соответствий: {len(data)} → {OUT.relative_to(ROOT)}")
    print("Пересоберите сайт: python3 tools/build_all.py")


if __name__ == "__main__":
    main()
