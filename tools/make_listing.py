#!/usr/bin/env python3
"""Подготовка материалов для карточек организации (Яндекс.Карты, 2ГИС).

    python3 tools/make_listing.py

Делает:
  1. выбирает 10 фото из разных категорий и копирует их в listing/;
  2. готовит listing/card-data.txt — все поля карточки, готовые к вставке;
  3. пишет listing/photo-list.txt — список фото с подписями.
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_data import CATS, COLORS, build_products, load_items  # noqa: E402

OUT = ROOT / "listing"

# по одной модели из каждой категории + обложка
WANT_CATS = ["suits", "hoodies", "pants", "classic", "outer", "tees", "acc"]


def main():
    products = build_products(load_items())
    OUT.mkdir(exist_ok=True)

    picked = []
    for cat in WANT_CATS:
        items = [p for p in products if p["cat"] == cat and p["photos"]]
        if not items:
            continue
        # витринные модели: самая большая цена и самая частая модель категории
        items.sort(key=lambda p: -p["price"])
        seen_names, chosen = set(), []
        for p in items:
            key = p["name"]
            if key in seen_names:
                continue
            seen_names.add(key)
            chosen.append(p)
            if len(chosen) == 2:
                break
        picked += chosen

    cover = ROOT / "images" / "cover.jpg"
    if cover.exists():
        shutil.copy2(cover, OUT / "01-oblozhka.jpg")
        picked.insert(
            0,
            {
                "name": "Обложка бренда",
                "photos": ["images/cover.jpg"],
                "cat": "Обложка",
                "price": 0,
                "colors": ["grey"],
                "id": 0,
                "url": "",
            },
        )

    lines, photo_lines = [], []
    for i, p in enumerate(picked, 1):
        src = ROOT / p["photos"][0]
        if not src.exists():
            continue
        fname = f"{i:02d}-{p['cat']}.jpg"
        shutil.copy2(src, OUT / fname)
        color = COLORS.get(p["colors"][0], {}).get("name", "").lower()
        caption = f"{p['name']}" + (f" ({color})" if color else "")
        photo_lines.append(f"{fname} — {caption}")
        lines.append(f"{fname} — {caption}")

    import re

    src = (ROOT / "js" / "brand.js").read_text(encoding="utf-8")

    def field(name):
        m = re.search(r'\b' + name + r':\s*"([^"]+)"', src)
        return m.group(1) if m else ""

    brand = {k: field(k) for k in
             ("phone", "email", "vk", "tg", "bot", "market", "address")}
    data = f"""ДАННЫЕ ДЛЯ КАРТОЧКИ ОРГАНИЗАЦИИ
(Яндекс.Карты / 2ГИС / Google Business)

═══ ВАРИАНТ 1. САМОЗАНЯТЫЙ (юрлицо не нужно) ═══
При создании карточки в Яндекс.Картах выберите «Я — самозанятый».
Название:          [Ваши Фамилия Имя Отчество]  ← именно так, как в паспорте
                    Название точки/бренда:  KRISTINAYARS
                    (бренд пишем в это поле и в описание — поставить
                     «KRISTINAYARS» вместо ФИО нельзя)
ИНН:               [12 цифр вашего ИНН самозанятого]
Адрес:             Санкт-Петербург, пос. Парголово, ул. Тихоокеанская, д. 1 к. 2
                    (указать как адрес самовывоза; если требуют адрес
                     юридический/фактический — уточните у поддержки)
Телефон:           {brand['phone']}
Сайт:              https://www.kristinayars.ru
Почта:             {brand['email']}
VK:                {brand['vk']}
Telegram:          {brand['tg']}
Часы работы:       [УТОЧНИТЬ] — например, пн–сб 11:00–19:00, вс по записи
Категории:         Ателье, Одежда, Спортпитание
Фото:              10–14 штук из папки listing/ (первой — обложку)

Описание:
KRISTINAYARS — авторский пошив одежды в Санкт-Петербурге с 2018 года.
Спортивные костюмы, худи и свитшоты, штаны, верхняя одежда и классика
из футера, хлопка, шерпы и шерсти. Размеры 38–58, рост 152–190 см.
Шьём по индивидуальным меркам: пришлите обхваты — сшием по вашим меркам.
Изготовление 2–3 дня, доставка по России, самовывоз в Парголово.

═══ ВАРИАНТ 2. ЕСЛИ ОФОРМИТЕ ИП ═══
Название:          ИП [Фамилия Имя Отчество] KRISTINAYARS
                    (или просто KRISTINAYARS — ��ажно, чтобы совпадало
                     с данными в ЕГРЮЛ/ЕГРИП)
ОГРНИП:            [после регистрации]
ИНН:               [12 цифр]
Остальные поля — как в варианте 1.

═══ ВАРИАНТ 1 (поля) ═══
Название:          KRISTINAYARS
Адрес:             Санкт-Петербург, пос. Парголово, ул. Тихоокеанская, д. 1 к. 2
Телефон:           {brand["phone"]}
Почта:             {brand["email"]}
Сайт:              https://www.kristinayars.ru
VK:                {brand["vk"]}
Telegram:          {brand["tg"]}
Бот заказов:       {brand["bot"]}

Категории (Яндекс): Одежда / Ателье / Спортпитание
Категории (2ГИС):   Одежда / Ателье
Google:             Apparel / Fashion store

Режим работы:       [УТОЧНИТЬ] — например, пн–сб 11:00–19:00, вс по записи
Услуги:             Пошив одежды по индивидуальным меркам
                    Спортивные костюмы, худи и свитшоты, штаны
                    Верхняя одежда, жакеты, брюки и юбки
                    Готовые модели из футера 3-нитки

Описание (для карточки, ~500–1000 знаков):
KRISTINAYARS — авторский пошив одежды в Санкт-Петербурге с 2018 года.
Спортивные костюмы, худи и свитшоты, штаны, верхняя одежда и классика
из футера, хлопка, шерпы и шерсти. Размеры 38–58, рост 152–190 см.
Шьём по индивидуальным меркам: пришлите обхваты — сшием по вашим меркам.
Изготовление 2–3 дня, доставка по России, самовывоз в Парголово.

ФОТО (10 штук, загрузить в карточку):
{chr(10).join(lines)}

Совет: первые 3 фото — самые продающие модели, обложку ставить первой.
"""

    (OUT / "card-data.txt").write_text(data, encoding="utf-8")
    (OUT / "photo-list.txt").write_text("\n".join(photo_lines), encoding="utf-8")

    print(f"Материалы для карточки: {OUT.relative_to(ROOT)}/")
    print(f"  фото: {len(picked)} (в listing/)")
    print("  поля карточки: listing/card-data.txt")
    print("  список фото: listing/photo-list.txt")


if __name__ == "__main__":
    main()
