#!/usr/bin/env python3
"""Товарный фид для Pinterest (розничный каталог / витрина товаров).

    python3 tools/build_pinterest_feed.py

На выходе:
    images/pt/<id>_1_v2.jpg … — фото в пропорции 2:3 (1000×1500) для витрины Pinterest
    (суффикс версии меняется при обновлении фото, чтобы Pinterest перечитал URLs)
    pinterest-catalog.csv   — фид для «Источники данных → предоставление URL-адреса»
    pinterest-catalog.tsv   — тот же фид с разделителем TAB

Требования Pinterest к каталогу:
  * Title, Description, Link, Image Link, Availability, Price — обязательные;
  * картинка от 100×100 px (выбираем 2:3 = 1000×1500, как рекомендует Pinterest:
    верх и низ изделия остаются, обрезаются только края), JPEG/PNG, до 5 МБ;
  * Description — до 500 символов, без оборванных предложений;
  * Price — с кодом валюты.
"""

import csv
import re
import sys
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_data import ROOT, build_products, load_items  # noqa: E402

SITE_URL = "https://www.kristinayars.ru"
BRAND = "KRISTINAYARS"

# Пропорция 2:3 (1000×1500) — рекомендация Pinterest для товарных пинов.
# Исходные фото 5:6: при cover-масштабировании обрезаются только края,
# верх и низ изделия остаются в кадре, полей нет.
PT_W, PT_H = 1000, 1500
PT_VER = "v2"
PT_DIR = ROOT / "images" / "pt"

# Google Product Category — полные пути таксономии Google: Pinterest понижает
# видимость элементов, где указаны только уровни 1–2 (например, «Apparel & Accessories»).
GPC = {
    "suits": "Apparel & Accessories > Clothing > Outfit Sets",
    "hoodies": "Apparel & Accessories > Clothing > Shirts & Tops",
    "tees": "Apparel & Accessories > Clothing > Shirts & Tops",
    "pants": "Apparel & Accessories > Clothing > Pants",
    "outer": "Apparel & Accessories > Clothing > Outerwear > Coats & Jackets",
    "classic": "Apparel & Accessories > Clothing > Suits > Pant Suits",
    "acc": "Apparel & Accessories > Clothing Accessories > Neckties",
    "tops": "Apparel & Accessories > Clothing > Shirts & Tops",
    "panties": "Apparel & Accessories > Clothing > Underwear & Nightwear > Panties",
    "lacc": "Apparel & Accessories > Clothing Accessories > Gloves & Mittens",
}
# Product Type — короткая подкатегория нашей витрины.
PRODUCT_TYPE = {
    "suits": "Outfit Sets",
    "hoodies": "Hoodies & Sweatshirts",
    "pants": "Pants",
    "outer": "Outerwear",
    "classic": "Clothing",
    "tees": "Tops & T-Shirts",
    "acc": "Accessories",
    "tops": "Tops",
    "panties": "Panties",
    "lacc": "Accessories",
}

# Заголовки столбцов — ровно как требует Pinterest (латиница, snake_case).
COLUMNS = [
    "id",
    "title",
    "description",
    "link",
    "image_link",
    "additional_image_link",
    "availability",
    "price",
    "brand",
    "google_product_category",
    "condition",
    "product_type",
]


def pt_image(src: Path, dst: Path):
    """Фото 2:3 без полей: верх и низ остаются, обрезаются только края."""
    try:
        im = Image.open(src).convert("RGB")
    except Exception:
        return False
    im = ImageOps.fit(im, (PT_W, PT_H), method=Image.LANCZOS, centering=(0.5, 0.5))
    im.save(dst, "JPEG", quality=78, optimize=True, progressive=True)
    return True


def clean_description(desc: str, name: str) -> str:
    """Короткое, но законченное описание до 500 символов — без «…»."""
    sections = {"Детали": [], "Состав ткани": [], "О модели": []}
    current = None
    for raw in (desc or "").splitlines():
        line = raw.strip().strip("•").strip()
        if not line:
            continue
        if line in sections:
            current = line
        elif current:
            sections[current].append(line)

    details = sections["Детали"][:3]
    fabric = " ".join(sections["Состав ткани"][:2])
    model_line = next((l for l in sections["О модели"] if "обхват" in l.lower()), "")
    nums = re.findall(r"(\d+)\s*см", model_line)
    model = ""
    if len(nums) >= 4:
        model = (
            f"Модель: грудь {nums[0]} см, талия {nums[1]} см, "
            f"бёдра {nums[2]} см, рост {nums[3]} см"
        )
    elif model_line:
        model = model_line
    custom = next((l for l in sections["О модели"] if "Индивидуальный пошив" in l), "")
    short_name = name.split("—")[0].strip() or name

    def compose(detail_lines, with_model=True):
        parts = [short_name]
        if detail_lines:
            parts.append(" · ".join(detail_lines))
        if fabric:
            parts.append("Состав: " + fabric)
        if with_model and model:
            parts.append(model)
        parts.append("Размеры 38–58, рост 152–190 см")
        if custom:
            parts.append(custom)
        return ". ".join(parts) + "."

    out = compose(details)
    while len(out) > 500 and len(details) > 1:
        details = details[:-1]
        out = compose(details)
    if len(out) > 500 and model:
        out = compose(details, with_model=False)
    if len(out) > 500:
        out = out[:497].rsplit(" ", 1)[0] + "."
    return out


def main():
    items = load_items()
    products = build_products(items)
    PT_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    for p in products:
        photos = p["photos"][:3]
        if not photos:
            continue
        made = []
        for i, ph in enumerate(photos, start=1):
            src = ROOT / ph.split("?")[0]
            dst = PT_DIR / f"{p['id']}_{i}_{PT_VER}.jpg"
            if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
                made.append(dst)
                continue
            if pt_image(src, dst):
                made.append(dst)
        if not made:
            continue
        url = f"{SITE_URL}/product/{p['id']}"
        main_img = f"{SITE_URL}/images/pt/{made[0].name}"
        extra = ",".join(f"{SITE_URL}/images/pt/{m.name}" for m in made[1:])
        rows.append(
            {
                "id": str(p["id"]),
                "title": p["name"][:150],
                "description": clean_description(p["desc"], p["name"]),
                "link": url,
                "image_link": main_img,
                "additional_image_link": extra,
                "availability": "in stock",
                "price": f"{int(p['price'])}.00 RUB",
                "brand": BRAND,
                "google_product_category": GPC.get(
                    p["cat"], "Apparel & Accessories > Clothing"
                ),
                "condition": "new",
                "product_type": PRODUCT_TYPE.get(p["cat"], "Clothing"),
            }
        )

    for name, delim in (
        ("pinterest-catalog.csv", ","),
        ("pinterest-catalog.tsv", "\t"),
    ):
        path = ROOT / name
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(
                f, fieldnames=COLUMNS, delimiter=delim, quoting=csv.QUOTE_MINIMAL
            )
            w.writeheader()
            w.writerows(rows)
        print(f"{name}: {len(rows)} товаров, {path.stat().st_size // 1024} КБ")

    print(f"Фото для витрины: {PT_DIR}")


if __name__ == "__main__":
    main()
