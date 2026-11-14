#!/usr/bin/env python3
"""Товарный фид для Pinterest (розничный каталог / витрина товаров).

    python3 tools/build_pinterest_feed.py

На выходе:
    images/pt/<id>_1.jpg … — фото в пропорции 2:3 (1000×1500) для витрины Pinterest
    pinterest-catalog.csv   — фид для «Источники данных → предоставление URL-адреса»
    pinterest-catalog.tsv   — тот же фид с разделителем TAB

Требования Pinterest к каталогу:
  * Title, Description, Link, Image Link, Availability, Price — обязательные;
  * картинка от 100×100 px (рекомендуем 2:3), JPEG/PNG, до 5 МБ;
  * Description — до 500 символов, Price — с кодом валюты.
"""

import csv
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_data import ROOT, build_products, load_items  # noqa: E402

SITE_URL = "https://www.kristinayars.ru"
BRAND = "KRISTINAYARS"

# Пропорция 2:3 (1000×1500) — рекомендованный формат карточек Pinterest
PT_W, PT_H = 1000, 1500
PT_DIR = ROOT / "images" / "pt"

# Google Product Category — вершина «Одежда и аксессуары» (ID 1604).
# Product Type — точная подкатегория нашей витрины.
GPC = "Apparel & Accessories"
PRODUCT_TYPE = {
    "suits": "Apparel & Accessories > Clothing > Outfit Sets",
    "hoodies": "Apparel & Accessories > Clothing > Hoodies & Sweatshirts",
    "pants": "Apparel & Accessories > Clothing > Pants",
    "outer": "Apparel & Accessories > Clothing > Outerwear",
    "classic": "Apparel & Accessories > Clothing",
    "tees": "Apparel & Accessories > Clothing > Tops & T-Shirts",
    "acc": "Apparel & Accessories > Accessories",
}

COLUMNS = [
    "Item ID",
    "Title",
    "Description",
    "Link",
    "Image Link",
    "Additional Image Link",
    "Availability",
    "Price",
    "Brand",
    "Google Product Category",
    "Condition",
    "Product Type",
]


def border_color(im):
    """Цвет фона студии — по пикселям по краям кадра."""
    px = im.convert("RGB").load()
    w, h = im.size
    samples = []
    for x in range(0, w, max(1, w // 12)):
        samples.append(px[x, 0])
        samples.append(px[x, h - 1])
    for y in range(0, h, max(1, h // 12)):
        samples.append(px[0, y])
        samples.append(px[w - 1, y])
    r = sum(c[0] for c in samples) // len(samples)
    g = sum(c[1] for c in samples) // len(samples)
    b = sum(c[2] for c in samples) // len(samples)
    return (r, g, b)


def pt_image(src: Path, dst: Path):
    """Фото 2:3 с мягкой подложкой цвета студии — без обрезки изделия."""
    try:
        im = Image.open(src).convert("RGB")
    except Exception:
        return False
    bg = border_color(im)
    canvas = Image.new("RGB", (PT_W, PT_H), bg)
    scale = PT_W / im.width
    size = (PT_W, max(1, round(im.height * scale)))
    if size[1] > PT_H:
        scale = PT_H / im.height
        size = (max(1, round(im.width * scale)), PT_H)
    im = im.resize(size, Image.LANCZOS)
    canvas.paste(im, ((PT_W - size[0]) // 2, (PT_H - size[1]) // 2))
    canvas.save(dst, "JPEG", quality=82, optimize=True, progressive=True)
    return True


def clean_description(desc: str, name: str) -> str:
    """Текст для карточки: без служебных строк, до 500 символов."""
    text = (desc or "").replace("Информация о товаре", "")
    parts = [p.strip("•• \t") for p in text.split("\n") if p.strip("•• \t")]
    out = " · ".join(parts)
    if not out:
        out = name
    if len(out) > 490:
        out = out[:487].rsplit(" ", 1)[0] + "…"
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
            src = ROOT / ph
            dst = PT_DIR / f"{p['id']}_{i}.jpg"
            if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
                made.append(dst)
                continue
            if pt_image(src, dst):
                made.append(dst)
        if not made:
            continue
        url = f"{SITE_URL}/product/{p['id']}.html"
        main_img = f"{SITE_URL}/images/pt/{made[0].name}"
        extra = ",".join(f"{SITE_URL}/images/pt/{m.name}" for m in made[1:])
        rows.append(
            {
                "Item ID": str(p["id"]),
                "Title": p["name"][:150],
                "Description": clean_description(p["desc"], p["name"]),
                "Link": url,
                "Image Link": main_img,
                "Additional Image Link": extra,
                "Availability": "in stock",
                "Price": f"{int(p['price'])}.00 RUB",
                "Brand": BRAND,
                "Google Product Category": GPC,
                "Condition": "new",
                "Product Type": PRODUCT_TYPE.get(p["cat"], "Apparel & Accessories"),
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
