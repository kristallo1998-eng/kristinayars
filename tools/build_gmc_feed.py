#!/usr/bin/env python3
"""Товарный фид Google Merchant Center (RSS 2.0 с namespace g:).

    python3 tools/build_gmc_feed.py

На выходе:
    gmc-feed.xml — фид по всем товарам каталога для GMC
                 («Товары → Фиды → загрузить файлом или по URL»).

Формат — по примеру Google (RSS 2.0, xmlns:g="http://base.google.com/ns/1.0"):
    g:id, g:title, g:description, g:link, g:image_link, g:condition,
    g:availability (in stock — готовые товары; preorder — товары шьются под заказ 2–3 дня),
    g:price («13300 RUB»), g:shipping (RU, 500 RUB), g:brand.
GTIN/MPN у изделий нет, поэтому g:identifier_exists = false.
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
FEED = ROOT / "gmc-feed.xml"

G_NS = "http://base.google.com/ns/1.0"
GPC = "Apparel & Accessories"
PRODUCT_TYPE = {
    "suits": "Одежда > Спортивные костюмы",
    "hoodies": "Одежда > Худи и свитшоты",
    "pants": "Одежда > Спортивные штаны",
    "outer": "Одежда > Верхняя одежда",
    "classic": "Одежда > Классика: жакеты, брюки, юбки",
    "tees": "Одежда > Футболки",
    "acc": "Аксессуары",
}
GENDER = {"f": "female", "m": "male"}
SIZES = [str(s) for s in range(38, 59, 2)]  # 38–58
SHIPPING_PRICE = "500 RUB"


def esc_limit(text: str, limit: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def clean_description(desc: str, name: str) -> str:
    """Описание товара: без служебных мусорных строк, до 5000 символов."""
    text = (desc or "").replace("Информация о товаре", "").strip()
    if not text:
        text = name
    return esc_limit(text, 5000)


def description_attrs(desc: str, p: dict, color: str | None) -> str:
    """Добавить в описание атрибуты, которые ищут в Google: цвет, узор, материал."""
    text = clean_description(desc, p["name"])
    if "\n\nХарактеристики:" in text or "\nХарактеристики:" in text:
        return text
    low = (p["name"] + " " + desc).lower()
    if "лампасам" in low:
        pattern = "с лампасами"
    elif "принт" in low:
        pattern = "с принтом"
    elif "горошек" in low:
        pattern = "в горошек"
    elif "рюш" in low:
        pattern = "с рюшами"
    else:
        pattern = "однотонный"
    # Состав ткани вытаскиваем из блока «Состав ткани» до «О модели».
    m = re.search(r"Состав ткани\s*:?\s*(.*?)(?=О модели|$)", desc, re.S | re.I)
    parts = (
        [x.strip(" •\t\r\n") for x in m.group(1).split("•") if x.strip(" •\t\r\n")]
        if m
        else []
    )
    parts = [re.sub(r"\s+", " ", x).strip() for x in parts]
    if not parts:
        m2 = re.search(r"(\d+\s*%\s*хлопок[^.]*)", desc, re.I)
        parts = [m2.group(1).strip()] if m2 else []
    material = (
        ", ".join(parts) if parts else "ткань по составу указана в карточке товара"
    )
    lines = ["\n\nХарактеристики:"]
    if color:
        lines.append(f"• Цвет: {color}")
    lines.append(f"• Узор: {pattern}")
    lines.append(f"• Материал: {material}")
    if not p.get("no_custom"):
        lines.append("• Индивидуальный пошив по меркам в Санкт-Петербурге, 2–3 рабочих дня")
    return esc_limit(text + "\n".join(lines), 5000)


def item(parent, tag, text):
    el = ET.SubElement(parent, f"{{{G_NS}}}{tag}")
    el.text = text
    return el


def build_item(root_ch, p, variant=None):
    """Один item фида. variant=(size_label, cm_value, price) для товаров с price_options."""
    it = ET.SubElement(root_ch, "item")
    is_gift = bool(p.get("gift"))
    color = "Белый" if is_gift else COLORS.get((p.get("colors") or ["grey"])[0], {}).get("name")
    title = p["name"] + (f" — {color}" if color else "")
    photos = [
        ph.split("?")[0] for ph in p["photos"] if not ph.startswith("images/size-")
    ]
    if not photos:
        return None

    if variant:
        size_label, cm_value, var_price = variant
        item(it, "id", f"{p['id']}-{cm_value}")
        item(it, "item_group_id", str(p["id"]))
        title = f"{title} — {size_label}"
    else:
        var_price = p["price"]
        item(it, "id", str(p["id"]))
    item(it, "title", esc_limit(title, 150))
    item(it, "description", description_attrs(p["desc"], p, color))
    item(it, "link", f"{SITE_URL}/product/{p['id']}")
    item(it, "image_link", f"{SITE_URL}/{photos[0]}")
    for ph in photos[1:11]:
        item(it, "additional_image_link", f"{SITE_URL}/{ph}")
    item(it, "condition", "new")
    if p.get("no_custom"):
        # Товар в наличии (не требует заказ под индивидуальный пошив)
        item(it, "availability", "in stock")
    else:
        # Для preorder обязателен availability_date: дата, когда товар будет в наличии
        # (пошив 2–3 рабочих дня; при пересборке фида дата сдвигается автоматически)
        item(it, "availability", "preorder")
        in_stock_at = datetime.now(timezone(timedelta(hours=3))) + timedelta(days=3)
        item(it, "availability_date", in_stock_at.strftime("%Y-%m-%dT%H:%M:%S+03:00"))
    item(it, "price", f"{int(var_price)} RUB")
    ship = ET.SubElement(it, f"{{{G_NS}}}shipping")
    item(ship, "country", "RU")
    item(ship, "service", "Доставка по России")
    item(ship, "price", SHIPPING_PRICE)
    item(it, "brand", BRAND)
    item(it, "google_product_category", "Toys & Hobby > Plush Toys" if is_gift else GPC)
    item(it, "product_type", "Игрушки > Подарочные игрушки" if is_gift else PRODUCT_TYPE.get(p["cat"], "Одежда"))
    item(it, "identifier_exists", "false")
    if not is_gift:
        item(it, "age_group", "adult")
    g = GENDER.get(p.get("gender"))
    if g:
        item(it, "gender", g)
    if color:
        item(it, "color", color)
    if variant:
        item(it, "size", size_label.replace(" см", " cm"))
    elif p["cat"] != "acc":
        # В фиде Merchant Center — одно значение size на товар.
        item(it, "size", f"{SIZES[0]}-{SIZES[-1]}")
        # size_system=RU не поддерживается GMC — оставляем без значения.
    return it


def main():
    products = build_products(load_items())
    ET.register_namespace("g", G_NS)

    rss = ET.Element("rss", {"version": "2.0"})
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = f"{BRAND} — каталог"
    ET.SubElement(ch, "link").text = SITE_URL
    ET.SubElement(ch, "description").text = (
        "Спортивные костюмы, худи, штаны и футболки KRISTINAYARS. "
        "Пошив по меркам, изготовление 2–3 рабочих дня, доставка по России."
    )

    count = 0
    for p in products:
        opts = p.get("price_options")
        if opts:
            # Товары с ценой по размеру (подарочный гусь) — вариантная группа:
            # общий item_group_id и отдельный item с точной ценой на каждый размер.
            for size_label, price in opts.items():
                cm = size_label.replace(" см", "").strip()
                if build_item(ch, p, (size_label, cm, price)) is not None:
                    count += 1
        elif build_item(ch, p) is not None:
            count += 1

    tree = ET.ElementTree(rss)
    ET.indent(tree, space="  ")
    tree.write(FEED, encoding="utf-8", xml_declaration=True)
    print(f"gmc-feed.xml: {count} товаров, {FEED.stat().st_size // 1024} КБ")


if __name__ == "__main__":
    main()
