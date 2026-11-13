#!/usr/bin/env python3
"""Заполнение шаблона Pinterest для массового импорта пинов.

    python3 tools/pinterest_fill.py шаблон_pinterest.csv [результат.csv]

Берёт шаблон, скачанный из Pinterest (кнопка «Скачать шаблон» рядом с загрузкой
CSV), и заполняет его данными каталога: название, описание, доска, ссылка на
страницу товара, ссылка на картинку, дата публикации и ключевые слова.

Работает с любыми названиями колонок: Title/Название, Description/Описание,
Board/Доска, Link/Ссылка, Media URL/Image URL/URL медиа/Ссылка на изображение,
Publish Date/Дата публикации, Keywords/Ключевые слова, Alt text.
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_data import CATS, COLORS, build_products, load_items  # noqa: E402

SITE = "https://www.kristinayars.ru"

KEYWORDS = {
    "suits": "спортивный костюм, костюм из футера, одежда спортивная, комплект",
    "hoodies": "худи, свитшот, оверсайз, одежда из футера",
    "pants": "спортивные штаны, штаны из футера, джоггеры",
    "outer": "куртка, верхняя одежда, шерпа, одежда демисезонная",
    "classic": "жакет, брюки, юбка, одежда классическая",
    "tees": "футболка, футболка хлопок, базовая одежда",
    "acc": "галстук, бабочка, аксессуары",
}

# какие колонки шаблона чем заполняем
FIELDS = {
    "title": ("title", "название", "заголовок", "pin title"),
    "description": ("description", "описание", "desc"),
    "board": ("pinterest board", "board", "доска", "board name", "название доски"),
    "link": ("link", "ссылка", "url", "destination", "ссылка на сайт"),
    "media": ("media url", "image url", "media", "image", "url медиа",
              "url-адрес медиафайла", "ссылка на медиафайл", "ссылка на изображение",
              "изображение", "фото", "image link"),
    "thumbnail": ("thumbnail", "миниатюра", "thumbnail url", "обложка"),
    "date": ("publish date", "дата публикации", "date", "publish"),
    "keywords": ("keywords", "ключевые слова", "tags", "теги"),
    "alt": ("alt text", "alt", "alt-текст", "описание изображения"),
}


def money(n):
    return f"{int(n):,}".replace(",", " ") + " ₽"


def match_column(header):
    h = (header or "").strip().lower().lstrip("﻿")
    for key, names in FIELDS.items():
        if h in names:
            return key
    for key, names in FIELDS.items():
        if any(n in h for n in names):
            return key
    return None


def main():
    if len(sys.argv) < 2:
        sys.exit("Использование: python3 tools/pinterest_fill.py шаблон.csv [результат.csv]")
    template = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "listing" / "pinterest-bulk.csv"

    with open(template, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        sys.exit("Пустой шаблон")
    header = rows[0]
    mapping = {match_column(h): i for i, h in enumerate(header)}
    print("Заголовки шаблона:", header)
    print("Распознано:", {k: v for k, v in mapping.items()})

    products = build_products(load_items())
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for p in products:
            if not p["photos"]:
                continue
            color = COLORS.get(p["colors"][0], {}).get("name", "").lower()
            title = f"{p['name']}" + (f" — {color}" if color else "")
            desc = (f"{CATS[p['cat']]} из футера 3-нитки. {money(p['price'])}. "
                    f"Размеры 38–58, рост 152–190 см. Пошив по индивидуальным меркам. "
                    f"Ателье в Санкт-Петербурге, доставка по России.")
            row = [""] * len(header)
            values = {
                "title": title,
                "description": desc,
                "board": "KRISTINAYARS — " + CATS[p["cat"]],
                "link": f"{SITE}/product/{p['id']}",
                "media": f"{SITE}/{p['photos'][0]}",
                "date": "",
                "keywords": KEYWORDS.get(p["cat"], "одежда, ателье"),
                "alt": f"{title} — {CATS[p['cat']]} KRISTINAYARS",
                "thumbnail": "",
            }
            for key, idx in mapping.items():
                row[idx] = values.get(key, "")
            w.writerow(row)
    print(f"Готово: {len(products)} пинов → {out}")
    print("Проверьте, что доски из колонки «Board» созданы в Pinterest.")


if __name__ == "__main__":
    main()
