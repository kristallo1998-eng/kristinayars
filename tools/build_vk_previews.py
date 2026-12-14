#!/usr/bin/env python3
"""Превью ссылок для ВКонтакте — 1200×630 без текста.

    python3 tools/build_vk_previews.py

VK берёт картинку из тега vk:image (если его нет — из og:image). Горизонтальная
открытка получается из вертикального фото товара: само фото вписывается
целиком по высоте, пустые края заполняются размытым фоном того же снимка.
Текст на картинку не наносится — ВК показывает заголовок и описание
страницы отдельно под превью, поэтому ничего не обрезается.

Результат:
    images/vk/default.jpg          — главная, категории, FAQ, Legal, оплата
    images/vk/<id товара>.jpg      — карточки товаров
    images/vk/blog/<slug>.jpg      — статьи блога
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))

from build_blog import RSS_COVERS  # noqa: E402
from build_data import build_products, load_items  # noqa: E402

OUT = ROOT / "images" / "vk"
W, H = 1200, 630


def card(out_path, rel_path):
    """Фото целиком в окне 1200×630, без полей и без текста."""
    path = ROOT / str(rel_path).split("?")[0]
    # превью не пересобираем, если исходник не менялся (каждый рендер ~0,7 с)
    if out_path.exists() and path.exists():
        if out_path.stat().st_mtime >= path.stat().st_mtime:
            return
    canvas = Image.new("RGB", (W, H), (46, 45, 43))
    if path.exists():
        src = Image.open(path).convert("RGB")

        # размытый фон из того же фото — вместо пустых мест по краям
        scale = max(W / src.width, H / src.height)
        bg = src.resize(
            (max(1, round(src.width * scale)), max(1, round(src.height * scale))),
            Image.LANCZOS,
        )
        bg = bg.crop(
            (
                (bg.width - W) // 2,
                (bg.height - H) // 2,
                (bg.width - W) // 2 + W,
                (bg.height - H) // 2 + H,
            )
        )
        bg = bg.filter(ImageFilter.GaussianBlur(24))
        bg = ImageEnhance.Brightness(bg).enhance(0.82)
        canvas.paste(bg)

        # само фото — целиком, по высоте кадра
        fit = min(W / src.width, H / src.height)
        fg = src.resize(
            (max(1, round(src.width * fit)), max(1, round(src.height * fit))),
            Image.LANCZOS,
        )
        canvas.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=88, optimize=True, progressive=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    card(OUT / "default.jpg", "images/cover.jpg")

    products = build_products(load_items())
    for p in products:
        photos = [x.split("?")[0] for x in p["photos"]]
        card(OUT / f"{p['id']}.jpg", photos[0] if photos else "images/cover.jpg")

    articles = json.loads((ROOT / "data" / "articles.json").read_text(encoding="utf-8"))
    by_id = {str(p["id"]): p for p in products}
    for a in articles["articles"]:
        p = by_id.get(str(RSS_COVERS.get(a["slug"])))
        photo = p["photos"][0] if p and p["photos"] else "images/cover.jpg"
        card(OUT / "blog" / f"{a['slug']}.jpg", photo)

    count = sum(1 for _ in OUT.rglob("*.jpg"))
    print(f"Превью ВК: {count} картинок в {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
