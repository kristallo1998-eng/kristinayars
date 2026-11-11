#!/usr/bin/env python3
"""Сборка js/data.js из data/vk-items.json (реальные данные VK).

python3 tools/build_data.py

Данные бренда (BRAND, SITE) лежат отдельно в js/brand.js.
"""

import json
import re
import statistics
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

CATS = {
    "suits": "Спортивные костюмы",
    "hoodies": "Худи и свитшоты",
    "pants": "Спортивные штаны",
    "outer": "Верхняя одежда",
    "classic": "Классика: жакеты, брюки, юбки",
    "tees": "Футболки",
    "acc": "Аксессуары",
}

COLORS = {
    "white": {"name": "Белый", "hex": "#f2efe9"},
    "black": {"name": "Чёрный", "hex": "#23211f"},
    "beige": {"name": "Бежевый", "hex": "#d9c7ab"},
    "brown": {"name": "Коричневый", "hex": "#7a5a3d"},
    "grey": {"name": "Серый", "hex": "#8d8d8b"},
    "pink": {"name": "Розовый", "hex": "#e8b7c6"},
    "red": {"name": "Красный", "hex": "#b23434"},
}


def cat_of(path: str) -> str:
    if "Спортивные костюмы" in path:
        return "suits"
    if "Толстовки и свитшоты" in path:
        return "hoodies"
    if "Спортивная одежда" in path and path.endswith("Брюки"):
        return "pants"
    if "Верхняя одежда" in path:
        return "outer"
    if "Пиджаки и костюмы" in path or "Юбки" in path:
        return "classic"
    if path.endswith("Брюки"):
        return "classic"
    if "Галстуки и бабочки" in path:
        return "acc"
    if "Футболки и майки" in path:
        return "tees"
    return "classic"


def gender_of(path: str, title: str) -> str:
    t = title.lower()
    if "мужск" in t:
        return "m"
    if "женск" in t:
        return "f"
    if "Мужчинам" in path:
        return "m"
    return "f"


def garment_color(path: Path):
    try:
        im = Image.open(path).convert("RGB").resize((64, 76))
    except Exception:
        return 128, 128, 128
    px = im.load()
    w, h = im.size
    border = (
        [px[x, 2] for x in range(w)]
        + [px[x, h - 3] for x in range(w)]
        + [px[2, y] for y in range(h)]
        + [px[w - 3, y] for y in range(h)]
    )
    br = statistics.median([c[0] for c in border])
    bg = statistics.median([c[1] for c in border])
    bb = statistics.median([c[2] for c in border])
    body = []
    for y in range(4, h - 4):
        for x in range(4, w - 4):
            c = px[x, y]
            if abs(c[0] - br) + abs(c[1] - bg) + abs(c[2] - bb) > 60:
                body.append(c)
    if len(body) < 50:
        body = [px[x, y] for y in range(h) for x in range(w)]
    return (
        statistics.median([c[0] for c in body]),
        statistics.median([c[1] for c in body]),
        statistics.median([c[2] for c in body]),
    )


def classify(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = mx - mn
    if r > g and b > g and r - g > 18 and r - b > 18:  # тёплый
        if r - g > 55 and r - b > 55:
            return "red"
        if g > b + 12 and r - g < 40:
            return "pink"
        return "beige" if lum > 135 else "brown"
    if sat < 25:
        return "white" if lum > 195 else "grey"
    if lum < 55:
        return "black"
    if lum > 195:
        return "white"
    return "grey"


def clean_desc(desc: str) -> str:
    d = (desc or "").strip()
    d = re.sub(r"^Информация о товаре\s*", "", d)
    d = re.sub(r"\n{3,}", "\n\n", d)
    return d.strip()


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def is_size_chart(path: Path) -> bool:
    """Таблица размеров — тёмный кадр с сеткой: линии идут через всю ширину."""
    try:
        im = Image.open(path).convert("L").resize((120, 144))
    except Exception:
        return False
    px = im.load()
    w, h = im.size
    rows = 0
    for y in range(h):
        strong = sum(1 for x in range(w - 1) if abs(px[x + 1, y] - px[x, y]) > 28)
        if strong / w > 0.55:
            rows += 1
    return rows >= 4


def load_items():
    items = json.loads((ROOT / "data" / "vk-items.json").read_text(encoding="utf-8"))
    return items


def build_products(items):
    """Список товаров в виде словарей (id, name, price, cat, colors, photos …)."""
    products = []
    for it in items:
        photos = it["photos"]
        chart = [p for p in photos if is_size_chart(ROOT / p)]
        photos = [p for p in photos if p not in chart]
        color = "grey"
        if photos:
            r, g, b = garment_color(ROOT / photos[0])
            color = classify(r, g, b)
        gender = gender_of(it["category_path"], it["title"])
        # Таблица размеров: единые файлы по полу (женская/мужская) вместо обрезанных кадров VK
        table = None
        if it["category_path"].find("Галстуки") < 0:
            table = "images/size-men.jpg" if gender == "m" else "images/size-women.jpg"
        products.append(
            {
                "id": it["id"],
                "name": it["title"],
                "price": it["price"],
                "cat": cat_of(it["category_path"]),
                "gender": gender,
                "colors": [color],
                "desc": clean_desc(it["description"]),
                "photos": photos,
                "chart": [table] if table else [],
                "url": it.get("market_url", ""),
            }
        )
    # Порядок категорий — как в выпадающем списке, внутри категории — как в VK-маркете
    cat_order = {k: i for i, k in enumerate(CATS)}
    products.sort(key=lambda p: cat_order.get(p["cat"], 99))
    return products


def main():
    items = load_items()
    products = build_products(items)

    lines = [
        "// Каталог KRISTINAYARS — данные выгружены из VK-маркета (HAR-архив).",
        "// Фото: images/<id>_1.jpg и далее. Обновляется скриптом tools/build_data.py.",
        "",
        "const CATS = " + json.dumps(CATS, ensure_ascii=False, indent=2) + ";",
        "",
        "const COLORS = " + json.dumps(COLORS, ensure_ascii=False, indent=2) + ";",
        "",
        "const PRODUCTS = [",
    ]
    for p in products:
        lines.append(
            f'  {{ id: {p["id"]}, name: "{esc(p["name"])}", price: {p["price"]}, '
            f'cat: "{p["cat"]}", gender: "{p["gender"]}", colors: {json.dumps(p["colors"])},'
        )
        lines.append(f"    photos: {json.dumps(p['photos'])},")
        lines.append(f"    chart: {json.dumps(p['chart'])},")
        if p["desc"]:
            lines.append(f'    desc: "{esc(p["desc"])}",')
        lines.append(f'    url: "{esc(p["url"])}" }},')
    lines.append("];")
    lines.append("")
    # BRAND и SITE живут в js/brand.js — страницы подключают его отдельно.
    (ROOT / "js" / "data.js").write_text("\n".join(lines), encoding="utf-8")
    print(f"Записано товаров: {len(products)}")
    for c in CATS:
        print(f"  {CATS[c]:34s} {sum(1 for p in products if p['cat'] == c)}")


if __name__ == "__main__":
    main()
