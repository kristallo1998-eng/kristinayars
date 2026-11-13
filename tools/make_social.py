#!/usr/bin/env python3
"""Материалы для соцсетей и площадок: пины, посты, объявления.

    python3 tools/make_social.py

Создаёт в папке listing/:
  pinterest-pins.csv — по одному пину на каждую модель (Pinterest)
  dzen-posts.md      — готовые посты для Яндекс.Дзена (по темам блога)
  avito.txt          — черновики объявлений для Авито
  rss-url.txt        — адрес RSS-ленты для подключения к Дзену
"""

import csv
import json
from collections import Counter
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_data import CATS, COLORS, build_products, load_items  # noqa: E402

OUT = ROOT / "listing"
SITE = "https://www.kristinayars.ru"


def money(n):
    return f"{int(n):,}".replace(",", " ") + " ₽"


def main():
    products = build_products(load_items())
    OUT.mkdir(exist_ok=True)

    # ---------- Pinterest: по пин на каждую модель
    # Заголовки — ровно как требует Pinterest (см. справку):
    # Title, Media URL, Pinterest board, Thumbnail, Description, Link,
    # Publish date, Keywords.  Доски создаются автоматически при импорте.
    FABRIC = {
        "suits": "Спортивные костюмы из футера 3-нитки",
        "hoodies": "Худи и свитшоты из футера 3-нитки",
        "pants": "Спортивные штаны из футера 3-нитки",
        "tees": "Футболки из хлопка 95%",
        "outer": "Верхняя одежда: шерпа, флис и синтепон",
        "classic": "Классика: жакеты, брюки и юбки из шерсти и шёлка",
        "acc": "Галстуки-бабочки из хлопка",
    }
    KEYWORDS = {
        "suits": "спортивный костюм, костюм из футера, одежда спортивная, комплект",
        "hoodies": "худи, свитшот, оверсайз, одежда из футера",
        "pants": "спортивные штаны, штаны из футера, джоггеры",
        "outer": "куртка, верхняя одежда, шерпа, одежда демисезонная",
        "classic": "жакет, брюки, юбка, одежда классическая",
        "tees": "футболка, футболка хлопок, базовая одежда",
        "acc": "галстук, бабочка, аксессуары",
    }
    with open(OUT / "pinterest-bulk.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Title", "Media URL", "Pinterest board", "Thumbnail",
                    "Description", "Link", "Publish date", "Keywords"])
        # названия должны быть уникальны — Pinterest отклоняет дубли
        used = Counter()
        for p in products:
            if not p["photos"]:
                continue
            color = COLORS.get(p["colors"][0], {}).get("name", "").lower()
            title = (f"{p['name']}" + (f" — {color}" if color else ""))[:100]
            used[title] += 1
            if used[title] > 1:
                title = f"{title}, {money(p['price'])}"[:100]
                used[title] += 1
            if used[title] > 1:
                title = f"{title}, арт. {p['id']}"[:100]
            desc = (f"{FABRIC.get(p['cat'], CATS[p['cat']] + ' из футера 3-нитки')}. "
                    f"{money(p['price'])}. Размеры 38–58, рост 152–190 см. "
                    f"Пошив по индивидуальным меркам. Ателье в Санкт-Петербурге, "
                    f"доставка по России.")[:500]
            w.writerow([
                title,
                f"{SITE}/{p['photos'][0]}",
                "KRISTINAYARS — " + CATS[p["cat"]],
                "",
                desc,
                f"{SITE}/product/{p['id']}",
                "",
                KEYWORDS.get(p["cat"], "одежда, ателье"),
            ])
    print(f"Pinterest: {len(products)} пинов → listing/pinterest-bulk.csv")
    # версия с «;» — чтобы правильно открывалась в Excel (русская локаль)
    with open(OUT / "pinterest-bulk-excel.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Title", "Media URL", "Pinterest board", "Thumbnail",
                    "Description", "Link", "Publish date", "Keywords"])
        with open(OUT / "pinterest-bulk.csv", encoding="utf-8-sig") as src:
            for row in csv.DictReader(src):
                w.writerow([row[k] for k in ["Title", "Media URL", "Pinterest board",
                                             "Thumbnail", "Description", "Link",
                                             "Publish date", "Keywords"]])

    # ---------- Дзен: посты по темам блога
    articles = json.loads(
        (ROOT / "data" / "articles.json").read_text(encoding="utf-8")
    )["articles"]
    posts = []
    for a in articles:
        first = next((b["x"] for b in a["body"] if b.get("t") == "p"), "")
        posts.append(f"""### {a["title"]}

{first}

{a["description"]}

Читать полностью: {SITE}/blog/{a["slug"]}

_(Картинка для поста: {SITE}/images/cover.jpg — или фото модели из каталога)_

---""")
    (OUT / "dzen-posts.md").write_text(
        "# Посты для Яндекс.Дзена\n\n"
        "Публикуйте в канале Дзена. RSS-лента подключается в настройках канала\n"
        "(«Дзен → Создать канал → RSS-лента») — посты будут подтягиваться сами.\n\n"
        + "\n".join(posts),
        encoding="utf-8",
    )
    print(f"Дзен: {len(posts)} постов → listing/dzen-posts.md")

    # ---------- Авито: черновики объявлений
    avito = f"""ОБЪЯВЛЕНИЯ ДЛЯ АВИТО (до 5 на один аккаунт)

1) «Спортивный костюм из футера 3-нитки (костюм + свитшот)»
   Цена: 7 200–14 800 ₽ · Состояние: новое · Размер: 46 (подбирается по меркам)
   Описание: Спортивный костюм из футера 3-нитки (65% хлопок, 35% полиэстер).
   Свитшот оверсайз + штаны на резинке, манжеты из кашкорса, спущенная линия плеча.
   Размеры 38–58, рост 152–190 см. Шью по индивидуальным меркам (+2 000 ₽).
   Изготовление 2–3 дня, доставка СДЭК/Почта, самовывоз в Парголово (СПб).
   Сайт и все модели: {SITE}/

2) «Худи оверсайз из футера 3-нитки»
   Цена: 7 400–7 900 ₽ · Состояние: новое · Размер: подбирается по меркам
   Описание: Худи оверсайз из футера 3-нитки (65% хлопок, 35% полиэстер),
   спущенная линия плеча, капюшон, плотные манжеты. Размеры 38–58, рост 152–190 см.
   Пошив по индивидуальным меркам (+2 000 ₽). Доставка по России, самовывоз в СПб.
   Каталог: {SITE}/category/hoodies

3) «Спортивные штаны палаццо из футера»
   Цена: 6 400–7 600 ₽ · Состояние: новое · Размер: по меркам
   Описание: Штаны палаццо из мягкого футера 3-нитки, регулируемая резинка,
   прямой крой. Размеры 38–58, рост 152–190 см. Пошив по меркам (+2 000 ₽).
   Каталог: {SITE}/category/pants

4) «Свитшот из футера-пенье»
   Цена: 5 700–7 200 ₽ · Состояние: новое · Размер: по меркам
   Описание: Свитшот из футера-пенье, оверсайз, укороченный или с удлинённой спинкой,
   манжеты из кашкорса, пояс на резинке со шнурком. Размеры 38–58.
   Каталог: {SITE}/category/hoodies

5) «Индивидуальный пошив спортивного костюма по вашим меркам»
   Цена: от 9 200 ₽ · Состояние: новое · Размер: индивидуальный
   Описание: Спортивный костюм, сшитый по вашим меркам: пришлите обхват груди,
   талии и бёдер и рост — сшием по вашим меркам. Футер 3-нитка, срок 2–3 дня,
   доставка по России, самовывоз в Парголово (СПб). Условия и размеры: {SITE}/offer

Совет: в описании каждого объявления оставьте одну ссылку на сайт —
это даёт переходы и упоминания бренда в поиске.
"""
    (OUT / "avito.txt").write_text(avito, encoding="utf-8")
    print("Авито: 5 черновиков → listing/avito.txt")

    (OUT / "rss-url.txt").write_text(
        f"{SITE}/rss.xml\n\n"
        "Подключение в Дзене: «Создать канал» → тип «RSS-лента» → вставить адрес выше.\n"
        "Проверка: адрес должен открываться и показывать список статей.\n",
        encoding="utf-8",
    )
    print(f"RSS для Дзена: {SITE}/rss.xml → listing/rss-url.txt")


if __name__ == "__main__":
    main()
