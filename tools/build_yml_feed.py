#!/usr/bin/env python3
"""Товарный фид Яндекс.Товаров (YML, Yandex Market Language).

    python3 tools/build_yml_feed.py

На выходе:
    yml-feed.xml — фид по всем товарам каталога для Яндекс.Товаров
                   («Добавить магазин → Файл по ссылке»).
"""

import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_data import CATS, COLORS, ROOT, build_products, load_items  # noqa: E402

SITE_URL = "https://www.kristinayars.ru"
BRAND = "KRISTINAYARS"
FEED = ROOT / "yml-feed.xml"

# id категории → название для Яндекс.Товаров (ID должны быть числовыми)
CATEGORY_NAMES = {
    "suits": "Спортивные костюмы",
    "hoodies": "Худи и свитшоты",
    "pants": "Спортивные штаны",
    "outer": "Верхняя одежда",
    "classic": "Классическая одежда",
    "tees": "Футболки",
    "acc": "Аксессуары",
    "tops": "Топы",
    "panties": "Трусы",
    "lacc": "Аксессуары нижнего белья",
    "interior": "Интерьер · Игрушки",
}
# Числовые ID для Yandex (категория должна быть целым положительным числом)
CATEGORY_IDS = {slug: str(i + 1) for i, slug in enumerate(CATEGORY_NAMES.keys())}


def clean_description(desc: str, name: str) -> str:
    text = re.sub(r"\s+", " ", (desc or "").replace("Информация о товаре", "")).strip()
    return (text or name)[:3000]


def build():
    products = build_products(load_items())
    now = datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d %H:%M")

    root = ET.Element("yml_catalog", {"date": now})
    shop = ET.SubElement(root, "shop")

    for tag, value in (
        ("name", BRAND),
        ("company", "Черняк Кристина Олеговна, самозанятый (НПД)"),
        ("url", SITE_URL),
    ):
        ET.SubElement(shop, tag).text = value

    currencies = ET.SubElement(shop, "currencies")
    ET.SubElement(currencies, "currency", {"id": "RUB", "rate": "1"})

    categories = ET.SubElement(shop, "categories")
    for cat_slug, name in CATEGORY_NAMES.items():
        ET.SubElement(categories, "category", {"id": CATEGORY_IDS[cat_slug]}).text = name

    # Бесплатная доставка по России: 500 ₽, самовывоз — 0 ₽
    deliveries = ET.SubElement(shop, "delivery-options")
    ET.SubElement(
        deliveries,
        "option",
        {"cost": "500", "days": "2", "order-before": "18"},
    )

    offers = ET.SubElement(shop, "offers")
    count = 0
    for p in products:
        photos = [
            ph.split("?")[0] for ph in p["photos"] if not ph.startswith("images/size-")
        ]
        if not photos:
            continue

        offer = ET.SubElement(
            offers,
            "offer",
            {"id": str(p["id"]), "available": "true"},
        )
        ET.SubElement(offer, "url").text = f"{SITE_URL}/product/{p['id']}"
        ET.SubElement(offer, "price").text = str(int(p["price"]))
        ET.SubElement(offer, "currencyId").text = "RUB"
        ET.SubElement(offer, "categoryId").text = CATEGORY_IDS.get(p["cat"], "1")
        for ph in photos[:10]:
            ET.SubElement(offer, "picture").text = f"{SITE_URL}/{ph}"
        ET.SubElement(offer, "name").text = p["name"]
        ET.SubElement(offer, "vendor").text = BRAND
        ET.SubElement(offer, "description").text = clean_description(
            p["desc"], p["name"]
        )
        ET.SubElement(offer, "delivery").text = "true"
        ET.SubElement(offer, "adult").text = "false"
        count += 1

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(FEED, encoding="utf-8", xml_declaration=True)
    print(f"yml-feed.xml: {count} товаров, {FEED.stat().st_size // 1024} КБ")


if __name__ == "__main__":
    build()
